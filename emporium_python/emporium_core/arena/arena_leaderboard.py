"""Arena leaderboard — port of ``src/shooter/arenaLeaderboard.ts`` (TS).

The career only records the player's own matches, so rivals are a fixed cast
moved by the player's progress: each rival is anchored at a rank-band and
drifts up as the player climbs, which keeps the table believable without
simulating other people's matches. Everything here is pure and deterministic.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from emporium_core.arena.career import XP_PER_RANK, calculateRank

# Points a match is worth before the XP bonus.
POINTS_PER_MATCH = 3
# Season XP that adds one extra point.
XP_PER_POINT = 8


@dataclass
class LeaderboardEntry:
    id: str
    name: str
    # Season points: 3 per match, 1 bonus per 8 season XP.
    points: float
    seasonXp: float
    seasonRank: int
    wins: int
    matches: int
    # 1-based placement, 1 is the top of the table.
    position: int
    isPlayer: bool


@dataclass(frozen=True)
class _Rival:
    id: str
    name: str
    band: int


# Fixed rival roster: name and the rank band they hover around.
RIVALS: list[_Rival] = [
    _Rival("rival_obsidian", "Obsidian Kestrel", 14),
    _Rival("rival_vee", "V. Marrow", 11),
    _Rival("rival_sable", "Sable Nocturne", 8),
    _Rival("rival_harrow", "Harrow Six", 6),
    _Rival("rival_lumen", "Lumen Ash", 4),
    _Rival("rival_tally", "Tally Grayn", 2),
    _Rival("rival_chalk", "Chalk Nine", 1),
]


def seasonPoints(matches: int, seasonXp: float) -> int:
    """Season points for a set of results."""
    return matches * POINTS_PER_MATCH + math.floor(max(0, seasonXp) / XP_PER_POINT)


def buildLeaderboard(
    playerName: str,
    matches: int,
    wins: int,
    seasonXp: float,
    referenceRank: int,
) -> list[LeaderboardEntry]:
    """Builds the table: the player plus every rival. ``referenceRank`` is the
    player's season rank and is what moves the rivals, so the table stays
    relative and a strong season never leaves the player alone at the top of an
    empty board."""
    rank = max(0, math.floor(referenceRank))
    entries: list[LeaderboardEntry] = [
        LeaderboardEntry(
            id="player",
            name=playerName,
            points=seasonPoints(matches, seasonXp),
            seasonXp=max(0, math.floor(seasonXp)),
            seasonRank=rank,
            wins=wins,
            matches=matches,
            position=0,
            isPlayer=True,
        )
    ]
    for rival in RIVALS:
        # Rivals in a higher band are ahead of the player and keep a lead that
        # shrinks as the player catches up; lower bands trail by the same logic.
        lead = rival.band - rank
        rivalXp = max(0, round(XP_PER_RANK[min(rival.band, len(XP_PER_RANK) - 1)] * 0.6 + lead * 120))
        rivalMatches = max(0, 4 + rival.band)
        rivalWins = round(rivalMatches * min(0.95, 0.45 + rival.band * 0.02))
        entries.append(
            LeaderboardEntry(
                id=rival.id,
                name=rival.name,
                points=seasonPoints(rivalMatches, rivalXp),
                seasonXp=rivalXp,
                seasonRank=calculateRank(rivalXp),
                wins=rivalWins,
                matches=rivalMatches,
                position=0,
                isPlayer=False,
            )
        )
    entries.sort(key=lambda e: (-e.points, e.name))
    for index, entry in enumerate(entries):
        entry.position = index + 1
    return entries


def playerPosition(entries: list[LeaderboardEntry]) -> int:
    """The player's placement in the table, 1-based."""
    for entry in entries:
        if entry.isPlayer:
            return entry.position
    return len(entries)


def seasonTallies(
    history: list[dict[str, Any]],
    seasonStartTimestamp: float,
) -> dict[str, float]:
    """Season tallies from the match history (0.9.5). Match history is capped
    at 100 entries, so very long seasons can under-report; the season state
    keeps its own counters and this stays as a fallback for saves that predate
    them."""
    start = seasonStartTimestamp if isinstance(seasonStartTimestamp, (int, float)) and math.isfinite(seasonStartTimestamp) and seasonStartTimestamp > 0 else 0
    recent = [e for e in history if e["timestamp"] >= start]
    return {
        "matches": len(recent),
        "wins": sum(1 for e in recent if e["result"] == "win"),
        "xp": sum(e.get("xpEarned") or 0 for e in recent),
    }
