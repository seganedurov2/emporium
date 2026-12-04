"""Arena match engine — deterministic port of ``src/shooter/matchEngine.ts``.

The TS engine is a React hook: it owns refs, intervals and a Rapier physics
world. The parts that define the *rules* are pure and live here:

- the match lifecycle (warmup -> starting -> active -> ended) with the exact
  timings of the hook (3 s warmup, 3 s "starting", one-second clock ticks);
- the battle-royale zone shrink and its out-of-zone damage;
- projectile / grenade / mine / trap application to players, including the hit
  location heuristic;
- bind escape (``processBindStruggle``) for players and respawn handling;
- win detection on the score limit and on the time limit.

What is intentionally *not* here (it stays in the view layer, exactly like in
the TS engine): keyboard input, camera, ragdolls, and Rapier ray casts. The
world is injected as ``world.castRay`` so a headless run has no physics.

Randomness and the clock are injected, so a match replays bit-for-bit:
``random`` is the seeded LCG from ``emporium_core.rng`` and ``now_ms`` is the
match clock rather than ``Date.now()``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Any, Callable, Iterable

from emporium_core.arena.types import (
    HitLocation,
    MatchMode,
    MatchPhase,
    MatchSettings,
    MatchState,
    PlayerState,
    ProjectileState,
    TeamId,
    Vector3,
)
from emporium_core.arena.weapons import (
    WEAPON_DATABASE,
    processBindStruggle,
    processExplosion,
    processHit,
    updateGrenades,
    updateMines,
    updateProjectiles,
    updateTraps,
)
from emporium_core.rng import create_seeded_random

# Timings copied from the hook: warmup counts down from 3, "starting" lasts 3 s.
WARMUP_SECONDS = 3
STARTING_SECONDS = 3
PHYSICS_STEP = 1 / 60
ZONE_MIN_RADIUS = 5.0
ZONE_DAMAGE_PER_TICK = 5.0

TEAMS: list[TeamId] = ["alpha", "bravo", "charlie", "delta"]


# ---------------------------------------------------------------------------
# Match creation
# ---------------------------------------------------------------------------


def default_settings(mode: MatchMode = "team_deathmatch", map_id: str = "arena_classic") -> MatchSettings:
    """The defaults the menu hands to ``new MatchState``."""
    return MatchSettings(
        mode=mode,
        mapId=map_id,
        maxPlayers=8,
        teamCount=2,
        timeLimit=300,
        scoreLimit=20,
        respawnTime=5,
        friendlyFire=False,
        weaponsAllowed=[w.id for w in WEAPON_DATABASE],
        mutators=[],
    )


def create_player(
    player_id: str,
    name: str,
    team: TeamId,
    position: Vector3 | None = None,
    *,
    is_bot: bool = False,
    health: float = 100.0,
) -> PlayerState:
    """A fresh, unbound player at the spawn point."""
    from emporium_core.arena.types import (
        Loadout,
        Quaternion,
    )

    return PlayerState(
        id=player_id,
        name=name,
        team=team,
        position=position or Vector3(0, 0, 0),
        rotation=Quaternion(),
        velocity=Vector3(0, 0, 0),
        health=health,
        maxHealth=100.0,
        isBound=False,
        bindLevel=0.0,
        bindType=None,
        gagType=None,
        blindfoldType=None,
        pose=None,
        stamina=100.0,
        maxStamina=100.0,
        isGrounded=True,
        isRagdoll=False,
        isBot=is_bot,
        loadout=Loadout(
            primary=WEAPON_DATABASE[0],
            secondary=WEAPON_DATABASE[5],
            grenade=WEAPON_DATABASE[8],
        ),
        score=0.0,
        kills=0,
        assists=0,
        captures=0,
        revives=0,
        binds=0,
    )


def create_match(
    players: Iterable[PlayerState],
    settings: MatchSettings | None = None,
    *,
    match_id: str = "local_match",
    phase: MatchPhase = "warmup",
) -> MatchState:
    """Collects players into a match in the warmup phase."""
    settings = settings or default_settings()
    roster = {player.id: player for player in players}
    scores: dict[str, float] = {team: 0.0 for team in TEAMS}
    return MatchState(
        id=match_id,
        settings=settings,
        phase=phase,
        timeRemaining=float(settings.timeLimit),
        warmupTimeRemaining=float(WARMUP_SECONDS),
        scores=scores,
        players=roster,
        spectators=[],
        winner=None,
    )


def spawn_position_for_team(team: TeamId, team_count: int = 2, radius: float = 20.0) -> Vector3:
    """Spawn points on a circle, one segment per team (mirrors the TS spawner)."""
    index = TEAMS.index(team) if team in TEAMS else 0
    count = max(1, team_count)
    angle = (2 * math.pi * index) / count
    return Vector3(round(math.cos(angle) * radius, 4), 0.0, round(math.sin(angle) * radius, 4))


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------


def start_match(match: MatchState) -> MatchState:
    """Warmup -> starting (the hook shows a 3 s countdown)."""
    return replace(match, phase="starting", startedAt=match.startedAt)


def begin_active(match: MatchState, *, now_ms: float = 0) -> MatchState:
    """starting -> active; stamps ``startedAt`` once, like the TS ref."""
    return replace(
        match,
        phase="active",
        startedAt=match.startedAt if match.startedAt is not None else now_ms,
    )


def end_match(match: MatchState, winner: TeamId | None = None, *, now_ms: float = 0) -> MatchState:
    return replace(
        match,
        phase="ended",
        winner=winner,
        startedAt=match.startedAt if match.startedAt is not None else now_ms,
        endedAt=now_ms,
    )


def mvp_of(match: MatchState) -> str | None:
    """Top player by score, then binds, then kills (same ordering as the board)."""
    players = sorted(
        match.players.values(),
        key=lambda p: (-(p.score or 0), -(p.binds or 0), -(p.kills or 0), p.name),
    )
    return players[0].id if players else None


def leader_and_winner(match: MatchState) -> TeamId:
    """Winner rule of the TS engine: ``alpha`` wins ties (``>=``)."""
    alpha = match.scores.get("alpha", 0.0)
    bravo = match.scores.get("bravo", 0.0)
    return "alpha" if alpha >= bravo else "bravo"


def award(team: TeamId, points: float, match: MatchState) -> MatchState:
    scores = dict(match.scores)
    scores[team] = scores.get(team, 0.0) + points
    return replace(match, scores=scores)


# ---------------------------------------------------------------------------
# Clock tick (once per second, mirrors the setInterval in the hook)
# ---------------------------------------------------------------------------


def tick_second(match: MatchState) -> MatchState:
    """One second of the match clock: warmup countdown, time limit, zone."""
    if match.phase == "ended":
        return match

    state = replace(match, timeRemaining=max(0.0, match.timeRemaining - 1))

    if match.phase == "warmup":
        remaining = max(0.0, (match.warmupTimeRemaining or 3) - 1)
        state = replace(state, warmupTimeRemaining=remaining)
        if remaining == 0:
            state = replace(state, phase="active")

    if state.timeRemaining <= 0:
        return end_match(state, leader_and_winner(state))

    if state.zone is not None:
        zone = replace(
            state.zone,
            radius=max(ZONE_MIN_RADIUS, state.zone.radius - state.zone.shrinkRate),
        )
        players = dict(state.players)
        for player_id, player in players.items():
            if player.isBound or player.health <= 0:
                continue
            dx = player.position.x - zone.center.x
            dz = player.position.z - zone.center.z
            if math.sqrt(dx * dx + dz * dz) > zone.radius:
                players[player_id] = replace(
                    player, health=max(0.0, player.health - ZONE_DAMAGE_PER_TICK)
                )
        state = replace(state, zone=zone, players=players)

    return state


# ---------------------------------------------------------------------------
# Physics + combat tick (60 Hz in the hook, one step here)
# ---------------------------------------------------------------------------


def _hit_location(player: PlayerState, point: Vector3 | None) -> HitLocation:
    """Height heuristic from the hook: head / torso / arms."""
    if point is None:
        return "torso"
    delta = point.y - player.position.y
    if delta > 1.5:
        return "head"
    if delta > 0.5:
        return "torso"
    return "arms"


def _weapon_for(weapon_id: str) -> Any:
    return next((w for w in WEAPON_DATABASE if w.id == weapon_id), None)


def _explosion_location(player: PlayerState, origin: Vector3) -> HitLocation:
    delta = player.position.y - origin.y
    if delta > 1.5:
        return "head"
    if delta > 0.5:
        return "torso"
    if delta > -0.5:
        return "arms"
    return "legs"


def step_physics(
    match: MatchState,
    *,
    delta: float = PHYSICS_STEP,
    world: Any = None,
    random: Any = None,
    collider_owner: Callable[[ProjectileState], str | None] | None = None,
) -> MatchState:
    """One physics step: projectiles, grenades, mines, traps, binds.

    ``collider_owner`` maps a projectile to the player id whose collider it
    hit; the physics layer (Rapier in the browser) provides that, and headless
    callers pass a lambda over their own collision test.
    """
    players = dict(match.players)

    projectiles = updateProjectiles(match.projectiles, delta, world)
    grenades = updateGrenades(match.grenades, delta, world)
    mines = updateMines(match.mines, delta, players)
    traps = updateTraps(match.traps, delta, players)

    # Players struggle out of binds (bots do not, same as the hook).
    for player_id, player in players.items():
        if player.isBot:
            continue
        if player.isBound:
            players[player_id] = processBindStruggle(player, delta)

    # Grenades that reached their fuse explode once and are removed.
    for grenade_id, grenade in list(grenades.items()):
        if not grenade.exploded:
            continue
        for player_id, player in players.items():
            if player.isBound or player.health <= 0:
                continue
            dx = player.position.x - grenade.position.x
            dy = player.position.y - grenade.position.y
            dz = player.position.z - grenade.position.z
            if math.sqrt(dx * dx + dy * dy + dz * dz) <= grenade.blastRadius:
                players[player_id] = processExplosion(
                    player,
                    {
                        "position": grenade.position,
                        "radius": grenade.blastRadius,
                        "bindType": grenade.bindType,
                        "damage": grenade.damage,
                        "empDuration": grenade.empDuration,
                    },
                    _explosion_location(player, grenade.position),
                )
        grenades.pop(grenade_id, None)

    for mine_id, mine in list(mines.items()):
        if mine.triggered and mine.targetId:
            target = players.get(mine.targetId)
            if target is not None:
                players[mine.targetId] = processExplosion(
                    target,
                    {
                        "position": mine.position,
                        "radius": mine.blastRadius,
                        "bindType": mine.bindType,
                        "damage": mine.damage if mine.damage is not None else 30,
                    },
                    "legs",
                )
            mines.pop(mine_id, None)

    for trap_id, trap in list(traps.items()):
        if trap.triggered and trap.targetId:
            target = players.get(trap.targetId)
            if target is not None:
                players[trap.targetId] = processExplosion(
                    target,
                    {
                        "position": trap.position,
                        "radius": 3,
                        "bindType": trap.bindType,
                        "damage": trap.damage if trap.damage is not None else 20,
                    },
                    "legs",
                )
            traps.pop(trap_id, None)

    # Direct projectile hits.
    for projectile_id, projectile in list(projectiles.items()):
        if not projectile.hit:
            continue
        owner = collider_owner(projectile) if collider_owner is not None else None
        if owner:
            target = players.get(owner)
            weapon = _weapon_for(projectile.weaponId)
            if target is not None and weapon is not None:
                players[owner] = processHit(
                    target,
                    projectile,
                    _hit_location(target, projectile.hitPoint),
                    weapon,
                    random=random if random is not None else _quiet_random(),
                )
        projectiles.pop(projectile_id, None)

    return replace(
        match,
        players=players,
        projectiles=projectiles,
        grenades=grenades,
        mines=mines,
        traps=traps,
    )


def _quiet_random() -> Callable[[], float]:
    """A fixed source for when the caller does not care about the variation."""

    def const() -> float:
        return 0.5

    return const


# ---------------------------------------------------------------------------
# Scoring and win conditions
# ---------------------------------------------------------------------------


def register_bind(match: MatchState, binder_id: str, victim_id: str) -> MatchState:
    """A bind scores for the binder's team and the victim is out until respawn."""
    binder = match.players.get(binder_id)
    victim = match.players.get(victim_id)
    if binder is None or victim is None or binder.team == victim.team:
        return match

    players = dict(match.players)
    players[binder_id] = replace(
        binder,
        binds=(binder.binds or 0) + 1,
        score=(binder.score or 0) + 10.0,
    )
    players[victim_id] = replace(victim, isBound=True, health=0.0)

    state = replace(match, players=players)
    state = award(binder.team, 10.0, state)

    if state.scores.get(binder.team, 0.0) >= state.settings.scoreLimit:
        return end_match(state, binder.team)
    return state


def register_capture(match: MatchState, player_id: str, points: float = 25.0) -> MatchState:
    player = match.players.get(player_id)
    if player is None:
        return match
    players = dict(match.players)
    players[player_id] = replace(
        player,
        captures=player.captures + 1,
        score=(player.score or 0) + points,
    )
    state = award(player.team, points, replace(match, players=players))
    if state.scores.get(player.team, 0.0) >= state.settings.scoreLimit:
        return end_match(state, player.team)
    return state


def register_revive(match: MatchState, rescuer_id: str, victim_id: str) -> MatchState:
    rescuer = match.players.get(rescuer_id)
    victim = match.players.get(victim_id)
    if rescuer is None or victim is None:
        return match
    players = dict(match.players)
    players[rescuer_id] = replace(
        rescuer,
        revives=rescuer.revives + 1,
        score=(rescuer.score or 0) + 5.0,
    )
    players[victim_id] = replace(
        victim,
        isBound=False,
        bindLevel=0.0,
        health=max(victim.health, 50.0),
        stamina=min(victim.maxStamina, victim.stamina + 30.0),
    )
    return award(rescuer.team, 5.0, replace(match, players=players))


def respawn(match: MatchState, player_id: str, team_count: int = 2) -> MatchState:
    """Puts a bound or wiped-out player back at their team spawn, unbinds them."""
    player = match.players.get(player_id)
    if player is None:
        return match
    players = dict(match.players)
    players[player_id] = replace(
        player,
        position=spawn_position_for_team(player.team, team_count),
        health=player.maxHealth,
        stamina=player.maxStamina,
        isBound=False,
        bindLevel=0.0,
        bindType=None,
        gagType=None,
        blindfoldType=None,
        pose=None,
        isRagdoll=False,
    )
    return replace(match, players=players)


def players_to_respawn(match: MatchState) -> list[str]:
    return [
        player_id
        for player_id, player in match.players.items()
        if player.health <= 0 or player.isBound
    ]


# ---------------------------------------------------------------------------
# Snapshot for the HUD / scoreboard
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MatchSnapshot:
    phase: MatchPhase
    time_remaining: int
    warmup_remaining: int
    scores: dict[str, float]
    alive: int
    bound: int
    winner: TeamId | None
    score_limit: float
    zone_radius: float | None


def snapshot(match: MatchState) -> MatchSnapshot:
    alive = sum(
        1 for p in match.players.values() if p.health > 0 and not p.isBound
    )
    bound = sum(1 for p in match.players.values() if p.isBound)
    return MatchSnapshot(
        phase=match.phase,
        time_remaining=int(math.ceil(match.timeRemaining)),
        warmup_remaining=int(math.ceil(match.warmupTimeRemaining or 0)),
        scores=dict(match.scores),
        alive=alive,
        bound=bound,
        winner=match.winner,
        score_limit=match.settings.scoreLimit,
        zone_radius=match.zone.radius if match.zone is not None else None,
    )


# ---------------------------------------------------------------------------
# Headless match runner — used by the GUI and the tests
# ---------------------------------------------------------------------------


def simulate_duel(
    seed: int = 1,
    *,
    seconds: int = 120,
    score_limit: float = 20.0,
) -> MatchState:
    """Runs a deterministic one-on-one between two bots without physics.

    Each second both fighters take a turn: the attacker that wins a seeded coin
    toss lands a bind (``register_bind``), otherwise the loser struggles free.
    This is the same rule set the hook applies to real players, so the GUI can
    show a live match before the bot AI is ported.
    """
    rng = create_seeded_random(seed)
    settings = default_settings()
    settings = replace(settings, scoreLimit=score_limit)
    alpha = create_player("bot_alpha", "Клинок", "alpha", spawn_position_for_team("alpha"), is_bot=True)
    bravo = create_player("bot_bravo", "Тень", "bravo", spawn_position_for_team("bravo"), is_bot=True)
    match = create_match([alpha, bravo], settings)

    match = begin_active(start_match(match))
    for _ in range(seconds):
        if match.phase == "ended":
            break
        match = tick_second(match)
        first, second = ("bot_alpha", "bot_bravo") if rng() < 0.5 else ("bot_bravo", "bot_alpha")
        if rng() < 0.55:
            match = register_bind(match, first, second)
            # The victim respawns after their respawn time.
            if (match.scores.get(match.players[first].team, 0) % 30) < 10:
                match = respawn(match, second)
        else:
            match = respawn(match, second)
    if match.phase != "ended":
        match = end_match(match, leader_and_winner(match))
    return replace(match, mvp=mvp_of(match))
