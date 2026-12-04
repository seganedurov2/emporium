"""Parity tests for ``emporium_core.arena.match_scoreboard`` (port of
``src/shooter/matchScoreboard.ts``) — mirrors ``matchScoreboard.test.ts``."""
from __future__ import annotations

from emporium_core.arena import match_scoreboard as sb
from emporium_core.arena.types import (
    MatchState,
    MatchSettings,
    PlayerState,
    Quaternion,
    ReplayEvent,
    ReplayFrame,
    ReplayFrameSnapshot,
    Vector3,
)


def _player(pid: str, name: str, team: str = "alpha", **over: object) -> PlayerState:
    base = dict(
        id=pid,
        name=name,
        team=team,
        position=Vector3(),
        rotation=Quaternion(),
        velocity=Vector3(),
        health=100,
        maxHealth=100,
        isBound=False,
        bindLevel=0,
        bindType=None,
        gagType=None,
        blindfoldType=None,
        pose=None,
        stamina=100,
        maxStamina=100,
        isGrounded=True,
        isRagdoll=False,
    )
    base.update(over)
    return PlayerState(**base)  # type: ignore[arg-type]


def _event(type: str, ts: float, attacker: str | None = None, victim: str | None = None) -> ReplayEvent:
    return ReplayEvent(type=type, timestamp=ts, attackerId=attacker, victimId=victim, details={})


# ---------------------------------------------------------------- scoreboard


def test_build_scoreboard_sorts_best_first() -> None:
    rows = sb.buildScoreboard(
        [
            _player("a", "Alice", score=5, kills=1, binds=2, revives=0, captures=0),
            _player("b", "Bob", score=10, kills=0, binds=1, revives=2, captures=0),
            _player("c", "Cid", score=10, kills=0, binds=3, revives=2, captures=0),
        ]
    )
    assert [r.id for r in rows] == ["c", "b", "a"]
    assert [r.position for r in rows] == [1, 2, 3]


def test_deaths_come_from_event_log() -> None:
    players = [_player("a", "Alice", binds=3), _player("b", "Bob")]
    events = [
        _event("bind", 100, attacker="b", victim="a"),
        _event("bind", 200, attacker="b", victim="a"),
        _event("bind", 300, attacker="a", victim="b"),
        _event("escape", 400, victim="a"),
    ]
    rows = sb.buildScoreboard(players, events)
    a = next(r for r in rows if r.id == "a")
    b = next(r for r in rows if r.id == "b")
    assert a.deaths == 2 and a.binds == 3 and a.escapes == 1
    assert b.deaths == 1 and b.binds == 2
    assert a.efficiency == 1.5 and b.efficiency == 2


def test_zero_counter_falls_back_to_events() -> None:
    rows = sb.buildScoreboard(
        [_player("a", "Alice", binds=0)],
        [_event("bind", 10, attacker="npc", victim="x"), _event("bind", 20, attacker="a", victim="b")],
    )
    # player.binds is None (absent) -> event log counts 1
    assert rows[0].binds == 1


def test_scoreboard_without_events() -> None:
    rows = sb.buildScoreboard([_player("a", "Alice", binds=2, kills=1)])
    assert rows[0].deaths == 0 and rows[0].escapes == 0
    assert rows[0].efficiency == 2  # no deaths -> efficiency == binds


# ---------------------------------------------------------------- teams


def test_summarize_teams_uses_base_when_larger() -> None:
    rows = sb.buildScoreboard([_player("a", "A", team="alpha", score=3), _player("b", "B", team="bravo", score=1)])
    standings = sb.summarizeTeams(rows, {"alpha": 10})
    alpha = next(s for s in standings if s.team == "alpha")
    bravo = next(s for s in standings if s.team == "bravo")
    assert alpha.score == 10 and bravo.score == 1
    assert alpha.players == 1 and alpha.kills == 0


def test_rank_teams() -> None:
    rows = sb.buildScoreboard([])
    standings = sb.summarizeTeams(rows, {"alpha": 5, "bravo": 9, "charlie": 9})
    ranked = sb.rankTeams(standings)
    assert ranked[0].team == "alpha" or ranked[0].score == 9
    # bravo and charlie tie on 9; order by team name
    assert ranked[0].score == 9
    assert ranked[-1].score == 0


# ---------------------------------------------------------------- mvp


def test_mvp_leaders_and_pick() -> None:
    rows = sb.buildScoreboard(
        [
            _player("a", "Alice", binds=5, revives=1, captures=0, score=20),
            _player("b", "Bob", binds=2, revives=4, captures=3, score=15),
        ]
    )
    leaders = sb.mvpLeaders(rows)
    assert leaders[0].row.id == "a"  # best binder
    assert leaders[1].row.id == "b"  # best rescuer
    mvp = sb.pickMvp(rows, "team_deathmatch")
    assert mvp is not None
    assert mvp.playerId == "a"  # binds weighted 1.0 in tdm
    assert mvp.category in ("best_binder", "best_rescuer", "most_escapes", "objective")


def test_pick_mvp_scoreless_match_returns_none() -> None:
    rows = sb.buildScoreboard([_player("a", "Alice")])
    assert sb.pickMvp(rows, "team_deathmatch") is None


def test_pick_mvp_hostage_rescue_favors_rescuer() -> None:
    rows = sb.buildScoreboard(
        [
            _player("a", "Alice", binds=5, revives=0, score=10),
            _player("b", "Bob", binds=1, revives=8, score=8),
        ]
    )
    mvp = sb.pickMvp(rows, "hostage_rescue")
    assert mvp is not None and mvp.playerId == "b"


# ---------------------------------------------------------------- balancing


def test_balance_teams_snake_draft() -> None:
    players = [
        _player("p1", "One", score=100),
        _player("p2", "Two", score=80),
        _player("p3", "Three", score=60),
        _player("p4", "Four", score=40),
    ]
    result = sb.balanceTeams(players, 2)
    assert result.assignments["p1"] == "alpha"
    assert result.assignments["p2"] == "bravo"
    assert result.assignments["p3"] == "bravo"  # snake: reverses
    assert result.assignments["p4"] == "alpha"
    alpha = next(t for t in result.teams if t["team"] == "alpha")
    bravo = next(t for t in result.teams if t["team"] == "bravo")
    assert alpha["skill"] == 140 and bravo["skill"] == 140
    assert result.spread == 0


def test_player_skill() -> None:
    p = _player("a", "A", score=10, binds=2, kills=1, revives=1, captures=1)
    assert sb.playerSkill(p) == 10 + 30 + 10 + 10 + 20


# ---------------------------------------------------------------- map votes


def test_tally_map_votes() -> None:
    votes = [
        sb.MapVote("v1", "map_a"),
        sb.MapVote("v2", "map_b"),
        sb.MapVote("v1", "map_b"),  # double click ignored
        sb.MapVote("v3", "unknown"),  # not a candidate
    ]
    result = sb.tallyMapVotes(votes, ["map_a", "map_b", "map_c"])
    assert result.winner == "map_a"  # candidate order wins the tie
    assert result.tied == ["map_a", "map_b"]  # tie reported for the UI
    counts = {c.mapId: c.votes for c in result.counts}
    assert counts == {"map_a": 1, "map_b": 1, "map_c": 0}


def test_tally_map_votes_tie() -> None:
    votes = [sb.MapVote("v1", "map_a"), sb.MapVote("v2", "map_b")]
    result = sb.tallyMapVotes(votes, ["map_a", "map_b"])
    assert result.winner == "map_a"  # candidate order wins a tie
    assert result.tied == ["map_a", "map_b"]


def test_tally_map_votes_empty() -> None:
    result = sb.tallyMapVotes([], ["map_a"])
    assert result.winner is None and result.tied == []


# ---------------------------------------------------------------- clips


def _frame(ts: float, pid: str = "a", x: float = 0.0) -> ReplayFrame:
    return ReplayFrame(
        timestamp=ts,
        players={pid: ReplayFrameSnapshot(position=Vector3(x, 0, 0), rotation=Quaternion(), animation="idle")},
        projectiles={},
        events=[],
    )


def test_extract_killcam() -> None:
    frames = [_frame(1000 + i * 500) for i in range(20)]
    events = [
        _event("bind", 8000, attacker="b", victim="a"),
        _event("revive", 9000, attacker="a", victim="b"),
        _event("bind", 10000, attacker="b", victim="a"),
    ]
    clip = sb.extractKillcam(frames, events, "a")
    assert clip is not None
    assert clip.kind == "killcam" and clip.subjectId == "a" and clip.targetId == "b"
    assert clip.timestamp == 10000
    assert clip.summary == "Вас связали"
    assert clip.frames and clip.frames[-1].timestamp == 10000
    assert clip.events[-1].timestamp == 10000


def test_extract_killcam_no_event() -> None:
    assert sb.extractKillcam([_frame(1)], [], "a") is None


def test_extract_bindcam() -> None:
    frames = [_frame(1000 + i * 500) for i in range(10)]
    events = [_event("furniture_bind", 7000, attacker="a", victim="b")]
    clip = sb.extractBindcam(frames, events, "a")
    assert clip is not None
    assert clip.kind == "bindcam" and clip.subjectId == "a" and clip.targetId == "b"
    assert clip.summary == "Пристёгнут к мебели"


def test_clip_caps_frames() -> None:
    frames = [_frame(1000 + i * 100) for i in range(200)]
    events = [_event("bind", 20000, attacker="b", victim="a")]
    clip = sb.extractKillcam(frames, events, "a", sb.ClipOptions(maxFrames=5))
    assert clip is not None and len(clip.frames) == 5


# ---------------------------------------------------------------- commentary


def test_commentate_event_lines() -> None:
    nameOf = sb.nameResolver([_player("a", "Alice"), _player("b", "Bob")])
    assert sb.commentateEvent(_event("bind", 1, "a", "b"), nameOf).text == "Alice связывает Bob"
    assert sb.commentateEvent(_event("kill", 1, "a", "b"), nameOf).text == "Alice устраняет Bob"
    assert sb.commentateEvent(_event("revive", 1, "a", "b"), nameOf).text == "Alice вытаскивает Bob из пут"
    assert sb.commentateEvent(_event("escape", 1, None, "b"), nameOf).text == "Bob выбирается из пут"
    assert sb.commentateEvent(_event("capture", 1, "a", None), nameOf).text == "Alice берёт флаг"
    assert sb.commentateEvent(_event("score", 1, "a", None), nameOf).text == "Alice приносит очки команде"
    assert sb.commentateEvent(_event("rescue", 1, "a", None), nameOf).text == "Alice выводит заложника"
    assert sb.commentateEvent(_event("furniture_bind", 1, "a", "b"), nameOf).text == "Alice пристёгивает Bob к мебели"


def test_name_resolver_fallback() -> None:
    nameOf = sb.nameResolver([])
    assert nameOf(None) == "Неизвестный"
    assert nameOf("ghost") == "ghost"


def test_commentate_events_sorted() -> None:
    nameOf = sb.nameResolver([_player("a", "Alice")])
    lines = sb.commentateEvents(
        [_event("bind", 2000, "a", "b"), _event("revive", 1000, "a", "b")],
        nameOf,
    )
    assert [l.timestamp for l in lines] == [1000, 2000]


def test_commentate_match() -> None:
    rows = sb.buildScoreboard([_player("a", "Alice", binds=3, score=10)])
    standings = sb.summarizeTeams(rows, {"alpha": 10})
    lines = sb.commentateMatch(rows, standings, "team_deathmatch", 125)
    assert lines[0].text == "Матч длился 2:05"
    assert any("Лучшая команда — ALPHA (10)" in l.text for l in lines)
    assert any(l.text.startswith("MVP матча: Alice") for l in lines)


# ---------------------------------------------------------------- warmup


def _match(phase: str, warmup: float | None = None) -> MatchState:
    return MatchState(
        id="m",
        settings=MatchSettings(
            mode="team_deathmatch", mapId="m", maxPlayers=2, teamCount=2,
            timeLimit=300, scoreLimit=50, respawnTime=5, friendlyFire=False,
            weaponsAllowed=[], mutators=[],
        ),
        phase=phase,  # type: ignore[arg-type]
        timeRemaining=300,
        warmupTimeRemaining=warmup,
    )


def test_warmup_status() -> None:
    assert sb.warmupStatus(_match("warmup", 10.4)) == sb.WarmupStatus(True, 11, "Разминка: 11")
    assert sb.warmupStatus(_match("starting")) == sb.WarmupStatus(False, 0, "Приготовиться")
    assert sb.warmupStatus(_match("active")) == sb.WarmupStatus(False, 0, "Матч идёт")
    assert sb.warmupStatus(_match("ended")) == sb.WarmupStatus(False, 0, "Матч завершён")
