"""Tests for ``emporium_core.campaign.arena_season`` — the arena half of the
weekly tick (``advanceArenaSeason`` in ``src/campaignWeek.ts``)."""
from __future__ import annotations

import pytest

from emporium_core.arena.career import (
    ArenaSeasonState,
    createSeasonState,
    createShooterCareerSave,
)
from emporium_core.campaign import arena_season as ars
from emporium_core.currency import format_money

from week_fixtures import load_all

FIXTURES = load_all()
FIXTURE_IDS = [fixture.name for fixture in FIXTURES]


def test_first_tick_creates_the_season_for_a_campaign_without_arena() -> None:
    update = ars.advanceArenaSeason(None, week=2)
    assert update.career.season is not None
    assert update.career.season.week == 2
    assert update.fundsGained == 0
    assert update.career.challenges is not None
    assert update.career.challenges["issuedWeek"] == 2


def test_season_moves_one_week_per_tick() -> None:
    save = createShooterCareerSave()
    week = 1
    for expected in (2, 3, 4):
        update = ars.advanceArenaSeason(save, week=week)
        save = update.career
        assert save.season.week == expected
        week += 1


def test_crossed_reward_step_pays_into_the_treasury_once() -> None:
    save = createShooterCareerSave()
    save = ars.advanceArenaSeason(save, week=1).career
    # Season rank 2 crosses ladder steps 0 (1000) and 1 (2000).
    save.season = ArenaSeasonState(
        season=1, seasonXp=3000, seasonRank=2, week=3, paidRewards=[],
    )
    first = ars.advanceArenaSeason(save, week=3)
    assert first.fundsGained == 3000
    assert any("ранг 1" in line for line in first.logs)
    assert any("ранг 2" in line for line in first.logs)
    assert any("ранг 2" in line for line in first.logs)
    # Second tick with the same rank must not pay again.
    second = ars.advanceArenaSeason(first.career, week=4)
    assert second.fundsGained == 0
    assert second.logs == []


def test_title_reward_is_logged_without_currency() -> None:
    save = createShooterCareerSave()
    save.season = ArenaSeasonState(season=1, seasonXp=0, seasonRank=6, week=2, paidRewards=[0, 1, 2])
    update = ars.advanceArenaSeason(save, week=2)
    assert update.fundsGained == 0
    assert any("звание" in line for line in update.logs)


def test_season_rollover_pays_the_finale_prize() -> None:
    save = createShooterCareerSave()
    save.season = ArenaSeasonState(
        season=1, seasonXp=5000, seasonRank=9, week=8, paidRewards=[0, 1, 2, 3, 4],
        matches=10, wins=6,
    )
    update = ars.advanceArenaSeason(save, week=8)
    assert update.career.season is not None
    assert update.career.season.season == 2
    assert update.career.season.week == 1
    assert update.fundsGained == 25000  # «Призёр сезона»
    assert any("сезон 1 завершён" in line for line in update.logs)
    assert any("стартовал сезон 2" in line for line in update.logs)


def test_challenge_board_keeps_generated_challenges_and_stamps_the_week() -> None:
    save = createShooterCareerSave(now_ms=100)
    board = ars.refreshChallengeBoard(save, 12)
    assert board.issuedWeek == 12
    assert len(board.daily) == 5 and len(board.weekly) == 3
    # Existing board is preserved, only the window shifts.
    again = ars.refreshChallengeBoard(save, 13)
    assert [c.id for c in again.daily] == [c.id for c in board.daily]
    assert again.issuedWeek == 13


def test_challenge_board_rebuilds_when_empty() -> None:
    save = createShooterCareerSave()
    save.challenges = None
    board = ars.refreshChallengeBoard(save, 4)
    assert board.daily and board.weekly
    assert board.issuedWeek == 4


def test_challenge_board_invalid_week_falls_back_to_one() -> None:
    save = createShooterCareerSave()
    assert ars.refreshChallengeBoard(save, float("nan")).issuedWeek == 1
    assert ars.refreshChallengeBoard(save, 0).issuedWeek == 1


def test_log_callback_receives_every_line() -> None:
    seen: list[str] = []
    save = createShooterCareerSave()
    save.season = ArenaSeasonState(season=1, seasonXp=0, seasonRank=1, week=2, paidRewards=[])
    ars.advanceArenaSeason(save, week=2, log=seen.append)
    assert seen and seen == ars.advanceArenaSeason(save, week=2).logs


def test_money_is_rendered_through_the_shared_formatter() -> None:
    save = createShooterCareerSave()
    save.season = ArenaSeasonState(season=1, seasonXp=0, seasonRank=1, week=2, paidRewards=[])
    update = ars.advanceArenaSeason(save, week=2)
    assert format_money(1000) in update.logs[0]


@pytest.mark.parametrize("fixture", FIXTURES, ids=FIXTURE_IDS)
def test_reference_season_counters(fixture) -> None:
    """The season in each fixture's output is what one tick per week produces."""
    expected = fixture.expected["shooterCareer"]["season"]
    stored = (fixture.state.get("shooterCareer") or {}).get("season")
    save = createShooterCareerSave()
    if stored is not None:
        save.season = ars.arenaSeasonForSave({"season": stored}, fixture.state["week"])
        assert save.season == ArenaSeasonState(
            season=int(stored["season"]),
            seasonXp=float(stored["seasonXp"]),
            seasonRank=int(stored["seasonRank"]),
            week=int(stored["week"]),
            paidRewards=list(stored.get("paidRewards") or []),
            matches=int(stored.get("matches") or 0),
            wins=int(stored.get("wins") or 0),
        )
    week = fixture.state["week"]
    for _ in range(fixture.weeks):
        week += 1
        save = ars.advanceArenaSeason(save, week=week).career
    assert save.season is not None
    assert save.season.week == expected["week"]
    assert save.season.season == expected["season"]
    assert save.season.seasonXp == expected["seasonXp"]
    assert save.season.seasonRank == expected["seasonRank"]


def test_arena_season_for_save_normalizes() -> None:
    assert ars.arenaSeasonForSave(None, 5) == createSeasonState()
    raw = {"season": 2, "seasonXp": 120, "seasonRank": 1, "week": 4, "paidRewards": [0], "matches": 3, "wins": 2}
    season = ars.arenaSeasonForSave({"season": raw}, 4)
    assert season.season == 2 and season.seasonXp == 120
    assert season.paidRewards == [0] and season.matches == 3
    existing = createSeasonState()
    assert ars.arenaSeasonForSave({"season": existing}, 1) is existing
