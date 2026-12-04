"""Capture operations — port of ``src/captureOpsEngine.ts``.

Sends a hand-picked squad into a foreign region to abduct a high-value target.
The snatch is resisted by the household guard; a wiped squad is lost for good.
Pure: callers apply the returned resolution to roster/treasury/reputation.
"""

from __future__ import annotations

import random as _random
from collections.abc import Callable
from dataclasses import dataclass, replace

from emporium_core._js import to_base36
from emporium_core.character_factory import SlaveCharacterParams, generateSlaveCharacter
from emporium_core.currency import format_money
from emporium_core.engines.caravan_raids import REGION_DANGER
from emporium_core.game_types import Character

RandomFn = Callable[[], float]

CaptureTargetQuality = str
CaptureOperationStatus = str

CAPTURE_OPERATION_WEEKS = 2
MIN_CAPTURE_SQUAD = 2
MAX_CAPTURE_SQUAD = 4
CAPTURE_TASK_PREFIX = "capture_op:"

BASE_BOUNTY: dict[str, int] = {"low": 22000, "medium": 38000, "high": 62000, "elite": 95000}
BASE_RESISTANCE: dict[str, int] = {"low": 20, "medium": 32, "high": 44, "elite": 56}

CODENAME_PREFIXES = ["Операция", "Операция", "Контракт", "Задание", "Поручение"]
CODENAME_NOUNS = [
    "Бархатная ловушка", "Железная сеть", "Полночное похищение", "Солёная лилия",
    "Сломанная клятва", "Багровый счёт", "Молчаливый регистр", "Чёрный регистр",
    "Кобальтовый шёпот", "Пустое обещание",
]


@dataclass(slots=True)
class CaptureOperation:
    id: str
    codename: str
    targetName: str  # noqa: N815
    targetRegionId: str  # noqa: N815
    targetRegionName: str  # noqa: N815
    targetQuality: CaptureTargetQuality  # noqa: N815
    upfrontCost: float  # noqa: N815
    bounty: float
    leaderId: str  # noqa: N815
    leaderName: str  # noqa: N815
    squadIds: list[str]  # noqa: N815
    squadSize: int  # noqa: N815
    squadAvgSkill: float  # noqa: N815
    squadAvgLoyalty: float  # noqa: N815
    weeksTotal: int  # noqa: N815
    weeksRemaining: int  # noqa: N815
    status: CaptureOperationStatus
    raidsTriggered: int  # noqa: N815
    captureChance: float  # noqa: N815
    routeDanger: float  # noqa: N815


@dataclass(slots=True)
class CaptureDispatchParams:
    codename: str
    targetRegionId: str  # noqa: N815
    targetRegionName: str  # noqa: N815
    targetQuality: CaptureTargetQuality  # noqa: N815
    budget: float
    squad: list[Character]


@dataclass(slots=True)
class CaptureResolution:
    operationId: str  # noqa: N815
    codename: str
    success: bool
    captured: Character | None
    fundsDelta: float  # noqa: N815
    reputationDelta: float  # noqa: N815
    squadLostIds: list[str]  # noqa: N815
    squadWoundedIds: list[str]  # noqa: N815
    status: CaptureOperationStatus
    message: str


def captureTaskId(operationId: str) -> str:  # noqa: N802
    return f"{CAPTURE_TASK_PREFIX}{operationId}"


def isOnCaptureOp(character: Character) -> bool:  # noqa: N802
    return isinstance(character.assignedTask, str) and character.assignedTask.startswith(CAPTURE_TASK_PREFIX)


def clearCaptureTask(character: Character) -> Character:  # noqa: N802
    if not isOnCaptureOp(character):
        return character
    return replace(character, assignedTask=None)


def baseBountyFor(quality: CaptureTargetQuality) -> int:  # noqa: N802
    return BASE_BOUNTY[quality]


def routeDanger(regionId: str) -> float:  # noqa: N802
    return REGION_DANGER.get(regionId, 0.4)


def _average(stat: Callable[[Character], float], squad: list[Character]) -> int:
    if not squad:
        return 0
    return round(sum(stat(c) for c in squad) / len(squad))


def recommendedBudget(quality: CaptureTargetQuality, regionId: str) -> int:  # noqa: N802
    danger = routeDanger(regionId)
    return round((BASE_BOUNTY[quality] * (0.45 + danger * 0.55)) / 500) * 500


def captureChanceFor(  # noqa: N802
    quality: CaptureTargetQuality, squad: list[Character], regionId: str, budget: float = 0,
) -> int:
    danger = routeDanger(regionId)
    avg_skill = _average(lambda c: c.skill, squad)
    avg_loyalty = _average(lambda c: c.loyalty, squad)
    size_bonus = max(0, len(squad) - MIN_CAPTURE_SQUAD) * 8
    reference = recommendedBudget(quality, regionId)
    funding_term = max(-10, min(10, (budget / reference - 1) * 8)) if reference > 0 else 0
    raw = (
        74 - BASE_RESISTANCE[quality] - danger * 10 + (avg_skill - 50) * 0.8
        + size_bonus + (avg_loyalty - 50) * 0.25 + funding_term
    )
    return max(5, min(95, round(raw)))


def generateCodename(usedNames: list[str] | None = None, random: RandomFn | None = None) -> str:  # noqa: N802
    import math
    used = usedNames or []
    rng = random or _random.random
    for _ in range(12):
        prefix = CODENAME_PREFIXES[math.floor(rng() * len(CODENAME_PREFIXES))]
        noun = CODENAME_NOUNS[math.floor(rng() * len(CODENAME_NOUNS))]
        codename = f"{prefix} {noun}"
        if codename not in used:
            return codename
    return f"{CODENAME_PREFIXES[0]} {CODENAME_NOUNS[0]} {len(used) + 1}"


def generateCaptureTarget(regionId: str, quality: CaptureTargetQuality, random: RandomFn | None = None) -> Character:  # noqa: N802
    target = generateSlaveCharacter(
        SlaveCharacterParams(regionId, "high" if quality == "elite" else quality, "capture_op"), random,
    )
    target.role = (
        "Похищенная элита (пленный)" if quality == "elite"
        else "Похищенная знать (пленный)" if quality == "high"
        else "Похищенная цель (пленный)"
    )
    return target


def createCaptureOperation(params: CaptureDispatchParams, random: RandomFn | None = None) -> CaptureOperation:  # noqa: N802
    rng = random or _random.random
    danger = routeDanger(params.targetRegionId)
    target = generateCaptureTarget(params.targetRegionId, params.targetQuality, rng)
    budget_factor = 0.8 + min(1, params.budget / max(1, BASE_BOUNTY[params.targetQuality])) * 0.35
    bounty = round(BASE_BOUNTY[params.targetQuality] * (0.75 + danger * 0.6) * budget_factor)
    leader = params.squad[0]
    op_id = "capture_" + to_base36(int(rng() * 1e15))

    return CaptureOperation(
        id=op_id, codename=params.codename, targetName=target.name,
        targetRegionId=params.targetRegionId, targetRegionName=params.targetRegionName,
        targetQuality=params.targetQuality, upfrontCost=params.budget, bounty=bounty,
        leaderId=leader.id, leaderName=leader.name,
        squadIds=[c.id for c in params.squad], squadSize=len(params.squad),
        squadAvgSkill=_average(lambda c: c.skill, params.squad),
        squadAvgLoyalty=_average(lambda c: c.loyalty, params.squad),
        weeksTotal=CAPTURE_OPERATION_WEEKS, weeksRemaining=CAPTURE_OPERATION_WEEKS,
        status="outbound", raidsTriggered=0,
        captureChance=captureChanceFor(params.targetQuality, params.squad, params.targetRegionId, params.budget),
        routeDanger=danger,
    )


def resolveCaptureArrival(operation: CaptureOperation, random: RandomFn | None = None) -> CaptureResolution:  # noqa: N802
    rng = random or _random.random
    success = rng() * 100 < operation.captureChance

    if success:
        captured = generateCaptureTarget(operation.targetRegionId, operation.targetQuality, rng)
        captured.name = operation.targetName
        if operation.targetQuality == "elite":
            captured.skill = min(100, captured.skill + 25)
            captured.submission = min(100, captured.submission + 10)
        return CaptureResolution(
            operationId=operation.id, codename=operation.codename, success=True,
            captured=captured, fundsDelta=operation.bounty,
            reputationDelta=-3 if operation.targetQuality == "elite" else -1,
            squadLostIds=[], squadWoundedIds=[], status="completed",
            message=f"{operation.codename}: цель {operation.targetName} захвачена в регионе {operation.targetRegionName}. Отряд возвращается с добычей — +{format_money(operation.bounty)}.",
        )

    danger = routeDanger(operation.targetRegionId)
    wipeout_chance = min(0.4, 0.06 + danger * 0.18 + (
        0.12 if operation.targetQuality == "elite" else 0.06 if operation.targetQuality == "high" else 0
    ))
    squad_lost = rng() < wipeout_chance
    squad_lost_ids = list(operation.squadIds) if squad_lost else []
    wounded = [] if squad_lost else operation.squadIds[:max(1, len(operation.squadIds) - 1)]

    return CaptureResolution(
        operationId=operation.id, codename=operation.codename, success=False, captured=None,
        fundsDelta=0, reputationDelta=-6 if squad_lost else -3,
        squadLostIds=squad_lost_ids, squadWoundedIds=wounded,
        status="lost" if squad_lost else "failed",
        message=(
            f"{operation.codename}: похищение сорвалось. Домашняя стража {operation.targetName} вырезала отряд в регионе {operation.targetRegionName}. Никто не вернулся."
            if squad_lost
            else f"{operation.codename}: похищение сорвалось. Стража {operation.targetName} отбила отряд в регионе {operation.targetRegionName}. Авансовый бюджет отряда потерян."
        ),
    )


def committedCaptureSpend(operations: list[CaptureOperation]) -> float:  # noqa: N802
    return sum(op.upfrontCost for op in operations if op.status == "outbound")