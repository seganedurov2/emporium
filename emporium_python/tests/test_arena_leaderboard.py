"""Parity tests for ``emporium_core.arena.arena_leaderboard`` (port of
``src/shooter/arenaLeaderboard.ts``) — mirrors ``arenaLeaderboard.test.ts``."""
from __future__ import annotations

from emporium_core.arena import arena_leaderboard as lb


def test_scores_a_match_as_3_points_plus_one_per_8_season_xp() -> None:
    assert lb.seasonPoints(0, 0) == 0
    assert lb.seasonPoints(1, 0) == lb.POINTS_PER_MATCH
    assert lb.seasonPoints(2, lb.XP_PER_POINT) == 2 * lb.POINTS_PER_MATCH + 1
    assert lb.seasonPoints(0, lb.XP_PER_POINT * 3 + 7) == 3


def test_never_scores_negative_xp() -> None:
    assert lb.seasonPoints(0, -500) == 0


def test_places_every_entry_once_with_contiguous_positions() -> None:
    table = lb.buildLeaderboard("Player", 5, 3, 4000, 3)
    assert len(table) > 1
    assert [e.position for e in table] == list(range(1, len(table) + 1))
    assert len({e.id for e in table}) == len(table)


def test_sorts_by_points_descending() -> None:
    table = lb.buildLeaderboard("Player", 2, 1, 100, 1)
    for i in range(1, len(table)):
        assert table[i - 1].points >= table[i].points


def test_flags_exactly_one_player_row_and_reports_placement() -> None:
    table = lb.buildLeaderboard("Player", 5, 3, 4000, 3)
    assert sum(1 for e in table if e.isPlayer) == 1
    player = next(e for e in table if e.isPlayer)
    assert lb.playerPosition(table) == player.position


def test_a_stronger_season_climbs_the_table() -> None:
    weak = lb.playerPosition(lb.buildLeaderboard("P", 1, 0, 100, 0))
    strong = lb.playerPosition(lb.buildLeaderboard("P", 30, 25, 90000, 12))
    assert strong <= weak
    assert strong == 1


def test_counts_only_matches_inside_the_season_window() -> None:
    history = [
        {"timestamp": 1000, "result": "win", "xpEarned": 300},
        {"timestamp": 5000, "result": "loss", "xpEarned": 120},
        {"timestamp": 9000, "result": "win", "xpEarned": 250},
    ]
    assert lb.seasonTallies(history, 4000) == {"matches": 2, "wins": 1, "xp": 370}
    assert lb.seasonTallies(history, 0) == {"matches": 3, "wins": 2, "xp": 670}


def test_fixed_rival_roster() -> None:
    assert len(lb.RIVALS) == 7
    assert lb.RIVALS[0].name == "Obsidian Kestrel"
