"""The campaign script: the story of a run split into acts — port of
``src/campaignScript.ts`` (TS).

The engine already knows how a campaign ends (week 100 + capital +
reputation, see ``meta_progress.py``). This module gives that long stretch a
shape — four acts with their own weeks, thesis and exit conditions — so the UI
can tell the player where they are and what the act is about.

Kept free of React and of the campaign type: progress is computed from a plain
snapshot so it can be tested and reused by the ending modal.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Literal

CampaignActId = Literal["founding", "expansion", "syndicate", "reckoning"]


def formatBin(amount: float) -> str:
    """Money is stored in БИН internally and displayed in БИН everywhere (see
    ``currency.ts``), so the script panel must not print dollars or БИН: a $
    target next to a БИН header in the same screen reads as a bug."""
    if not math.isfinite(amount):
        return "БИН—"
    digits = 0 if abs(amount) >= 1 else 2
    return f"БИН{amount:.{digits}f}"


def formatMoney(amount: float) -> str:
    return formatBin(amount)


def formatSignedMoney(amount: float) -> str:
    sign = "+" if amount > 0 else "-" if amount < 0 else ""
    return f"{sign}{formatBin(abs(amount))}"


def _money(value: float, target: float) -> str:
    return f"{formatShortMoney(value)} / {formatShortMoney(target)}"


def _count(value: float, _target: float) -> str:
    return f"{math.floor(value)}"


def formatShortMoney(value: float) -> str:
    return formatMoney(value)


@dataclass
class ScriptSnapshot:
    week: int
    funds: float
    reputation: float
    # Venues that are up and running (pleasure house, club, salon, hospital…).
    activeVenues: int
    # Employees on the payroll, including the CEO.
    employees: int
    # Completed auction deals, caravans and capture operations.
    dealsCompleted: int
    # Campaign has been declared bankrupt.
    isBankrupt: bool = False


@dataclass
class ScriptObjective:
    id: str
    label: str
    # How the objective reads its value out of the snapshot.
    value: Callable[[ScriptSnapshot], float]
    # Target the value is compared against.
    target: float
    # Compact formatting for the UI ("3 / 5", "БИН320k / БИН300k").
    format: Callable[[float, float], str]


@dataclass
class CampaignAct:
    id: CampaignActId
    number: int
    title: str
    # Short thesis, one line, shown under the act title.
    thesis: str
    # Inclusive week range of the act.
    weeks: tuple[int, int]
    objectives: list[ScriptObjective]
    # Story beat the act is built around.
    beat: str


CAMPAIGN_ACTS: list[CampaignAct] = [
    CampaignAct(
        id="founding",
        number=1,
        title="Учреждение",
        thesis="От стартового капитала до первой стабильной прибыли.",
        weeks=(1, 30),
        beat="Первый серьёзный заказ: крупная предоплата в обмен на репутацию.",
        objectives=[
            ScriptObjective("capital", "Казна", lambda s: s.funds, 300_000, _money),
            ScriptObjective("crew", "Команда", lambda s: s.employees, 6, _count),
            ScriptObjective("venues", "Источники дохода", lambda s: s.activeVenues, 2, _count),
        ],
    ),
    CampaignAct(
        id="expansion",
        number=2,
        title="Экспансия",
        thesis="Три потока дохода и работающий аукционный дом.",
        weeks=(31, 60),
        beat="Обыск: проверка юристов и службы безопасности.",
        objectives=[
            ScriptObjective("capital", "Казна", lambda s: s.funds, 700_000, _money),
            ScriptObjective("venues", "Источники дохода", lambda s: s.activeVenues, 4, _count),
            ScriptObjective("deals", "Сделок закрыто", lambda s: s.dealsCompleted, 25, _count),
        ],
    ),
    CampaignAct(
        id="syndicate",
        number=3,
        title="Синдикат",
        thesis="Экономика превращается в систему, а не в ручное управление.",
        weeks=(61, 85),
        beat="Финансист рынка приносит пять треков улучшений — вместе с рисками.",
        objectives=[
            ScriptObjective("capital", "Казна", lambda s: s.funds, 900_000, _money),
            ScriptObjective(
                "reputation", "Репутация", lambda s: s.reputation, 70,
                lambda v, t: f"{math.floor(v)} / {t}",
            ),
        ],
    ),
    CampaignAct(
        id="reckoning",
        number=4,
        title="Отчёт",
        thesis="Дожить до сотой недели миллионером и удержать имя.",
        weeks=(86, 100),
        beat="Финальный отчёт перед советом: победа или внешнее управление.",
        objectives=[
            ScriptObjective("capital", "Казна", lambda s: s.funds, 1_000_000, _money),
            ScriptObjective(
                "reputation", "Репутация", lambda s: s.reputation, 50,
                lambda v, t: f"{math.floor(v)} / {t}",
            ),
            ScriptObjective(
                "week", "Неделя", lambda s: s.week, 100,
                lambda v, t: f"{min(math.floor(v), t)} / {t}",
            ),
        ],
    ),
]

CAMPAIGN_ACT_BY_ID: dict[str, CampaignAct] = {act.id: act for act in CAMPAIGN_ACTS}


def actForWeek(week: float) -> CampaignAct:
    """The act a campaign is in on the given week (acts cover weeks 1..100)."""
    clamped = week if math.isfinite(week) else 1
    for act in CAMPAIGN_ACTS:
        if clamped >= act.weeks[0] and clamped <= act.weeks[1]:
            return act
    return (
        CAMPAIGN_ACTS[-1]
        if clamped > CAMPAIGN_ACTS[-1].weeks[1]
        else CAMPAIGN_ACTS[0]
    )


@dataclass
class ObjectiveProgress:
    objective: ScriptObjective
    value: float
    done: bool
    percent: int


@dataclass
class ScriptProgress:
    act: CampaignAct
    # 0..1 share of objectives met in the current act.
    objectiveProgress: float
    objectives: list[ObjectiveProgress]
    # Act finished: every objective met.
    actComplete: bool
    # Weeks left in the current act (0 when the act is over).
    weeksLeft: int
    # Previous acts whose objectives were all met.
    completedActs: list[str]


def evaluateScript(
    snapshot: ScriptSnapshot,
    week: float | None = None,
) -> ScriptProgress:
    week = snapshot.week if week is None else week
    act = actForWeek(week)
    objectives: list[ObjectiveProgress] = []
    for objective in act.objectives:
        value = objective.value(snapshot)
        percent = (
            100
            if objective.target <= 0
            else min(100, round((value / objective.target) * 100))
        )
        objectives.append(
            ObjectiveProgress(
                objective=objective,
                value=value,
                done=value >= objective.target,
                percent=percent,
            )
        )
    met = sum(1 for item in objectives if item.done)
    weeksLeft = max(0, act.weeks[1] - math.floor(week))
    # A previous act counts as completed only if its own objectives were met by
    # now — the script is a checklist, not a timeline the player can outrun.
    completedActs: list[str] = [
        previous.id
        for previous in CAMPAIGN_ACTS
        if previous.weeks[1] < act.weeks[0]
        and all(
            objective.value(snapshot) >= objective.target
            for objective in previous.objectives
        )
    ]
    return ScriptProgress(
        act=act,
        objectiveProgress=met / len(objectives),
        objectives=objectives,
        actComplete=met == len(objectives),
        weeksLeft=weeksLeft,
        completedActs=completedActs,
    )


@dataclass
class CampaignActMilestones:
    # The act entered at this week's boundary, or None when unchanged.
    enteredAct: CampaignAct | None
    # The previous act, if its objectives are all met at the transition.
    completedAct: CampaignAct | None


def getCampaignActMilestones(
    previousScript: "CampaignScriptState",
    snapshot: ScriptSnapshot,
) -> CampaignActMilestones:
    """Detects the one-time milestones for a weekly act transition. Completion
    uses the same objective evaluation as the campaign script panel."""
    enteredAct = actForWeek(snapshot.week)
    if previousScript.actId == enteredAct.id:
        return CampaignActMilestones(enteredAct=None, completedAct=None)
    previousAct = CAMPAIGN_ACT_BY_ID[previousScript.actId]
    completedActs = evaluateScript(snapshot, snapshot.week).completedActs
    return CampaignActMilestones(
        enteredAct=enteredAct,
        completedAct=previousAct if previousAct.id in completedActs else None,
    )


def describeAct(act: CampaignAct) -> str:
    """Groomed one-line summary for a header badge."""
    return f"Акт {act.number} · {act.title}"


@dataclass
class CampaignScriptState:
    actId: str
    # Week the act was entered, used to show how long the player has been here.
    enteredWeek: int


def createCampaignScript(week: float) -> CampaignScriptState:
    act = actForWeek(week)
    return CampaignScriptState(actId=act.id, enteredWeek=act.weeks[0])


def normalizeCampaignScript(raw: Any, week: float) -> CampaignScriptState:
    """Normalizes a stored script for a campaign at ``week``. Saves written
    before 0.3.7 have no script at all, and a stored act that the week has
    outgrown is advanced instead of trusted."""
    expected = createCampaignScript(week)
    if not isinstance(raw, dict):
        return expected
    act_id = raw.get("actId")
    if not isinstance(act_id, str):
        return expected
    stored = CAMPAIGN_ACT_BY_ID.get(act_id)
    if stored is None:
        return expected
    # Never let a save keep the player in an act that is behind their week.
    if stored.weeks[1] < actForWeek(week).weeks[0]:
        return expected
    enteredWeek = raw.get("enteredWeek")
    try:
        enteredWeek_num = float(enteredWeek) if enteredWeek is not None else 0.0
    except (TypeError, ValueError):
        enteredWeek_num = 0.0
    return CampaignScriptState(
        actId=stored.id,
        enteredWeek=(
            math.floor(enteredWeek_num)
            if math.isfinite(enteredWeek_num) and enteredWeek_num >= 1
            else stored.weeks[0]
        ),
    )


def advanceCampaignScript(
    script: CampaignScriptState,
    week: float,
) -> CampaignScriptState:
    """Returns the script advanced to the act the week belongs to."""
    act = actForWeek(week)
    if script.actId == act.id:
        return script
    return CampaignScriptState(actId=act.id, enteredWeek=act.weeks[0])
