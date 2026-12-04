"""Arena half of the weekly tick — port of the ``advanceArenaSeason`` and
``refreshChallengeBoard`` helpers of ``src/campaignWeek.ts``.

Kept next to the campaign package because the week owns the season lifecycle,
while the rules themselves live in ``emporium_core.arena.career``. Pure apart
from the ``log`` callback.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any, Callable

from emporium_core.arena.career import (
    ArenaSeasonState,
    Challenge,
    SeasonFinale,
    ShooterCareerSave,
    advanceSeasonWeek,
    createSeasonState,
    createShooterCareerSave,
    generateDailyChallenges,
    generateWeeklyChallenges,
    markSeasonRewardsPaid,
    pendingSeasonRewards,
)
from emporium_core.currency import format_money
from emporium_core.rng import RandomFn


@dataclass
class ChallengeBoard:
    daily: list[Challenge]
    weekly: list[Challenge]
    # Week the board was issued for; survives a reload instead of falling back
    # to 0 (which made every board look stale).
    issuedWeek: int


def refreshChallengeBoard(career: ShooterCareerSave, week: float, *, now_ms: float = 0) -> ChallengeBoard:
    """Moves the challenge board onto the week it was issued for."""
    issued_week = math.floor(week) if math.isfinite(week) and week > 0 else 1
    board = career.challenges
    if not isinstance(board, dict) or not board.get("daily") or not board.get("weekly"):
        return ChallengeBoard(
            daily=generateDailyChallenges(career.profile, now_ms=now_ms),
            weekly=generateWeeklyChallenges(career.profile, now_ms=now_ms),
            issuedWeek=issued_week,
        )
    return ChallengeBoard(
        daily=list(board["daily"]),
        weekly=list(board["weekly"]),
        issuedWeek=issued_week,
    )


@dataclass
class ArenaSeasonUpdate:
    # ``None`` only when no career was passed and the caller wants to keep it
    # that way; normally a fresh save is created (see the TS comment).
    career: ShooterCareerSave
    fundsGained: float
    logs: list[str] = field(default_factory=list)


def advanceArenaSeason(
    career: ShooterCareerSave | None,
    week: float,
    *,
    random: RandomFn | None = None,
    now_ms: float = 0,
    log: Callable[[str], None] | None = None,
) -> ArenaSeasonUpdate:
    """Arena season bookkeeping for one campaign week.

    The season lives in the same save as the career profile, moves one week per
    campaign week, and pays every newly crossed reward-ladder step into the
    treasury exactly once.

    A campaign that never played on the arena still has to carry the season —
    otherwise the first tick creates a fresh one, the next tick reads it back as
    "no season", and every week looks like week 1 of season 1.
    """
    lines: list[str] = []

    def emit(message: str) -> None:
        lines.append(message)
        if log is not None:
            log(message)

    save = career if career is not None else createShooterCareerSave(now_ms=now_ms)
    current = save.season if save.season is not None else createSeasonState()
    board = refreshChallengeBoard(save, week, now_ms=now_ms)

    pending = pendingSeasonRewards(current)
    funds_gained = 0.0
    for entry in pending:
        reward = entry["reward"]
        if reward.reward.get("type") == "currency" and isinstance(reward.reward.get("value"), (int, float)):
            funds_gained += float(reward.reward["value"])
            emit(
                f"СЕЗОН АРЕНЫ: достигнут ранг {reward.rankThreshold} — "
                f"награда {format_money(float(reward.reward['value']))} зачислена в казну."
            )
        elif reward.reward.get("type") == "title":
            emit(
                f"СЕЗОН АРЕНЫ: достигнут ранг {reward.rankThreshold} — "
                f"получено звание «{reward.reward.get('value')}»."
            )

    paid = (
        markSeasonRewardsPaid(current, [entry["index"] for entry in pending])
        if pending
        else current
    )
    season, rolled_over = advanceSeasonWeek(paid)
    if rolled_over:
        # The finale prize is written into the fresh season state by finishSeason,
        # so it survives a reload and is banked exactly once here.
        finale: SeasonFinale | None = season.lastFinale
        if finale is not None:
            funds_gained += finale.currency
            emit(
                f"СЕЗОН АРЕНЫ: сезон {current.season} завершён. Место: {finale.tier} "
                f"(ранг {finale.rank}, {finale.matches} матчей, {finale.wins} побед) — "
                f"призовые {format_money(finale.currency)} зачислены в казну."
            )
        emit(f"СЕЗОН АРЕНЫ: стартовал сезон {season.season}.")

    next_save = replace(
        save,
        season=season,
        challenges={
            "daily": board.daily,
            "weekly": board.weekly,
            "issuedWeek": board.issuedWeek,
        },
    )
    return ArenaSeasonUpdate(career=next_save, fundsGained=funds_gained, logs=lines)


def arenaSeasonForSave(saved: Any, week: int) -> ArenaSeasonState:
    """Normalizes the stored season of a save (or starts a fresh one)."""
    exact_season = (saved or {}).get("season") if isinstance(saved, dict) else getattr(saved, "season", None)
    if exact_season is None:
        return createSeasonState()
    if isinstance(exact_season, ArenaSeasonState):
        return exact_season
    return ArenaSeasonState(
        season=int(exact_season.get("season") or 1),
        seasonXp=float(exact_season.get("seasonXp") or 0),
        seasonRank=int(exact_season.get("seasonRank") or 0),
        week=int(exact_season.get("week") or 1),
        paidRewards=list(exact_season.get("paidRewards") or []),
        matches=int(exact_season.get("matches") or 0),
        wins=int(exact_season.get("wins") or 0),
    )
