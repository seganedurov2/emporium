"""Caravan raids — port of ``src/caravanRaidsEngine.ts``.

Road-ambush engine shared by trade caravans and capture operations. Chance scales
with destination danger, crew skill and depot deterrence; a triggered ambush offers
Fight / Flee / Tribute, each resolved by crew skill and loyalty. Pure: callers pass
missions in and apply the returned outcome.
"""

from __future__ import annotations

import random as _random
from collections.abc import Callable
from dataclasses import dataclass

from emporium_core.character_factory import SlaveCharacterParams, generateSlaveCharacter
from emporium_core.currency import format_money
from emporium_core.game_types import Caravan, Character

RandomFn = Callable[[], float]
_default_random: RandomFn = _random.random

RaidResolutionAction = str
RaidMissionKind = str
InsurancePlan = str

REGION_DANGER: dict[str, float] = {
    "01_north_america": 0.35, "02_south_america": 0.75, "03_western_europe": 0.1,
    "04_eastern_europe": 0.45, "05_middle_east": 0.8, "06_north_africa": 0.85,
    "07_west_africa": 0.9, "08_central_africa": 1.0, "09_east_south_africa": 0.75,
    "10_central_asia": 0.7, "11_east_asia": 0.3, "12_south_asia": 0.65,
    "13_southeast_asia": 0.6, "14_australia_oceania": 0.3, "15_roma": 0.5,
    "16_jewish_diaspora": 0.35, "99_ceo": 0.05,
}

_MARITIME_REGIONS = {"01_north_america", "14_australia_oceania", "13_southeast_asia"}

RAID_CHANCE_FLOOR = 0.05
RAID_CHANCE_CEILING = 0.85
DETERRENCE_CAP = 45

_REGION_NAME_TO_ID: dict[str, str] = {
    "Северная Америка и Карибы": "01_north_america",
    "Южная Америка": "02_south_america",
    "Западная Европа и Скандинавия": "03_western_europe",
    "Восточная Европа и Балканы": "04_eastern_europe",
    "Ближний Восток и Кавказ": "05_middle_east",
    "Северная Африка и Сахель": "06_north_africa",
    "Западная Африка": "07_west_africa",
    "Центральная Африка": "08_central_africa",
    "Восточная и Южная Африка": "09_east_south_africa",
    "Центральная Азия и Сибирь": "10_central_asia",
    "Восточная Азия": "11_east_asia",
    "Южная Азия": "12_south_asia",
    "Юго-Восточная Азия": "13_southeast_asia",
    "Австралия и Океания": "14_australia_oceania",
    "Диаспора рома": "15_roma",
    "Еврейская диаспора": "16_jewish_diaspora",
    "Исполнительный совет (CEO)": "99_ceo",
    "North America & Caribbean": "01_north_america",
    "South America": "02_south_america",
    "Western Europe & Nordics": "03_western_europe",
    "Eastern Europe & Balkans": "04_eastern_europe",
    "Middle East & Caucasus": "05_middle_east",
    "North Africa & Sahel": "06_north_africa",
    "West Africa": "07_west_africa",
    "Central Africa": "08_central_africa",
    "East & South Africa": "09_east_south_africa",
    "Central Asia & Siberia": "10_central_asia",
    "East Asia": "11_east_asia",
    "South Asia": "12_south_asia",
    "Southeast Asia": "13_southeast_asia",
    "Australia & Oceania": "14_australia_oceania",
    "Roma Diaspora": "15_roma",
    "Jewish Diaspora": "16_jewish_diaspora",
    "Executive Council (CEO)": "99_ceo",
}

BANDIT_NAMES = [
    "Багровые мародёры песков", "Разбойники железной дороги", "Дюнные волки",
    "Пепельные караванные воры", "Грабители солёных дорог", "Компания «Полый топор»",
]
PIRATE_NAMES = [
    "Корсары Чёрного прилива", "Рейдеры Свободной гавани", "Избранные Кракена",
    "Частные пираты «Соляной ветер»", "Серый след", "Пираты Девяти фонарей",
]


@dataclass(frozen=True, slots=True)
class InsuranceTerms:
    plan: InsurancePlan
    premiumRate: float  # noqa: N815
    coverageRate: float  # noqa: N815
    deductibleRate: float  # noqa: N815
    maxPayoutRate: float  # noqa: N815


INSURANCE_PLANS: dict[InsurancePlan, InsuranceTerms] = {
    "none": InsuranceTerms("none", 0, 0, 1, 0),
    "basic": InsuranceTerms("basic", 0.04, 0.35, 0.20, 0.35),
    "standard": InsuranceTerms("standard", 0.08, 0.60, 0.12, 0.60),
    "full": InsuranceTerms("full", 0.14, 0.85, 0.05, 0.85),
}


@dataclass(slots=True)
class Escort:
    skill: float
    loyalty: float


@dataclass(slots=True)
class ActiveRaid:
    missionKind: RaidMissionKind  # noqa: N815
    raidId: str  # noqa: N815
    missionName: str  # noqa: N815
    leaderName: str  # noqa: N815
    destRegion: str  # noqa: N815
    enemyType: str  # noqa: N815
    enemyName: str  # noqa: N815
    severity: str
    leaderSkill: float  # noqa: N815
    leaderLoyalty: float  # noqa: N815
    crewSize: int  # noqa: N815
    crewAvgSkill: float  # noqa: N815
    crewAvgLoyalty: float  # noqa: N815
    fightChance: float  # noqa: N815
    fleeChance: float  # noqa: N815
    tributeChance: float  # noqa: N815
    tributeDemand: float  # noqa: N815
    depotRiskReduction: float  # noqa: N815
    depotVictoryBonus: float  # noqa: N815
    stakeValue: float  # noqa: N815
    leaderId: str | None = None  # noqa: N815
    targetName: str | None = None  # noqa: N815
    insurancePlan: InsurancePlan | None = None  # noqa: N815
    insurancePremium: float | None = None  # noqa: N815


@dataclass(slots=True)
class RaidDeterrence:
    riskReduction: float | None = None  # noqa: N815
    victoryBonus: float | None = None  # noqa: N815


@dataclass(slots=True)
class RaidOutcome:
    success: bool
    fundsDelta: float  # noqa: N815
    reputationDelta: float  # noqa: N815
    stakeLossFraction: float  # noqa: N815
    leaderKilled: bool  # noqa: N815
    detachmentWiped: bool  # noqa: N815
    capturedSlaves: int  # noqa: N815
    slaveQuality: str  # noqa: N815
    resultingStatus: str  # noqa: N815
    message: str
    failureMessage: str  # noqa: N815
    insurancePayout: float | None = None  # noqa: N815
    netFundsDelta: float | None = None  # noqa: N815


def regionNameToId(regionName: str) -> str | None:  # noqa: N802
    return _REGION_NAME_TO_ID.get(regionName)


def dangerForRegion(regionName: str) -> float:  # noqa: N802
    rid = regionNameToId(regionName)
    if not rid:
        return 0.4
    return REGION_DANGER.get(rid, 0.4)


def raidChanceForRoute(  # noqa: N802
    destRegionName: str, crewSkill: float = 55, riskReduction: float = 0,
    missionKind: RaidMissionKind = "caravan",
) -> float:
    danger = dangerForRegion(destRegionName)
    base = 0.45 + danger * 0.40 if missionKind == "capture" else 0.35 + danger * 0.35
    skill_factor = 1 - (crewSkill - 55) / 500
    deterrence = min(DETERRENCE_CAP, max(0, riskReduction))
    percent = base * skill_factor * 100 - deterrence
    return min(RAID_CHANCE_CEILING, max(RAID_CHANCE_FLOOR, percent / 100))


def raidChanceForCaravan(caravan: Caravan, crewSkill: float = 55, riskReduction: float = 0) -> float:  # noqa: N802
    return raidChanceForRoute(caravan.destRegion, crewSkill, riskReduction, "caravan")


def _roll(lo: int, hi: int, random: RandomFn = _default_random) -> int:
    import math
    return math.floor(random() * (hi - lo + 1)) + lo


def _clamp_pct(v: float) -> int:
    return round(min(95, max(5, v)))


def insurancePremium(plan: InsurancePlan, stakeValue: float) -> int:  # noqa: N802
    if plan == "none":
        return 0
    return max(0, round(stakeValue * INSURANCE_PLANS[plan].premiumRate))


def insurancePayout(plan: InsurancePlan, stakeLossValue: float) -> int:  # noqa: N802
    if plan == "none" or stakeLossValue <= 0:
        return 0
    terms = INSURANCE_PLANS[plan]
    after_deductible = max(0, stakeLossValue - round(stakeLossValue * terms.deductibleRate))
    return min(round(stakeLossValue * terms.maxPayoutRate), round(after_deductible * terms.coverageRate))


@dataclass(slots=True)
class AmbushRollInput:
    missionKind: RaidMissionKind  # noqa: N815
    missionName: str  # noqa: N815
    leaderName: str  # noqa: N815
    destRegion: str  # noqa: N815
    crewSkill: float  # noqa: N815
    leaderSkill: float  # noqa: N815
    leaderLoyalty: float  # noqa: N815
    crew: list[Character]
    escorts: list[Escort]
    stakeValue: float  # noqa: N815
    riskReduction: float  # noqa: N815
    victoryBonus: float  # noqa: N815
    leaderId: str | None = None  # noqa: N815
    targetName: str | None = None  # noqa: N815
    insurancePlan: InsurancePlan = "none"  # noqa: N815
    insurancePremium: float = 0  # noqa: N815
    random: RandomFn | None = None


def _roll_ambush(input: AmbushRollInput) -> ActiveRaid | None:  # noqa: A002
    random = input.random or _default_random
    if random() > raidChanceForRoute(input.destRegion, input.crewSkill, input.riskReduction, input.missionKind):
        return None

    region_id = regionNameToId(input.destRegion) or "03_western_europe"
    enemy_type = "pirates" if region_id in _MARITIME_REGIONS else "bandits"

    crew_size = max(1, len(input.crew) + len(input.escorts))
    roster_skill_sum = sum(c.skill for c in input.crew)
    roster_loyalty_sum = sum(c.loyalty for c in input.crew)
    escort_skill_sum = sum(e.skill for e in input.escorts)
    escort_loyalty_sum = sum(e.loyalty for e in input.escorts)
    crew_avg_skill = round((roster_skill_sum + escort_skill_sum) / crew_size)
    crew_avg_loyalty = round((roster_loyalty_sum + escort_loyalty_sum) / crew_size)

    danger = dangerForRegion(input.destRegion)
    severity = "severe" if danger > 0.75 else "moderate" if danger > 0.45 else "minor"

    fight_difficulty = 45 + danger * 35
    fight_chance = _clamp_pct(
        50 + (input.leaderSkill + crew_avg_skill) / 2 - fight_difficulty
        + (input.leaderLoyalty - 50) / 4 + input.victoryBonus
    )
    flee_chance = _clamp_pct(55 + (input.leaderSkill + crew_avg_skill) / 2 * 0.8 - danger * 30)
    tribute_chance = _clamp_pct(45 + (input.leaderLoyalty + crew_avg_loyalty) / 2 - danger * 25)
    tribute_demand = round(input.stakeValue * (0.12 + danger * 0.18) + 500)

    names = PIRATE_NAMES if enemy_type == "pirates" else BANDIT_NAMES
    import math
    enemy_name = names[math.floor(random() * len(names))]

    return ActiveRaid(
        missionKind=input.missionKind, raidId="", missionName=input.missionName,
        leaderName=input.leaderName, destRegion=input.destRegion, enemyType=enemy_type,
        enemyName=enemy_name, severity=severity, leaderSkill=input.leaderSkill,
        leaderLoyalty=input.leaderLoyalty, crewSize=crew_size, crewAvgSkill=crew_avg_skill,
        crewAvgLoyalty=crew_avg_loyalty, fightChance=fight_chance, fleeChance=flee_chance,
        tributeChance=tribute_chance, tributeDemand=tribute_demand,
        depotRiskReduction=input.riskReduction, depotVictoryBonus=input.victoryBonus,
        stakeValue=input.stakeValue, leaderId=input.leaderId, targetName=input.targetName,
        insurancePlan=input.insurancePlan, insurancePremium=input.insurancePremium,
    )


def trySpawnRaid(  # noqa: N802
    caravan: Caravan,
    leader: Character | None,
    crew: list[Character],
    escorts: list[Escort] | None = None,
    deterrence: RaidDeterrence | None = None,
    random: RandomFn = _default_random,
) -> ActiveRaid | None:
    escorts = escorts or []
    deterrence = deterrence or RaidDeterrence()
    risk_reduction = max(0, deterrence.riskReduction or 0)
    victory_bonus = max(0, deterrence.victoryBonus or 0)
    escort_skill = round(sum(e.skill for e in escorts) / len(escorts)) if escorts else 0
    base_skill = leader.skill if leader else 55
    crew_skill = max(base_skill, escort_skill or base_skill)

    raid = _roll_ambush(AmbushRollInput(
        missionKind="caravan", missionName=caravan.name, leaderName=caravan.leaderName,
        leaderId=caravan.leaderId, destRegion=caravan.destRegion, crewSkill=crew_skill,
        leaderSkill=leader.skill if leader else 50, leaderLoyalty=leader.loyalty if leader else 50,
        crew=([leader, *crew] if leader else crew), escorts=escorts,
        stakeValue=caravan.potentialProfit, riskReduction=risk_reduction, victoryBonus=victory_bonus,
        insurancePlan=caravan.insurancePlan or "none", insurancePremium=caravan.insurancePremium or 0,
        random=random,
    ))
    if raid is None:
        return None
    raid.raidId = caravan.id
    return raid


@dataclass(slots=True)
class CaptureOperation:
    id: str
    codename: str
    targetName: str  # noqa: N815
    targetRegionName: str  # noqa: N815
    leaderName: str  # noqa: N815
    leaderId: str  # noqa: N815
    squad: list[Character]
    squadAvgSkill: float  # noqa: N815
    squadAvgLoyalty: float  # noqa: N815
    bounty: float


def trySpawnCaptureRaid(  # noqa: N802
    operation: CaptureOperation,
    escorts: list[Escort] | None = None,
    deterrence: RaidDeterrence | None = None,
    random: RandomFn = _default_random,
) -> ActiveRaid | None:
    escorts = escorts or []
    deterrence = deterrence or RaidDeterrence()
    risk_reduction = max(0, deterrence.riskReduction or 0)
    victory_bonus = max(0, deterrence.victoryBonus or 0)
    leader = operation.squad[0] if operation.squad else None
    escort_skill = round(sum(e.skill for e in escorts) / len(escorts)) if escorts else 0
    crew_skill = max(operation.squadAvgSkill, escort_skill or operation.squadAvgSkill)

    raid = _roll_ambush(AmbushRollInput(
        missionKind="capture", missionName=operation.codename, leaderName=operation.leaderName,
        leaderId=operation.leaderId, destRegion=operation.targetRegionName, crewSkill=crew_skill,
        leaderSkill=leader.skill if leader else operation.squadAvgSkill,
        leaderLoyalty=leader.loyalty if leader else operation.squadAvgLoyalty,
        crew=operation.squad, escorts=escorts, stakeValue=operation.bounty,
        riskReduction=risk_reduction, victoryBonus=victory_bonus,
        targetName=operation.targetName, random=random,
    ))
    if raid is None:
        return None
    raid.raidId = operation.id
    return raid


def _wipeout_chance(raid: ActiveRaid) -> float:
    danger = dangerForRegion(raid.destRegion)
    severity_bump = 0.12 if raid.severity == "severe" else 0.05 if raid.severity == "moderate" else 0
    return min(0.6, 0.1 + danger * 0.3 + severity_bump)


def _apply_insurance(outcome: RaidOutcome, raid: ActiveRaid) -> RaidOutcome:
    if raid.insurancePlan is None or raid.insurancePlan == "none":
        return outcome
    stake_loss_value = round(raid.stakeValue * outcome.stakeLossFraction)
    payout = insurancePayout(raid.insurancePlan, stake_loss_value)
    if payout <= 0:
        return outcome
    net = outcome.fundsDelta + payout
    note = f" Страховка ({raid.insurancePlan}): +{format_money(payout)}, чистый итог {format_money(net)}."
    return RaidOutcome(
        success=outcome.success, fundsDelta=net, reputationDelta=outcome.reputationDelta,
        stakeLossFraction=outcome.stakeLossFraction, leaderKilled=outcome.leaderKilled,
        detachmentWiped=outcome.detachmentWiped, capturedSlaves=outcome.capturedSlaves,
        slaveQuality=outcome.slaveQuality, resultingStatus=outcome.resultingStatus,
        message=f"{outcome.message}{note}" if outcome.message else outcome.message,
        failureMessage=f"{outcome.failureMessage}{note}" if outcome.failureMessage else outcome.failureMessage,
        insurancePayout=payout, netFundsDelta=net,
    )


def resolveRaid(raid: ActiveRaid, action: RaidResolutionAction, random: RandomFn = _default_random) -> RaidOutcome:  # noqa: N802
    if action == "fight":
        return _resolve_fight(raid, random)
    if action == "flee":
        return _resolve_flee(raid, random)
    return _resolve_tribute(raid, random)


def _resolve_fight(raid: ActiveRaid, random: RandomFn) -> RaidOutcome:
    success = random() * 100 < raid.fightChance
    if success:
        captured = _roll(1, 3 if raid.severity == "severe" else 2, random)
        slave_quality = "high" if raid.severity == "severe" else "medium" if raid.severity == "moderate" else "low"
        loot = round(raid.tributeDemand * 0.6)
        return _apply_insurance(RaidOutcome(
            success=True, fundsDelta=loot, reputationDelta=6 if raid.severity == "severe" else 4,
            stakeLossFraction=0.1 + random() * 0.15, leaderKilled=False, detachmentWiped=False,
            capturedSlaves=captured, slaveQuality=slave_quality, resultingStatus="traveling",
            message=f"Отряд отбился от {raid.enemyType} «{raid.enemyName}»! {captured} нападавший(их) схвачено и обращено в службу, добыча +{format_money(loot)}.",
            failureMessage="",
        ), raid)
    leader_killed = random() < 0.35
    detachment_wiped = raid.missionKind == "capture" and random() < _wipeout_chance(raid)
    return _apply_insurance(RaidOutcome(
        success=False, fundsDelta=0, reputationDelta=-8 if detachment_wiped else -4,
        stakeLossFraction=0.4 + random() * 0.3, leaderKilled=leader_killed,
        detachmentWiped=detachment_wiped, capturedSlaves=0, slaveQuality="low",
        resultingStatus="lost" if detachment_wiped else "raided", message="",
        failureMessage=(
            f"«{raid.enemyName}» разбили отряд. "
            + (
                f"Попытка похищения {raid.targetName} переросла"
                if raid.targetName else "Попытка"
            )
            + " в кровавую бойню — ни один боец не вернулся домой."
            if detachment_wiped
            else f"«{raid.enemyName}» прорвали охрану. "
            + (f"Глава операции {raid.leaderName} погиб в бою. " if leader_killed else "")
            + "Ставка потеряна, операция сорвана."
        ),
    ), raid)


def _resolve_flee(raid: ActiveRaid, random: RandomFn) -> RaidOutcome:
    success = random() * 100 < raid.fleeChance
    if success:
        return _apply_insurance(RaidOutcome(
            success=True, fundsDelta=0, reputationDelta=0,
            stakeLossFraction=0.1 + random() * 0.1, leaderKilled=False, detachmentWiped=False,
            capturedSlaves=0, slaveQuality="low", resultingStatus="traveling",
            message=f"Группа ушла от {raid.enemyType} «{raid.enemyName}» под покровом ночи. Часть ставки пришлось бросить ради скорости, но отряд выжил.",
            failureMessage="",
        ), raid)
    leader_killed = random() < 0.25
    detachment_wiped = raid.missionKind == "capture" and random() < _wipeout_chance(raid) * 0.5
    return _apply_insurance(RaidOutcome(
        success=False, fundsDelta=0, reputationDelta=-7 if detachment_wiped else -2,
        stakeLossFraction=0.5 + random() * 0.25, leaderKilled=leader_killed,
        detachmentWiped=detachment_wiped, capturedSlaves=0, slaveQuality="low",
        resultingStatus="lost" if detachment_wiped else "traveling", message="",
        failureMessage=(
            f"Побег не удался — налётчики догнали отряд и покончили с ним. Ни один боец не вернулся из {raid.destRegion}."
            if detachment_wiped
            else "Побег не удался — налётчики догнали их. "
            + (f"Глава {raid.leaderName} погиб, прикрывая отход. " if leader_killed else "")
            + "Большая часть ставки потеряна, но операция выкарабкивается в безопасное место."
        ),
    ), raid)


def _resolve_tribute(raid: ActiveRaid, random: RandomFn) -> RaidOutcome:
    success = random() * 100 < raid.tributeChance
    if success:
        paid = round(raid.tributeDemand * (0.5 + random() * 0.3))
        return _apply_insurance(RaidOutcome(
            success=True, fundsDelta=-paid, reputationDelta=-1, stakeLossFraction=0,
            leaderKilled=False, detachmentWiped=False, capturedSlaves=0, slaveQuality="low",
            resultingStatus="traveling",
            message=f"Дань в {format_money(paid)} выплачена «{raid.enemyName}». Операции разрешили продолжить путь.",
            failureMessage="",
        ), raid)
    return _apply_insurance(RaidOutcome(
        success=False, fundsDelta=-raid.tributeDemand, reputationDelta=-3,
        stakeLossFraction=0.3 + random() * 0.2, leaderKilled=random() < 0.15,
        detachmentWiped=False, capturedSlaves=0, slaveQuality="low",
        resultingStatus="traveling", message="",
        failureMessage=f"Вы заплатили {format_money(raid.tributeDemand)} — а «{raid.enemyName}» предало перемирие и всё равно забрало ставку. Операция продолжается, но опустошённая.",
    ), raid)


def buildCapturedSlaves(outcome: RaidOutcome, regionName: str, random: RandomFn = _default_random) -> list[Character]:  # noqa: N802
    if not outcome.success or outcome.capturedSlaves <= 0:
        return []
    region_id = regionNameToId(regionName) or "03_western_europe"
    slaves: list[Character] = []
    for _ in range(outcome.capturedSlaves):
        slaves.append(generateSlaveCharacter(
            SlaveCharacterParams(region_id, outcome.slaveQuality, "caravan_raid"), random,
        ))
    return slaves