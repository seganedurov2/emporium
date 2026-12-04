"""Parity tests for ``emporium_core.arena.replay_store`` (port of
``src/shooter/replayStore.ts``) — mirrors ``replayStore.test.ts`` with a fake
key-value store instead of ``localStorage``."""
from __future__ import annotations

from emporium_core.arena import replay_store as rs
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


class _FakeStore:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self.data.get(key)

    def set(self, key: str, value: str) -> None:
        self.data[key] = value

    def remove(self, key: str) -> None:
        self.data.pop(key, None)


def _player(pid: str, name: str, **over: object) -> PlayerState:
    base = dict(
        id=pid, name=name, team="alpha",
        position=Vector3(), rotation=Quaternion(), velocity=Vector3(),
        health=100, maxHealth=100, isBound=False, bindLevel=0,
        bindType=None, gagType=None, blindfoldType=None, pose=None,
        stamina=100, maxStamina=100, isGrounded=True, isRagdoll=False,
    )
    base.update(over)
    return PlayerState(**base)  # type: ignore[arg-type]


def _match() -> MatchState:
    return MatchState(
        id="m1",
        settings=MatchSettings(
            mode="team_deathmatch", mapId="arena_classic", maxPlayers=4,
            teamCount=2, timeLimit=300, scoreLimit=50, respawnTime=5,
            friendlyFire=False, weaponsAllowed=[], mutators=[],
        ),
        phase="ended",
        timeRemaining=0,
        scores={"alpha": 10, "bravo": 5},
        players={"a": _player("a", "Alice", binds=2, score=10)},
        winner="alpha",
    )


def _frames(count: int = 10) -> list[ReplayFrame]:
    return [
        ReplayFrame(
            timestamp=i * 1000,
            players={"a": ReplayFrameSnapshot(position=Vector3(i, 0, i), rotation=Quaternion(), animation="run")},
            projectiles={},
            events=[],
        )
        for i in range(count)
    ]


def _events() -> list[ReplayEvent]:
    return [ReplayEvent(type="bind", timestamp=5000, attackerId="a", victimId="b", details={})]


def test_downsample_frames_keeps_stride_and_last() -> None:
    stored = rs.downsampleFrames(_frames(10), 4)
    # stride = ceil(10/4) = 3 -> frames 0,3,6,9 plus last (already 9)
    assert [f.timestamp for f in stored] == [0, 3000, 6000, 9000]
    assert stored[0].players[0].x == 0 and stored[-1].players[0].x == 9


def test_downsample_empty() -> None:
    assert rs.downsampleFrames([]) == []


def test_build_saved_replay() -> None:
    replay = rs.buildSavedReplay(_match(), _frames(), _events(), 320, savedAt=99)
    assert replay.id == "m1"
    assert replay.mode == "team_deathmatch" and replay.mapId == "arena_classic"
    assert replay.durationSeconds == 320
    assert replay.winner == "alpha"
    assert replay.scores == {"alpha": 10, "bravo": 5, "charlie": 0, "delta": 0}
    assert len(replay.rows) == 1 and replay.rows[0].binds == 2
    assert len(replay.frames) == rs.MAX_STORED_FRAMES or len(replay.frames) <= rs.MAX_STORED_FRAMES
    assert replay.events[0].type == "bind"


def test_replay_derived_views() -> None:
    replay = rs.buildSavedReplay(_match(), _frames(), _events(), 300, savedAt=1)
    standings = rs.replayStandings(replay)
    alpha = next(s for s in standings if s.team == "alpha")
    assert alpha.score == 10
    mvp = rs.replayMvp(replay)
    assert mvp is not None and mvp.playerId == "a"
    commentary = rs.replayCommentary(replay)
    assert len(commentary) == 1
    assert commentary[0].text == "Alice связывает b"
    headline = rs.replayHeadline(replay, lambda mapId: f"Map {mapId}")
    assert "Map arena_classic" in headline and "team_deathmatch" in headline
    # only teams that actually have players appear in the score
    assert "alpha 10" in headline


def test_is_saved_replay_structure_check() -> None:
    assert rs.isSavedReplay({"id": "x", "mode": "m", "mapId": "y", "rows": [], "events": [], "frames": []})
    assert not rs.isSavedReplay({"id": "x"})
    assert not rs.isSavedReplay("nope")
    assert not rs.isSavedReplay(None)


def test_store_roundtrip_and_replacement() -> None:
    store = _FakeStore()
    rs_store = rs.ReplayStore(store)
    r1 = rs.buildSavedReplay(_match(), _frames(), _events(), 300, savedAt=10)
    saved = rs_store.saveReplay(r1)
    assert len(saved) == 1 and saved[0].id == "m1"
    loaded = rs_store.loadSavedReplays()
    assert isinstance(loaded, list) and loaded  # raw dicts from storage

    # saving the same match replaces the old recording
    r1b = rs.buildSavedReplay(_match(), _frames(), _events(), 310, savedAt=20)
    saved2 = rs_store.saveReplay(r1b)
    assert len(saved2) == 1
    assert saved2[0].durationSeconds == 310

    # delete
    after = rs_store.deleteReplay("m1")
    assert after == []

    # clear
    rs_store.saveReplay(r1)
    assert rs_store.clearSavedReplays() == []
    assert store.data.get(rs.STORAGE_KEY) in (None, "[]", "null")


def test_store_disabled() -> None:
    rs_store = rs.ReplayStore(None)
    assert rs_store.loadSavedReplays() == []
    r1 = rs.buildSavedReplay(_match(), _frames(), _events(), 300, savedAt=1)
    assert rs_store.saveReplay(r1) == [r1]
    assert rs_store.clearSavedReplays() == []


def test_store_corrupt_payload_dropped() -> None:
    store = _FakeStore()
    store.set(rs.STORAGE_KEY, "not json at all")
    assert rs.ReplayStore(store).loadSavedReplays() == []
    store.set(rs.STORAGE_KEY, '{"a": 1}')
    assert rs.ReplayStore(store).loadSavedReplays() == []


def test_max_saved_replays_cap() -> None:
    store = _FakeStore()
    rs_store = rs.ReplayStore(store)
    for i in range(7):
        m = _match()
        m.id = f"m{i}"
        rs_store.saveReplay(rs.buildSavedReplay(m, _frames(), _events(), 60, savedAt=i))
    loaded = rs_store.loadSavedReplays()
    assert len(loaded) <= rs.MAX_SAVED_REPLAYS
