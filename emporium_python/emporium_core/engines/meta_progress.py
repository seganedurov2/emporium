"""Meta-progress: achievements, campaign goal, prestige, records — port of
``src/metaProgressEngine.ts``.

The localStorage load/save helpers are replaced by an in-memory store so the
system stays headless and unit-testable (round-trip preserved).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, replace
from typing import Literal

from emporium_core.game_types import WeeklyFinanceReport

AchievementId = Literal[
    "first_auction_sale", "auction_tycoon", "auction_whale", "first_caravan", "caravan_mogul",
    "raid_survivor", "first_capture", "capture_king", "first_slave", "slave_empire",
    "first_employee", "staff_empire", "first_building", "tycoon_100k", "tycoon_1m", "tycoon_10m",
    "week_10", "week_50", "week_100", "reputation_peak", "bankruptcy", "loan_shark", "debt_free",
    "midwife", "campaign_victory", "first_progression", "progression_master", "first_race", "derby",
]


@dataclass(frozen=True, slots=True)
class AchievementDef:
    id: AchievementId
    title: str
    description: str


ACHIEVEMENTS: list[AchievementDef] = [
    AchievementDef("first_auction_sale", "Первый торг", "Продать первый лот на аукционе"),
    AchievementDef("auction_tycoon", "Аукционный магнат", "Продать 25 лотов на аукционе"),
    AchievementDef("auction_whale", "Кит аукциона", "Продать один лот за $500 000+"),
    AchievementDef("first_caravan", "Первый караван", "Отправить караван в путь"),
    AchievementDef("caravan_mogul", "Караванный магнат", "Завершить 10 караванов с прибылью"),
    AchievementDef("raid_survivor", "Сквозь засаду", "Провести караван через нападение и доставить груз"),
    AchievementDef("first_capture", "Первая операция", "Завершить операцию захвата"),
    AchievementDef("capture_king", "Охотник за головами", "Завершить 10 операций захвата"),
    AchievementDef("first_slave", "Первый раб", "Завести первого раба в компании"),
    AchievementDef("slave_empire", "Империя рабов", "Держать 25 рабов одновременно"),
    AchievementDef("first_employee", "Первый наём", "Нанять первого сотрудника"),
    AchievementDef("staff_empire", "Корпорация", "Держать 20 сотрудников одновременно"),
    AchievementDef("first_building", "Первый камень", "Построить первое вспомогательное здание"),
    AchievementDef("tycoon_100k", "Капиталист", "Достичь казны в $100 000"),
    AchievementDef("tycoon_1m", "Миллионер", "Достичь казны в $1 000 000"),
    AchievementDef("tycoon_10m", "Имперец", "Достичь казны в $10 000 000"),
    AchievementDef("week_10", "Десятая неделя", "Дожить до 10-й недели кампании"),
    AchievementDef("week_50", "Полвека", "Дожить до 50-й недели кампании"),
    AchievementDef("week_100", "Столетие", "Дожить до 100-й недели кампании"),
    AchievementDef("reputation_peak", "Безупречная репутация", "Поднять репутацию синдиката до 100"),
    AchievementDef("bankruptcy", "Банкрот", "Объявить банкротство синдиката"),
    AchievementDef("loan_shark", "Долговая яма", "Взять 3 займа за кампанию"),
    AchievementDef("debt_free", "Свободен от долгов", "Полностью погасить заём"),
    AchievementDef("midwife", "Поколение", "Первое рождение в компании"),
    AchievementDef("campaign_victory", "Победа кампании", "Выполнить цель кампании"),
    AchievementDef("first_progression", "Первый H-предмет", "Продать первый специальный предмет прогрессии с аукциона"),
    AchievementDef("progression_master", "Мастер прогрессии", "Продать 10 специальных предметов прогрессии"),
    AchievementDef("first_race", "Первый круг", "Выиграть первый заезд на ипподроме"),
    AchievementDef("derby", "Дерби", "Выиграть заезд с призовым фондом 10 000 БИН+"),
]

ACHIEVEMENT_BY_ID: dict[AchievementId, AchievementDef] = {d.id: d for d in ACHIEVEMENTS}


@dataclass(slots=True)
class LifetimeStats:
    totalRevenue: float = 0
    totalExpenses: float = 0
    totalNetIncome: float = 0
    peakFunds: float = 0
    peakWeek: int = 0
    auctionsCompleted: int = 0
    auctionBestSale: float = 0
    caravansDispatched: int = 0
    caravansCompleted: int = 0
    caravansLost: int = 0
    raidsSurvived: int = 0
    captureOpsCompleted: int = 0
    slavesAcquired: int = 0
    employeesHired: int = 0
    buildingsConstructed: int = 0
    loansTaken: int = 0
    loansRepaid: int = 0
    births: int = 0
    progressionItemsSold: int = 0
    racesWon: int = 0
    raceEarnings: float = 0
    raceBestPurse: float = 0


@dataclass(slots=True)
class PrestigeState:
    level: int = 0
    victories: int = 0
    progressionPoints: int = 0


CampaignGoalStatus = Literal["ongoing", "victory", "defeat"]


@dataclass(slots=True)
class MetaProgressState:
    achievements: dict[AchievementId, int] = field(default_factory=dict)
    stats: LifetimeStats = field(default_factory=LifetimeStats)
    prestige: PrestigeState = field(default_factory=PrestigeState)
    goalStatus: CampaignGoalStatus = "ongoing"
    endingWeek: int | None = None


CAMPAIGN_GOAL_WEEK = 100
CAMPAIGN_GOAL_FUNDS = 1_000_000
CAMPAIGN_GOAL_REPUTATION = 50

PRESTIGE_REVENUE_BONUS_PER_LEVEL = 0.25
PRESTIGE_STARTING_FUNDS_BONUS_PER_LEVEL = 0.5
PROGRESSION_REVENUE_BONUS_PER_5 = 0.10


def create_empty_lifetime_stats() -> LifetimeStats:
    return LifetimeStats()


def create_initial_meta_progress() -> MetaProgressState:
    return MetaProgressState()


def prestige_revenue_multiplier(level: int) -> float:
    return 1 + max(0, math.floor(level)) * PRESTIGE_REVENUE_BONUS_PER_LEVEL


def prestige_starting_funds(base_funds: float, level: int) -> int:
    return math.floor(max(0, base_funds) * (1 + max(0, math.floor(level)) * PRESTIGE_STARTING_FUNDS_BONUS_PER_LEVEL))


def progression_revenue_multiplier(points: int) -> float:
    return 1 + max(0, math.floor(points / 5)) * PROGRESSION_REVENUE_BONUS_PER_5


@dataclass(slots=True)
class CampaignSnapshot:
    week: int
    funds: float
    reputation: float
    isBankrupt: bool
    rosterSize: int
    slaveCount: int
    employeeCount: int
    buildingCount: int
    dependentsCount: int


@dataclass(slots=True)
class CampaignBuildInput:
    week: float
    funds: float
    reputation: float
    isBankrupt: bool
    roster: list[object]
    employees: list[object]
    auxiliaryBuildings: list[object]
    dependents: list[object]


def build_snapshot(state: CampaignBuildInput) -> CampaignSnapshot:
    return CampaignSnapshot(
        week=max(1, math.floor(state.week)),
        funds=math.floor(state.funds),
        reputation=max(0, min(100, math.floor(state.reputation))),
        isBankrupt=state.isBankrupt is True,
        rosterSize=len(state.roster),
        slaveCount=sum(1 for c in state.roster if getattr(c, "isSlave", False) is True),
        employeeCount=len(state.employees),
        buildingCount=sum(1 for b in state.auxiliaryBuildings if getattr(b, "level", 0) > 0),
        dependentsCount=len(state.dependents),
    )


@dataclass(slots=True)
class WeeklyStatsDelta:
    caravansDispatched: int = 0
    caravansCompleted: int = 0
    caravansLost: int = 0
    raidsSurvived: int = 0
    captureOpsCompleted: int = 0
    slavesAcquired: int = 0
    employeesHired: int = 0
    buildingsConstructed: int = 0
    births: int = 0
    racesWon: int = 0
    raceBestPurse: int | None = None


def _non_negative(value: int | None) -> int:
    return value if value is not None and math.isfinite(value) and value > 0 else 0


def apply_weekly_stats(
    meta: MetaProgressState,
    report: WeeklyFinanceReport,
    delta: WeeklyStatsDelta | None = None,
) -> MetaProgressState:
    delta = delta or WeeklyStatsDelta()
    stats = replace(meta.stats)
    r = report.revenue
    e = report.expenses
    stats.totalRevenue += max(0, math.floor(
        r.get("venue", 0) + r.get("caravans", 0) + r.get("captureOps", 0) + r.get("contracts", 0)
        + r.get("salon", 0) + r.get("city", 0) + r.get("arena", 0) + r.get("sponsorships", 0)
        + r.get("arenaSeason", 0) + r.get("race", 0)
    ))
    stats.totalExpenses += max(0, math.floor(
        e.get("wages", 0) + e.get("hospital", 0) + e.get("restZone", 0) + e.get("staffSlots", 0)
        + e.get("loanPayment", 0) + e.get("city", 0) + e.get("buildings", 0) + e.get("arena", 0) + e.get("race", 0)
    ))
    stats.totalNetIncome += math.floor(report.netIncome)
    if report.treasuryAfter > stats.peakFunds:
        stats.peakFunds = math.floor(report.treasuryAfter)
        stats.peakWeek = report.week
    stats.caravansDispatched += _non_negative(delta.caravansDispatched)
    stats.caravansCompleted += _non_negative(delta.caravansCompleted)
    stats.caravansLost += _non_negative(delta.caravansLost)
    stats.raidsSurvived += _non_negative(delta.raidsSurvived)
    stats.captureOpsCompleted += _non_negative(delta.captureOpsCompleted)
    stats.slavesAcquired += _non_negative(delta.slavesAcquired)
    stats.employeesHired += _non_negative(delta.employeesHired)
    stats.buildingsConstructed += _non_negative(delta.buildingsConstructed)
    stats.births += _non_negative(delta.births)
    stats.racesWon += _non_negative(delta.racesWon)
    if delta.raceBestPurse is not None and delta.raceBestPurse > stats.raceBestPurse:
        stats.raceBestPurse = delta.raceBestPurse
    return replace(meta, stats=stats)


def register_auction_sale(meta: MetaProgressState, proceeds: float) -> MetaProgressState:
    stats = replace(meta.stats)
    stats.auctionsCompleted += 1
    stats.auctionBestSale = max(stats.auctionBestSale, math.floor(proceeds))
    return replace(meta, stats=stats)


def register_progression_sale(meta: MetaProgressState) -> MetaProgressState:
    stats = replace(meta.stats)
    stats.progressionItemsSold += 1
    return replace(meta, stats=stats)


def register_race_win(meta: MetaProgressState, purse: float) -> MetaProgressState:
    stats = replace(meta.stats)
    stats.racesWon += 1
    stats.raceEarnings += math.floor(purse)
    stats.raceBestPurse = max(stats.raceBestPurse, math.floor(purse))
    return replace(meta, stats=stats)


def register_loan_taken(meta: MetaProgressState) -> MetaProgressState:
    return replace(meta, stats=replace(meta.stats, loansTaken=meta.stats.loansTaken + 1))


def register_loan_repaid(meta: MetaProgressState) -> MetaProgressState:
    return replace(meta, stats=replace(meta.stats, loansRepaid=meta.stats.loansRepaid + 1))


def register_caravan_dispatched(meta: MetaProgressState) -> MetaProgressState:
    return replace(meta, stats=replace(meta.stats, caravansDispatched=meta.stats.caravansDispatched + 1))


def register_building_constructed(meta: MetaProgressState) -> MetaProgressState:
    return replace(meta, stats=replace(meta.stats, buildingsConstructed=meta.stats.buildingsConstructed + 1))


_ACHIEVEMENT_RULES: list[tuple[AchievementId, object]] = [
    ("first_auction_sale", lambda s, st, g: st.auctionsCompleted >= 1),
    ("auction_tycoon", lambda s, st, g: st.auctionsCompleted >= 25),
    ("auction_whale", lambda s, st, g: st.auctionBestSale >= 500_000),
    ("first_caravan", lambda s, st, g: st.caravansDispatched >= 1),
    ("caravan_mogul", lambda s, st, g: st.caravansCompleted >= 10),
    ("raid_survivor", lambda s, st, g: st.raidsSurvived >= 1),
    ("first_capture", lambda s, st, g: st.captureOpsCompleted >= 1),
    ("capture_king", lambda s, st, g: st.captureOpsCompleted >= 10),
    ("first_slave", lambda s, st, g: s.slaveCount >= 1 or st.slavesAcquired >= 1),
    ("slave_empire", lambda s, st, g: s.slaveCount >= 25),
    ("first_employee", lambda s, st, g: st.employeesHired >= 1),
    ("staff_empire", lambda s, st, g: s.employeeCount >= 20),
    ("first_building", lambda s, st, g: st.buildingsConstructed >= 1),
    ("tycoon_100k", lambda s, st, g: s.funds >= 100_000),
    ("tycoon_1m", lambda s, st, g: s.funds >= 1_000_000),
    ("tycoon_10m", lambda s, st, g: s.funds >= 10_000_000),
    ("week_10", lambda s, st, g: s.week >= 10),
    ("week_50", lambda s, st, g: s.week >= 50),
    ("week_100", lambda s, st, g: s.week >= 100),
    ("reputation_peak", lambda s, st, g: s.reputation >= 100),
    ("bankruptcy", lambda s, st, g: s.isBankrupt),
    ("loan_shark", lambda s, st, g: st.loansTaken >= 3),
    ("debt_free", lambda s, st, g: st.loansRepaid >= 1),
    ("midwife", lambda s, st, g: st.births >= 1),
    ("campaign_victory", lambda s, st, g: g == "victory"),
    ("first_progression", lambda s, st, g: st.progressionItemsSold >= 1),
    ("progression_master", lambda s, st, g: st.progressionItemsSold >= 10),
    ("first_race", lambda s, st, g: st.racesWon >= 1),
    ("derby", lambda s, st, g: st.raceBestPurse >= 10_000),
]


def evaluate_achievements(
    meta: MetaProgressState,
    snapshot: CampaignSnapshot,
) -> tuple[dict[AchievementId, int], list[AchievementId]]:
    achievements = dict(meta.achievements)
    newly: list[AchievementId] = []
    for aid, test in _ACHIEVEMENT_RULES:
        if aid in achievements:
            continue
        if bool(test(snapshot, meta.stats, meta.goalStatus)):  # type: ignore[operator]
            achievements[aid] = snapshot.week
            newly.append(aid)
    return achievements, newly


def check_campaign_goal(snapshot: CampaignSnapshot, meta: MetaProgressState) -> CampaignGoalStatus:
    if meta.goalStatus in ("victory", "defeat"):
        return meta.goalStatus
    if snapshot.isBankrupt:
        return "defeat"
    if (
        snapshot.week >= CAMPAIGN_GOAL_WEEK
        and snapshot.funds >= CAMPAIGN_GOAL_FUNDS
        and snapshot.reputation >= CAMPAIGN_GOAL_REPUTATION
    ):
        return "victory"
    return "ongoing"


@dataclass(slots=True)
class GameRecords:
    bestWeek: int = 0
    bestWeekCampaign: str = ""
    peakFunds: float = 0
    peakFundsCampaign: str = ""
    campaignsCompleted: int = 0
    campaignsWon: int = 0


@dataclass(slots=True)
class LeaderboardEntry:
    campaignName: str
    result: str
    week: int
    peakFunds: float
    totalRevenue: float
    prestigeLevel: int
    date: str


LEADERBOARD_LIMIT = 10
RECORDS_STORAGE_KEY = "emporium_records_v1"
LEADERBOARD_STORAGE_KEY = "emporium_leaderboard_v1"

_STORE: dict[str, str] = {}


def create_empty_records() -> GameRecords:
    return GameRecords()


def update_game_records(records: GameRecords, snapshot: CampaignSnapshot, campaign_name: str) -> GameRecords:
    next_records = replace(records)
    if snapshot.week > next_records.bestWeek:
        next_records.bestWeek = snapshot.week
        next_records.bestWeekCampaign = campaign_name
    if snapshot.funds > next_records.peakFunds:
        next_records.peakFunds = snapshot.funds
        next_records.peakFundsCampaign = campaign_name
    return next_records


def record_campaign_result(entries: list[LeaderboardEntry], entry: LeaderboardEntry) -> list[LeaderboardEntry]:
    combined = [entry, *entries]
    combined.sort(
        key=lambda e: (
            1 if e.result == "victory" else 0,
            e.week,
            e.peakFunds,
        ),
        reverse=True,
    )
    return combined[:LEADERBOARD_LIMIT]


def _num(value: object) -> int:
    try:
        parsed = math.floor(float(value))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0
    return max(0, parsed) if math.isfinite(parsed) else 0


def load_game_records() -> GameRecords:
    raw = _STORE.get(RECORDS_STORAGE_KEY)
    if not raw:
        return create_empty_records()
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return create_empty_records()
    if not isinstance(parsed, dict):
        return create_empty_records()
    best_week_campaign = parsed.get("bestWeekCampaign")
    peak_funds_campaign = parsed.get("peakFundsCampaign")
    return GameRecords(
        bestWeek=_num(parsed.get("bestWeek")),
        bestWeekCampaign=best_week_campaign if isinstance(best_week_campaign, str) else "",
        peakFunds=_num(parsed.get("peakFunds")),
        peakFundsCampaign=peak_funds_campaign if isinstance(peak_funds_campaign, str) else "",
        campaignsCompleted=_num(parsed.get("campaignsCompleted")),
        campaignsWon=_num(parsed.get("campaignsWon")),
    )


def save_game_records(records: GameRecords) -> None:
    _STORE[RECORDS_STORAGE_KEY] = json.dumps(
        {
            "bestWeek": records.bestWeek,
            "bestWeekCampaign": records.bestWeekCampaign,
            "peakFunds": records.peakFunds,
            "peakFundsCampaign": records.peakFundsCampaign,
            "campaignsCompleted": records.campaignsCompleted,
            "campaignsWon": records.campaignsWon,
        }
    )


def load_leaderboard() -> list[LeaderboardEntry]:
    raw = _STORE.get(LEADERBOARD_STORAGE_KEY)
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return []
    if not isinstance(parsed, list):
        return []
    entries: list[LeaderboardEntry] = []
    for entry in parsed:
        if not isinstance(entry, dict):
            continue
        raw_result = entry.get("result")
        result = raw_result if raw_result in ("victory", "defeat", "retired") else "retired"
        raw_name = entry.get("campaignName")
        campaign_name = raw_name if isinstance(raw_name, str) else "Безымянный синдикат"
        raw_date = entry.get("date")
        date = raw_date if isinstance(raw_date, str) else ""
        entries.append(
            LeaderboardEntry(
                campaignName=campaign_name,
                result=result,
                week=max(1, _num(entry.get("week")) or 1),
                peakFunds=_num(entry.get("peakFunds")),
                totalRevenue=_num(entry.get("totalRevenue")),
                prestigeLevel=_num(entry.get("prestigeLevel")),
                date=date,
            )
        )
    return entries[:LEADERBOARD_LIMIT]


def save_leaderboard(entries: list[LeaderboardEntry]) -> None:
    _STORE[LEADERBOARD_STORAGE_KEY] = json.dumps(
        [
            {
                "campaignName": e.campaignName,
                "result": e.result,
                "week": e.week,
                "peakFunds": e.peakFunds,
                "totalRevenue": e.totalRevenue,
                "prestigeLevel": e.prestigeLevel,
                "date": e.date,
            }
            for e in entries[:LEADERBOARD_LIMIT]
        ]
    )