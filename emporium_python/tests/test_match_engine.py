"""Tests for ``emporium_core.arena.match_engine`` — the pure rules of
``src/shooter/matchEngine.ts`` (lifecycle, zone, combat, scoring, respawn)."""
from __future__ import annotations

import math

import pytest

from emporium_core.arena import match_engine as me
from emporium_core.arena.types import Vector3, ZoneState


# ---------------------------------------------------------------- creation


def test_create_match_starts_in_warmup() -> None:
    match = me.create_match([
        me.create_player("a", "Альфа", "alpha"),
        me.create_player("b", "Браво", "bravo"),
    ])
    assert match.phase == "warmup"
    assert match.warmupTimeRemaining == me.WARMUP_SECONDS
    assert match.timeRemaining == 300
    assert set(match.scores) == {"alpha", "bravo", "charlie", "delta"}
    assert len(match.players) == 2


def test_create_player_is_unbound_and_armed() -> None:
    player = me.create_player("p", "Игрок", "alpha")
    assert player.isBound is False
    assert player.health == player.maxHealth == 100
    assert player.stamina == 100
    assert player.loadout.primary is not None
    assert player.binds == 0 and player.kills == 0


def test_spawn_positions_are_symmetric() -> None:
    alpha = me.spawn_position_for_team("alpha")
    bravo = me.spawn_position_for_team("bravo")
    assert alpha.x == pytest.approx(20) and alpha.z == pytest.approx(0)
    assert bravo.x == pytest.approx(-20) and abs(bravo.z) < 1e-9
    # distance from the centre is the spawn radius
    assert math.hypot(alpha.x, alpha.z) == pytest.approx(20)


def test_default_settings_follow_the_menu() -> None:
    settings = me.default_settings()
    assert settings.mode == "team_deathmatch"
    assert settings.scoreLimit == 20
    assert settings.timeLimit == 300
    assert settings.respawnTime == 5
    assert len(settings.weaponsAllowed) == 17


# ---------------------------------------------------------------- lifecycle


def test_warmup_counts_down_then_goes_active() -> None:
    match = me.create_match([me.create_player("a", "A", "alpha")])
    for expected in (2, 1, 0):
        match = me.tick_second(match)
        assert match.warmupTimeRemaining == expected
    assert match.phase == "active"


def test_start_and_begin_active_phases() -> None:
    match = me.create_match([me.create_player("a", "A", "alpha")])
    match = me.start_match(match)
    assert match.phase == "starting"
    match = me.begin_active(match, now_ms=1000)
    assert match.phase == "active"
    assert match.startedAt == 1000


def test_begin_active_keeps_the_first_started_at() -> None:
    match = me.create_match([me.create_player("a", "A", "alpha")])
    match = me.begin_active(match, now_ms=1000)
    again = me.begin_active(match, now_ms=9999)
    assert again.startedAt == 1000


def test_time_limit_ends_the_match_with_the_leader() -> None:
    match = me.create_match([me.create_player("a", "A", "alpha"), me.create_player("b", "B", "bravo")])
    match = me.begin_active(me.start_match(match))
    match = me.award("bravo", 5, match)
    match = match.__class__(**{**match.__dict__, "timeRemaining": 1.0})
    match = me.tick_second(match)
    assert match.phase == "ended"
    assert match.winner == "bravo"


def test_alpha_wins_ties() -> None:
    match = me.create_match([me.create_player("a", "A", "alpha")])
    assert me.leader_and_winner(match) == "alpha"
    match = me.award("bravo", 3, match)
    assert me.leader_and_winner(match) == "bravo"


def test_end_match_stamps_ended_at() -> None:
    match = me.create_match([me.create_player("a", "A", "alpha")])
    ended = me.end_match(match, "alpha", now_ms=5000)
    assert ended.phase == "ended" and ended.winner == "alpha"
    assert ended.endedAt == 5000


# ---------------------------------------------------------------- zone


def test_zone_shrinks_and_damages_outside_players() -> None:
    inside = me.create_player("in", "Внутри", "alpha", Vector3(0, 0, 0))
    outside = me.create_player("out", "Снаружи", "bravo", Vector3(100, 0, 0))
    match = me.create_match([inside, outside])
    match = me.begin_active(me.start_match(match))
    match = match.__class__(**{
        **match.__dict__,
        "zone": ZoneState(center=Vector3(0, 0, 0), radius=30, shrinkRate=5),
    })
    match = me.tick_second(match)
    assert match.zone is not None and match.zone.radius == 25
    assert match.players["in"].health == 100
    assert match.players["out"].health == 95


def test_zone_never_shrinks_below_the_minimum() -> None:
    match = me.create_match([me.create_player("a", "A", "alpha")])
    match = me.begin_active(me.start_match(match))
    match = match.__class__(**{
        **match.__dict__,
        "zone": ZoneState(center=Vector3(), radius=6, shrinkRate=5),
    })
    for _ in range(5):
        match = me.tick_second(match)
    assert match.zone is not None and match.zone.radius == me.ZONE_MIN_RADIUS


def test_bound_players_ignore_zone_damage() -> None:
    player = me.create_player("p", "P", "alpha", Vector3(100, 0, 0))
    player = player.__class__(**{**player.__dict__, "isBound": True})
    match = me.create_match([player])
    match = me.begin_active(me.start_match(match))
    match = match.__class__(**{
        **match.__dict__,
        "zone": ZoneState(center=Vector3(), radius=10, shrinkRate=0),
    })
    assert me.tick_second(match).players["p"].health == 100


# ---------------------------------------------------------------- scoring


def test_register_bind_scores_and_binds_the_victim() -> None:
    match = me.create_match([
        me.create_player("a", "Альфа", "alpha"),
        me.create_player("b", "Браво", "bravo"),
    ])
    match = me.register_bind(match, "a", "b")
    assert match.players["a"].binds == 1
    assert match.players["a"].score == 10
    assert match.players["b"].isBound is True
    assert match.players["b"].health == 0
    assert match.scores["alpha"] == 10


def test_register_bind_ignores_friendly_fire() -> None:
    match = me.create_match([
        me.create_player("a", "Альфа", "alpha"),
        me.create_player("a2", "Альфа-2", "alpha"),
    ])
    assert me.register_bind(match, "a", "a2") is match


def test_bind_at_the_score_limit_ends_the_match() -> None:
    match = me.create_match([
        me.create_player("a", "Альфа", "alpha"),
        me.create_player("b", "Браво", "bravo"),
    ])
    match = me.award("alpha", 15, match)  # 15 + 10 from the bind = 25 >= 20
    match = me.register_bind(match, "a", "b")
    assert match.phase == "ended"
    assert match.winner == "alpha"


def test_register_capture_and_revive() -> None:
    match = me.create_match([
        me.create_player("a", "Альфа", "alpha"),
        me.create_player("b", "Браво", "bravo"),
    ])
    captured = me.register_capture(match, "a", points=25)
    assert captured.players["a"].captures == 1
    assert captured.players["a"].score == 25
    assert captured.scores["alpha"] == 25
    assert captured.phase == "ended" and captured.winner == "alpha"

    bound = me.register_bind(match, "a", "b")
    revived = me.register_revive(bound, "a", "b")
    assert revived.players["a"].revives == 1
    assert revived.players["b"].isBound is False
    assert revived.players["b"].health >= 50


def test_mvp_prefers_score_then_binds() -> None:
    match = me.create_match([
        me.create_player("a", "Альфа", "alpha"),
        me.create_player("b", "Браво", "bravo"),
    ])
    match = me.register_bind(match, "a", "b")
    assert me.mvp_of(match) == "a"


# ---------------------------------------------------------------- respawn


def test_respawn_resets_the_player() -> None:
    match = me.create_match([
        me.create_player("a", "Альфа", "alpha"),
        me.create_player("b", "Браво", "bravo"),
    ])
    match = me.register_bind(match, "a", "b")
    assert "b" in me.players_to_respawn(match)
    match = me.respawn(match, "b")
    player = match.players["b"]
    assert player.isBound is False
    assert player.health == player.maxHealth
    assert player.bindLevel == 0
    assert (player.position.x, player.position.z) == pytest.approx((-20, 0), abs=1e-6)
    assert me.players_to_respawn(match) == []


def test_respawn_unknown_player_is_a_noop() -> None:
    match = me.create_match([me.create_player("a", "A", "alpha")])
    assert me.respawn(match, "ghost") is match


# ---------------------------------------------------------------- snapshot


def test_snapshot_reports_the_hud_fields() -> None:
    match = me.create_match([
        me.create_player("a", "Альфа", "alpha"),
        me.create_player("b", "Браво", "bravo"),
    ])
    match = me.register_bind(match, "a", "b")
    snap = me.snapshot(match)
    assert snap.phase == "warmup"
    assert snap.alive == 1
    assert snap.bound == 1
    assert snap.scores["alpha"] == 10
    assert snap.score_limit == 20
    assert snap.zone_radius is None


# ---------------------------------------------------------------- headless duel


def test_headless_duel_is_deterministic() -> None:
    first = me.simulate_duel(seed=20261128, seconds=60)
    second = me.simulate_duel(seed=20261128, seconds=60)
    assert first.scores == second.scores
    assert first.phase == "ended"
    assert [p.binds for p in first.players.values()] == [p.binds for p in second.players.values()]


def test_headless_duel_produces_binds_and_a_winner() -> None:
    match = me.simulate_duel(seed=7, seconds=120, score_limit=10)
    assert match.phase == "ended"
    assert match.winner in ("alpha", "bravo")
    assert sum(p.binds or 0 for p in match.players.values()) > 0
    assert match.mvp in match.players


def test_headless_duel_different_seeds_differ() -> None:
    # A high score limit keeps the duel running long enough for the seeded
    # coin tosses to diverge; at the default 20 the match ends after ~3 binds.
    one = me.simulate_duel(seed=1, seconds=90, score_limit=500)
    two = me.simulate_duel(seed=2, seconds=90, score_limit=500)
    assert one.scores != two.scores or one.players["bot_alpha"].binds != two.players["bot_alpha"].binds
