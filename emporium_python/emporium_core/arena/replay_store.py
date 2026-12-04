"""Persistence for finished matches — port of
``src/shooter/replayStore.ts`` (TS).

Frames are stored downsampled and flattened (plain numbers instead of
three.js vectors) because the raw ``ReplayFrame`` holds dict-shaped data and a
full 30-minute recording at 10 Hz would not fit in the save anyway.

The browser ``localStorage`` layer is out of scope for the deterministic core:
the store functions work on an injected dict-like ``store`` (``get``/``set``/
``remove``) with the same keys and cap, so the campaign app can hook any
persistence (file, JSON column, localStorage bridge) without changing the logic.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable

from emporium_core.arena.match_scoreboard import (
    CommentatorLine,
    ScoreboardRow,
    TeamStanding,
    buildScoreboard,
    commentateEvents,
    pickMvp,
    summarizeTeams,
)
from emporium_core.arena.types import (
    MatchMode,
    MatchState,
    ReplayEvent,
    ReplayFrame,
    TeamId,
)

STORAGE_KEY = "emporium.arena.replays.v1"
MAX_SAVED_REPLAYS = 5
MAX_STORED_FRAMES = 120


@dataclass
class StoredFramePlayer:
    id: str
    x: float
    z: float
    animation: str


@dataclass
class StoredFrame:
    timestamp: float
    players: list[StoredFramePlayer]


@dataclass
class SavedReplay:
    id: str
    savedAt: float
    mode: MatchMode
    mapId: str
    durationSeconds: float
    winner: TeamId | None
    scores: dict[str, float]
    rows: list[ScoreboardRow]
    events: list[ReplayEvent]
    frames: list[StoredFrame]


def downsampleFrames(frames: list[ReplayFrame], maxFrames: int = MAX_STORED_FRAMES) -> list[StoredFrame]:
    """Keeps every ``stride``-th frame and always the last one."""
    if not frames:
        return []
    limit = max(1, math.floor(maxFrames))
    stride = max(1, math.ceil(len(frames) / limit))
    picked: list[ReplayFrame] = []
    for index in range(0, len(frames), stride):
        frame = frames[index]
        if frame is not None:
            picked.append(frame)
    last = frames[-1]
    if last is not None and (not picked or picked[-1] is not last):
        picked.append(last)
    return [
        StoredFrame(
            timestamp=frame.timestamp,
            players=[
                StoredFramePlayer(id=pid, x=data.position.x, z=data.position.z, animation=data.animation)
                for pid, data in frame.players.items()
            ],
        )
        for frame in picked
    ]


def buildSavedReplay(
    match: MatchState,
    frames: list[ReplayFrame],
    events: list[ReplayEvent],
    durationSeconds: float,
    savedAt: float | None = None,
) -> SavedReplay:
    """Turns a finished match into the shape the store keeps."""
    return SavedReplay(
        id=match.id,
        savedAt=savedAt if savedAt is not None else 0.0,
        mode=match.settings.mode,
        mapId=match.settings.mapId,
        durationSeconds=max(0, round(durationSeconds)),
        winner=match.winner,
        scores={
            "alpha": match.scores.get("alpha", 0),
            "bravo": match.scores.get("bravo", 0),
            "charlie": match.scores.get("charlie", 0),
            "delta": match.scores.get("delta", 0),
        },
        rows=buildScoreboard(match.players.values(), events),
        events=list(events),
        frames=downsampleFrames(frames),
    )


def replayStandings(replay: SavedReplay) -> list[TeamStanding]:
    return summarizeTeams(replay.rows, replay.scores)


def replayMvp(replay: SavedReplay) -> Any:
    return pickMvp(replay.rows, replay.mode)


def replayCommentary(replay: SavedReplay) -> list[CommentatorLine]:
    names = {row.id: row.name for row in replay.rows}

    def nameOf(id: str | None) -> str:
        if not id:
            return "Неизвестный"
        return names.get(id, id)

    return commentateEvents(replay.events, nameOf)


def replayHeadline(replay: SavedReplay, mapName: Callable[[str], str]) -> str:
    """Short line for the replay list: map, mode and score."""
    score = " : ".join(
        f"{team.team} {team.score:.0f}"
        for team in sorted(
            (t for t in replayStandings(replay) if t.players > 0),
            key=lambda t: -t.score,
        )[:2]
    )
    return f"{mapName(replay.mapId)} · {replay.mode}" + (f" · {score}" if score else "")


def isSavedReplay(value: Any) -> bool:
    """Structural check for payloads coming back from the store."""
    if not isinstance(value, dict):
        return False
    return (
        isinstance(value.get("id"), str)
        and isinstance(value.get("mode"), str)
        and isinstance(value.get("mapId"), str)
        and isinstance(value.get("rows"), list)
        and isinstance(value.get("events"), list)
        and isinstance(value.get("frames"), list)
    )


class ReplayStore:
    """Load/save/clear over an injected key-value ``store`` (any object with
    ``get(key)``, ``set(key, value)`` and ``remove(key)``; ``None`` disables
    persistence and the in-memory list is still returned)."""

    def __init__(self, store: Any = None) -> None:
        self._store = store

    def _raw(self) -> Any:
        if self._store is None:
            return None
        try:
            return self._store.get(STORAGE_KEY)
        except Exception:
            return None

    def loadSavedReplays(self) -> list[SavedReplay]:
        """Newest first; corrupt or foreign payloads are dropped rather than
        trusted."""
        raw = self._raw()
        if raw is None:
            return []
        try:
            import json

            parsed = json.loads(raw) if isinstance(raw, str) else raw
        except Exception:
            return []
        if not isinstance(parsed, list):
            return []
        valid = [p for p in parsed if isSavedReplay(p)]
        valid.sort(key=lambda p: -p["savedAt"])
        return valid[:MAX_SAVED_REPLAYS]

    def saveReplay(self, replay: SavedReplay) -> list[SavedReplay]:
        """Saves a replay, replacing an older recording of the same match."""
        if self._store is None:
            return [replay]
        existing = [
            entry
            for entry in self.loadSavedReplays()
            if not isinstance(entry, dict) or (entry.id if hasattr(entry, "id") else entry.get("id")) != replay.id
        ]
        # loadSavedReplays already returns dicts when read from raw storage.
        existing = [
            entry for entry in existing
            if (entry["id"] if isinstance(entry, dict) else entry.id) != replay.id
        ]
        import json

        def encode(obj: Any) -> Any:
            if hasattr(obj, "__dataclass_fields__"):
                return {k: encode(v) for k, v in obj.__dict__.items()}
            if isinstance(obj, list):
                return [encode(v) for v in obj]
            return obj

        payload = [encode(replay)] + [encode(e) for e in existing]
        try:
            self._store.set(STORAGE_KEY, json.dumps(payload, ensure_ascii=False))
        except Exception:
            # A full or blocked storage must not break the result screen; the
            # in-memory list is still returned so the UI can show the match.
            pass
        return [replay, *existing][:MAX_SAVED_REPLAYS]

    def deleteReplay(self, id: str) -> list[SavedReplay]:
        if self._store is not None:
            try:
                import json

                existing = self.loadSavedReplays()
                kept = [
                    e for e in existing
                    if (e["id"] if isinstance(e, dict) else e.id) != id
                ]

                def encode(obj: Any) -> Any:
                    if hasattr(obj, "__dataclass_fields__"):
                        return {k: encode(v) for k, v in obj.__dict__.items()}
                    if isinstance(obj, list):
                        return [encode(v) for v in obj]
                    return obj

                self._store.set(STORAGE_KEY, json.dumps([encode(e) for e in kept], ensure_ascii=False))
            except Exception:
                pass
        return [
            e for e in self.loadSavedReplays()
            if (e["id"] if isinstance(e, dict) else e.id) != id
        ]

    def clearSavedReplays(self) -> list[SavedReplay]:
        if self._store is not None:
            try:
                self._store.remove(STORAGE_KEY)
            except Exception:
                pass
        return []
