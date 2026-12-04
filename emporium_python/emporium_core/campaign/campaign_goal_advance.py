"""Meta-progress half of the weekly cycle — port of
``src/campaignGoalAdvance.ts``.

``advanceWeek`` in the web app is a reducer-like body that mixes venue revenue,
contracts, the city and meta-progress. These helpers take the finished numbers
and run the pure part: lifetime stats, achievements, the campaign goal, and the
records board. The caller keeps only the state writes.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from emporium_core.engines.meta_progress import (
    ACHIEVEMENT_BY_ID,
    CampaignSnapshot,
    CampaignBuildInput,
    CampaignGoalStatus,
    GameRecords,
    LeaderboardEntry,
    MetaProgressState,
    WeeklyStatsDelta,
    apply_weekly_stats,
    build_snapshot,
    check_campaign_goal,
    evaluate_achievements,
    record_campaign_result,
    update_game_records,
)
from emporium_core.game_types import WeeklyFinanceReport


@dataclass
class WeeklyMetaInput:
    week: int
    reputation: float
    isBankrupt: bool
    roster: list[object]
    auxiliaryBuildings: list[object]
    metaProgress: MetaProgressState


@dataclass
class WeeklyMetaResult:
    metaProgress: MetaProgressState
    snapshot: CampaignSnapshot
    goalStatus: CampaignGoalStatus
    logs: list[str]


def applyWeeklyMetaProgress(
    input: WeeklyMetaInput,
    funds: float,
    employees: list[object],
    dependents: list[object],
    report: WeeklyFinanceReport,
    statsDelta: WeeklyStatsDelta | None = None,
) -> WeeklyMetaResult:
    """Folds one finished week into the lifetime stats and the campaign goal.
    Pure: returns the next meta-progress and the log lines it generated."""
    snapshot = build_snapshot(
        CampaignBuildInput(
            week=report.week,
            funds=funds,
            reputation=input.reputation,
            isBankrupt=input.isBankrupt,
            roster=input.roster,
            employees=employees,
            auxiliaryBuildings=input.auxiliaryBuildings,
            dependents=dependents,
        )
    )
    meta = apply_weekly_stats(input.metaProgress, report, statsDelta)
    goalStatus = check_campaign_goal(snapshot, meta)
    meta = replace(
        meta,
        goalStatus=goalStatus,
        endingWeek=(
            report.week
            if goalStatus != "ongoing" and meta.endingWeek is None
            else meta.endingWeek
        ),
    )
    achievements, newly = evaluate_achievements(meta, snapshot)
    meta = replace(meta, achievements=achievements)
    logs = [
        f"🏆 Достижение открыто: «{ACHIEVEMENT_BY_ID[achievement_id].title}» — {ACHIEVEMENT_BY_ID[achievement_id].description}."
        for achievement_id in newly
    ]
    return WeeklyMetaResult(
        metaProgress=meta, snapshot=snapshot, goalStatus=goalStatus, logs=logs
    )


@dataclass
class FinishedWeekResult:
    records: GameRecords
    leaderboard: list[LeaderboardEntry]
    ended: bool
    logs: list[str]


def recordFinishedWeek(
    records: GameRecords,
    leaderboard: list[LeaderboardEntry],
    campaignName: str,
    snapshot: CampaignSnapshot,
    metaProgress: MetaProgressState,
    goalStatus: CampaignGoalStatus,
    previousGoalStatus: CampaignGoalStatus,
    funds: float,
    timestamp: str = "",
) -> FinishedWeekResult:
    """Records a finished week on the local records board and, when the
    campaign just ended, on the leaderboard. Returns the values the caller must
    store. ``timestamp`` replaces ``new Date().toLocaleString()``."""
    nextRecords = update_game_records(records, snapshot, campaignName)
    logs: list[str] = []
    nextLeaderboard = leaderboard
    ended = False
    if goalStatus != "ongoing" and previousGoalStatus == "ongoing":
        ended = True
        nextLeaderboard = record_campaign_result(
            leaderboard,
            LeaderboardEntry(
                campaignName=campaignName,
                result=goalStatus,  # goalStatus is "victory" | "defeat" here
                week=snapshot.week,
                peakFunds=max(metaProgress.stats.peakFunds, funds),
                totalRevenue=metaProgress.stats.totalRevenue,
                prestigeLevel=metaProgress.prestige.level,
                date=timestamp,
            ),
        )
        finalRecords = replace(
            nextRecords,
            campaignsCompleted=nextRecords.campaignsCompleted + 1,
            campaignsWon=nextRecords.campaignsWon + (1 if goalStatus == "victory" else 0),
        )
        return FinishedWeekResult(
            records=finalRecords, leaderboard=nextLeaderboard, ended=ended, logs=logs
        )
    return FinishedWeekResult(
        records=nextRecords, leaderboard=nextLeaderboard, ended=ended, logs=logs
    )
