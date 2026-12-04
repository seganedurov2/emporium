"""Match flow helpers for Bondage Arena — port of
``src/shooter/matchScoreboard.ts`` (TS, phase 2).

Everything here is pure and deterministic: the scoreboard, the post-match MVP
vote, team balancing, map voting, replay clips and the commentator feed are all
derived from the match state the engine already records, so they can be
unit-tested without React or WebGL.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Literal

from emporium_core.arena.types import (
    MatchMode,
    MatchState,
    PlayerState,
    ReplayEvent,
    ReplayFrame,
    TeamId,
)

# Team order used whenever a stable ordering is needed.
TEAM_ORDER: list[TeamId] = ["alpha", "bravo", "charlie", "delta"]

# In this ruleset a bind is the "death": the victim is out of the fight.
NEUTRALISING_EVENTS = {"bind", "kill"}


@dataclass
class ScoreboardRow:
    id: str
    name: str
    team: TeamId
    isBot: bool
    kills: float
    # Times this player was bound (or killed) — the death column.
    deaths: int
    assists: float
    binds: float
    revives: float
    captures: float
    escapes: int
    score: float
    # Binds per death, 0 when the player was never bound.
    efficiency: float
    # 1-based placement, 1 is the top of the board.
    position: int


@dataclass
class TeamStanding:
    team: TeamId
    # Team score, including objective points the engine does not attribute.
    score: float
    players: int
    kills: float
    binds: float
    revives: float
    captures: float
    escapes: int


def _bump(mapping: dict[str, int], id: str | None) -> None:
    if not id:
        return
    mapping[id] = mapping.get(id, 0) + 1


def _tally_events(events: list[ReplayEvent]) -> dict[str, dict[str, int]]:
    tally: dict[str, dict[str, int]] = {
        "bound": {},
        "bindsBy": {},
        "revivesBy": {},
        "capturesBy": {},
        "escapes": {},
    }
    for event in events:
        if event.type in NEUTRALISING_EVENTS:
            _bump(tally["bound"], event.victimId)
            _bump(tally["bindsBy"], event.attackerId)
            continue
        if event.type == "revive":
            _bump(tally["revivesBy"], event.attackerId)
            continue
        if event.type == "score":
            _bump(tally["capturesBy"], event.attackerId)
            continue
        if event.type == "escape":
            _bump(tally["escapes"], event.victimId)
    return tally


def _pick(counter: Any, fallback: float) -> float:
    """Player counters are the primary source; a zero counter falls back to the
    event log (see TS docstring)."""
    return counter if isinstance(counter, (int, float)) and isinstance(counter, (int, float)) and math.isfinite(counter) and counter > 0 else fallback


def buildScoreboard(
    players: Iterable[PlayerState],
    events: list[ReplayEvent] | None = None,
) -> list[ScoreboardRow]:
    """Rows for the scoreboard, sorted best first: score, then binds, revives,
    kills, then name so the order never depends on Map iteration order."""
    events = events or []
    tally = _tally_events(events)
    rows: list[ScoreboardRow] = []
    for player in players:
        binds = _pick(player.binds, tally["bindsBy"].get(player.id, 0))
        deaths = tally["bound"].get(player.id, 0)
        rows.append(
            ScoreboardRow(
                id=player.id,
                name=player.name,
                team=player.team,
                isBot=bool(player.isBot),
                kills=_pick(player.kills, 0),
                deaths=deaths,
                assists=_pick(player.assists, 0),
                binds=binds,
                revives=_pick(player.revives, tally["revivesBy"].get(player.id, 0)),
                captures=_pick(player.captures, tally["capturesBy"].get(player.id, 0)),
                escapes=tally["escapes"].get(player.id, 0),
                score=_pick(player.score, 0),
                efficiency=round((binds / deaths) * 10) / 10 if deaths > 0 else binds,
                position=0,
            )
        )
    rows.sort(key=lambda r: (-r.score, -r.binds, -r.revives, -r.kills, r.name))
    for index, row in enumerate(rows):
        row.position = index + 1
    return rows


def summarizeTeams(
    rows: list[ScoreboardRow],
    base: dict[str, float] | None = None,
) -> list[TeamStanding]:
    """Team totals for the half-time and post-match tables. ``base`` is the
    authoritative total when given (see TS docstring)."""
    base = base or {}
    baseScore = {team: max(0, math.floor(base.get(team, 0))) for team in TEAM_ORDER}
    playerScore = {team: 0.0 for team in TEAM_ORDER}
    tally = {
        team: {"players": 0, "kills": 0.0, "binds": 0.0, "revives": 0.0, "captures": 0.0, "escapes": 0}
        for team in TEAM_ORDER
    }
    for row in rows:
        entry = tally.get(row.team)
        if entry is None:
            continue
        entry["players"] += 1
        entry["kills"] += row.kills
        entry["binds"] += row.binds
        entry["revives"] += row.revives
        entry["captures"] += row.captures
        entry["escapes"] += row.escapes
        playerScore[row.team] = playerScore.get(row.team, 0) + row.score
    return [
        TeamStanding(
            team=team,
            score=max(baseScore.get(team, 0), playerScore.get(team, 0)),
            **tally[team],  # type: ignore[arg-type]
        )
        for team in TEAM_ORDER
    ]


def rankTeams(standings: list[TeamStanding]) -> list[TeamStanding]:
    """Sort teams by score, then by objective play; the top team is first."""
    return sorted(
        standings,
        key=lambda s: (-s.score, -s.captures, -s.binds, s.team),
    )


MvpCategoryId = Literal["best_binder", "best_rescuer", "most_escapes", "objective"]


@dataclass(frozen=True)
class MvpCategory:
    id: MvpCategoryId
    label: str
    short: str
    stat: Literal["binds", "revives", "escapes", "captures"]


MVP_CATEGORIES: list[MvpCategory] = [
    MvpCategory("best_binder", "Лучший по связыванию", "Связывание", "binds"),
    MvpCategory("best_rescuer", "Лучший спасатель", "Спасения", "revives"),
    MvpCategory("most_escapes", "Лучший по побегам", "Побеги", "escapes"),
    MvpCategory("objective", "Лучший по задачам", "Задачи", "captures"),
]

# How much each category is worth per mode (see TS docstring).
MVP_WEIGHTS: dict[MatchMode, dict[str, float]] = {
    "team_deathmatch": {"best_binder": 1, "best_rescuer": 0.5, "most_escapes": 0.4, "objective": 0.3},
    "battle_royale": {"best_binder": 1, "best_rescuer": 0.4, "most_escapes": 1, "objective": 0.2},
    "capture_flag": {"best_binder": 0.6, "best_rescuer": 0.5, "most_escapes": 0.4, "objective": 1},
    "control_points": {"best_binder": 0.7, "best_rescuer": 0.5, "most_escapes": 0.3, "objective": 1},
    "hostage_rescue": {"best_binder": 0.5, "best_rescuer": 1, "most_escapes": 0.4, "objective": 0.9},
    "one_vs_all": {"best_binder": 1, "best_rescuer": 0.2, "most_escapes": 0.8, "objective": 0.2},
    "custom": {"best_binder": 1, "best_rescuer": 0.7, "most_escapes": 0.7, "objective": 0.7},
}


@dataclass
class CategoryLeader:
    category: MvpCategory
    row: ScoreboardRow | None


@dataclass
class MvpResult:
    playerId: str
    category: MvpCategoryId
    label: str
    # Weighted score across every category.
    score: float
    leaders: list[CategoryLeader]


def mvpLeaders(rows: list[ScoreboardRow]) -> list[CategoryLeader]:
    """The best row per category; ``None`` when nobody scored in that category."""
    leaders: list[CategoryLeader] = []
    for category in MVP_CATEGORIES:
        best: ScoreboardRow | None = None
        for row in rows:
            if getattr(row, category.stat) <= 0:
                continue
            if best is None or getattr(row, category.stat) > getattr(best, category.stat):
                best = row
        leaders.append(CategoryLeader(category=category, row=best))
    return leaders


def _weighted_mvp_score(row: ScoreboardRow, mode: MatchMode) -> float:
    weights = MVP_WEIGHTS[mode]
    score = (
        row.binds * weights["best_binder"]
        + row.revives * weights["best_rescuer"]
        + row.escapes * weights["most_escapes"]
        + row.captures * weights["objective"]
    )
    return round(score * 10) / 10


def pickMvp(rows: list[ScoreboardRow], mode: MatchMode) -> MvpResult | None:
    """Picks the match MVP: the weighted leader, with the category they won as
    the headline. Returns ``None`` for a scoreless match."""
    leaders = mvpLeaders(rows)
    candidates = [
        row
        for row in rows
        if row.score > 0 or row.binds > 0 or row.revives > 0 or row.captures > 0
    ]
    if not candidates:
        return None
    ranked = sorted(
        candidates,
        key=lambda row: (
            -_weighted_mvp_score(row, mode),
            -row.score,
            row.name,
        ),
    )
    winner = ranked[0]
    if winner is None:
        return None
    owned = next((l for l in leaders if l.row is not None and l.row.id == winner.id), None)
    category = owned.category if owned is not None else MVP_CATEGORIES[0]
    return MvpResult(
        playerId=winner.id,
        category=category.id,
        label=category.label,
        score=_weighted_mvp_score(winner, mode),
        leaders=leaders,
    )


def playerSkill(player: PlayerState) -> float:
    """Rough skill estimate used by the team balancer: objective play first."""

    def value(input: Any) -> float:
        return input if isinstance(input, (int, float)) and not isinstance(input, bool) and math.isfinite(input) and input > 0 else 0

    return (
        value(player.score)
        + value(player.binds) * 15
        + value(player.kills) * 10
        + value(player.revives) * 10
        + value(player.captures) * 20
    )


@dataclass
class TeamBalanceResult:
    assignments: dict[str, TeamId]
    teams: list[dict[str, Any]]
    # Skill gap between the strongest and the weakest team.
    spread: float


def balanceTeams(players: list[PlayerState], teamCount: int = 2) -> TeamBalanceResult:
    """Snake-drafts players into teams: the strongest goes to the first team,
    the next to the second, then the order reverses."""
    size = max(1, min(len(TEAM_ORDER), math.floor(teamCount) or 1))
    teams = TEAM_ORDER[:size]
    assignments: dict[str, TeamId] = {}
    sorted_players = sorted(
        players,
        key=lambda p: (-playerSkill(p), p.name, p.id),
    )
    skillByTeam: dict[TeamId, float] = {team: 0.0 for team in teams}
    idsByTeam: dict[TeamId, list[str]] = {team: [] for team in teams}
    for index, player in enumerate(sorted_players):
        round_ = index // size
        position_in_round = index % size
        offset = position_in_round if round_ % 2 == 0 else size - 1 - position_in_round
        team = teams[offset]
        assignments[player.id] = team
        idsByTeam[team].append(player.id)
        skillByTeam[team] = skillByTeam.get(team, 0) + playerSkill(player)
    result = [
        {"team": team, "playerIds": idsByTeam[team], "skill": skillByTeam[team]}
        for team in teams
    ]
    skills: list[float] = [entry["skill"] for entry in result]  # type: ignore[misc]
    return TeamBalanceResult(
        assignments=assignments,
        teams=result,
        spread=(max(skills) - min(skills)) if skills else 0,
    )


@dataclass
class MapVote:
    voterId: str
    mapId: str


@dataclass
class MapVoteCount:
    mapId: str
    votes: int
    voters: list[str]


@dataclass
class MapVoteResult:
    counts: list[MapVoteCount]
    # Map with the most votes, or ``None`` when there are no valid votes.
    winner: str | None
    # Maps tied on the winning count, in candidate order.
    tied: list[str]


def tallyMapVotes(votes: list[MapVote], candidates: list[str]) -> MapVoteResult:
    """Counts map votes. A voter only ever counts once (their first vote wins),
    and votes for maps outside the candidate list are ignored."""
    allowed = set(candidates)
    counted: dict[str, str] = {}
    for vote in votes:
        if vote.mapId not in allowed:
            continue
        if vote.voterId in counted:
            continue
        counted[vote.voterId] = vote.mapId
    byMap: dict[str, list[str]] = {mapId: [] for mapId in candidates}
    for voterId, mapId in counted.items():
        byMap[mapId].append(voterId)
    counts = [MapVoteCount(mapId, len(sorted(byMap[mapId])), sorted(byMap[mapId])) for mapId in candidates]
    best = max((entry.votes for entry in counts), default=0)
    leaders = [entry for entry in counts if entry.votes == best] if best > 0 else []
    tied = [entry.mapId for entry in leaders]
    return MapVoteResult(
        counts=counts,
        winner=tied[0] if tied else None,
        tied=tied if len(tied) > 1 else [],
    )


ClipKind = Literal["killcam", "bindcam"]


@dataclass
class ReplayClip:
    kind: ClipKind
    # The player the camera follows.
    subjectId: str
    # The other side of the fight, when the clip has one.
    targetId: str | None
    # Epoch ms of the final event in the clip.
    timestamp: float
    frames: list[ReplayFrame]
    events: list[ReplayEvent]
    summary: str


@dataclass
class ClipOptions:
    # How much time before the event the clip keeps (default 5s).
    clipMs: float | None = None
    # Hard cap on frames so a long match cannot blow up memory (default 90).
    maxFrames: int | None = None


DEFAULT_CLIP_MS = 5000
DEFAULT_MAX_FRAMES = 90


def _clip_around(frames: list[ReplayFrame], event: ReplayEvent, options: ClipOptions) -> list[ReplayFrame]:
    clipMs = max(0, options.clipMs if options.clipMs is not None else DEFAULT_CLIP_MS)
    maxFrames = max(1, math.floor(options.maxFrames if options.maxFrames is not None else DEFAULT_MAX_FRAMES))
    from_ts = event.timestamp - clipMs
    window = [f for f in frames if from_ts <= f.timestamp <= event.timestamp]
    return window[-maxFrames:]


def _find_last(items: list[Any], predicate: Callable[[Any], bool]) -> Any | None:
    for item in reversed(items):
        if item is not None and predicate(item):
            return item
    return None


def extractKillcam(
    frames: list[ReplayFrame],
    events: list[ReplayEvent],
    victimId: str,
    options: ClipOptions | None = None,
) -> ReplayClip | None:
    """Killcam for a player who just got bound: the last few seconds of the
    fight seen from the arena, ending on the bind itself."""
    options = options or ClipOptions()
    event = _find_last(events, lambda e: e.victimId == victimId and e.type in NEUTRALISING_EVENTS)
    if event is None:
        return None
    clipMs = options.clipMs if options.clipMs is not None else DEFAULT_CLIP_MS
    return ReplayClip(
        kind="killcam",
        subjectId=victimId,
        targetId=event.attackerId,
        timestamp=event.timestamp,
        frames=_clip_around(frames, event, options),
        events=[e for e in events if event.timestamp - clipMs <= e.timestamp <= event.timestamp],
        summary="Вас устранили" if event.type == "kill" else "Вас связали",
    )


def extractBindcam(
    frames: list[ReplayFrame],
    events: list[ReplayEvent],
    binderId: str,
    options: ClipOptions | None = None,
) -> ReplayClip | None:
    """Bindcam for a player who just landed a bind: same clip, but centred on
    the attacker so the HUD can replay the moment from their side."""
    options = options or ClipOptions()
    event = _find_last(
        events,
        lambda e: e.attackerId == binderId and e.type in ("bind", "furniture_bind"),
    )
    if event is None:
        return None
    clipMs = options.clipMs if options.clipMs is not None else DEFAULT_CLIP_MS
    return ReplayClip(
        kind="bindcam",
        subjectId=binderId,
        targetId=event.victimId,
        timestamp=event.timestamp,
        frames=_clip_around(frames, event, options),
        events=[e for e in events if event.timestamp - clipMs <= e.timestamp <= event.timestamp],
        summary="Пристёгнут к мебели" if event.type == "furniture_bind" else "Цель связана",
    )


CommentaryKind = Literal["bind", "rescue", "objective", "escape", "info"]


@dataclass
class CommentatorLine:
    id: str
    timestamp: float
    kind: CommentaryKind
    text: str


def nameResolver(players: Iterable[PlayerState]) -> Callable[[str | None], str]:
    """Resolves a player id to a display name, falling back to a neutral label."""
    names = {player.id: player.name for player in players}

    def resolve(id: str | None) -> str:
        if not id:
            return "Неизвестный"
        return names.get(id, id)

    return resolve


def commentateEvent(event: ReplayEvent, nameOf: Callable[[str | None], str]) -> CommentatorLine | None:
    """One line of commentary for a single event, or ``None`` when it has no
    story."""
    id = f"{event.type}_{event.timestamp}_{event.attackerId or ''}_{event.victimId or ''}"

    def line(kind: CommentaryKind, text: str) -> CommentatorLine:
        return CommentatorLine(id=id, timestamp=event.timestamp, kind=kind, text=text)

    t = event.type
    if t == "bind":
        return line("bind", f"{nameOf(event.attackerId)} связывает {nameOf(event.victimId)}")
    if t == "kill":
        return line("bind", f"{nameOf(event.attackerId)} устраняет {nameOf(event.victimId)}")
    if t == "furniture_bind":
        return line("bind", f"{nameOf(event.attackerId)} пристёгивает {nameOf(event.victimId)} к мебели")
    if t == "revive":
        return line("rescue", f"{nameOf(event.attackerId)} вытаскивает {nameOf(event.victimId)} из пут")
    if t == "escape":
        return line("escape", f"{nameOf(event.victimId)} выбирается из пут")
    if t == "capture":
        return line("objective", f"{nameOf(event.attackerId)} берёт флаг")
    if t == "score":
        return line("objective", f"{nameOf(event.attackerId)} приносит очки команде")
    if t == "rescue":
        return line("rescue", f"{nameOf(event.attackerId)} выводит заложника")
    return None


def commentateEvents(events: list[ReplayEvent], nameOf: Callable[[str | None], str]) -> list[CommentatorLine]:
    """Commentary for a whole event log, oldest first."""
    lines: list[CommentatorLine] = []
    for event in events:
        line = commentateEvent(event, nameOf)
        if line is not None:
            lines.append(line)
    return sorted(lines, key=lambda l: l.timestamp)


def commentateMatch(
    rows: list[ScoreboardRow],
    standings: list[TeamStanding],
    mode: MatchMode,
    durationSeconds: float,
) -> list[CommentatorLine]:
    """Season-level lines: the result, the MVP and the best team."""
    minutes = max(0, math.floor(durationSeconds / 60))
    seconds = max(0, math.floor(durationSeconds % 60))
    stamp = f"{minutes}:{seconds:02d}"
    mvp = pickMvp(rows, mode)
    top = rankTeams(standings)[0] if standings else None
    lines: list[CommentatorLine] = [
        CommentatorLine(id="info_duration", timestamp=0, kind="info", text=f"Матч длился {stamp}")
    ]
    if top is not None and top.score > 0:
        lines.append(
            CommentatorLine(
                id="info_team", timestamp=0, kind="objective",
                text=f"Лучшая команда — {top.team.upper()} ({top.score:.0f})",
            )
        )
    if mvp is not None:
        player_name = next((row.name for row in rows if row.id == mvp.playerId), mvp.playerId)
        lines.append(
            CommentatorLine(
                id="info_mvp", timestamp=0, kind="info",
                text=f"MVP матча: {player_name} — {mvp.label.lower()}",
            )
        )
    return lines


@dataclass
class WarmupStatus:
    active: bool
    secondsRemaining: int
    label: str


def warmupStatus(match: MatchState) -> WarmupStatus:
    """Warmup countdown for the HUD; inactive once the match is running."""
    if match.phase == "ended":
        return WarmupStatus(False, 0, "Матч завершён")
    if match.phase == "warmup":
        seconds = max(0, math.ceil(match.warmupTimeRemaining or 0))
        return WarmupStatus(True, seconds, f"Разминка: {seconds}")
    if match.phase == "starting":
        return WarmupStatus(False, 0, "Приготовиться")
    return WarmupStatus(False, 0, "Матч идёт")
