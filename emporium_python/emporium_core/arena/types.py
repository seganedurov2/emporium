"""Arena types — port of ``src/shooter/types.ts``.

TS type aliases -> ``Literal``; interfaces -> ``@dataclass`` (mutable) or
``frozen=True`` for value objects. TS ``Map`` fields become ``dict`` keyed by
string id (insertion order preserved, like the JS engine relies upon).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, TypeAlias

TeamId = Literal["alpha", "bravo", "charlie", "delta", "spectator"]
MatchMode = Literal[
    "team_deathmatch",
    "battle_royale",
    "capture_flag",
    "control_points",
    "hostage_rescue",
    "one_vs_all",
    "custom",
]
WeaponCategory = Literal[
    "binding_rifle",
    "binding_pistol",
    "binding_grenade",
    "binding_mine",
    "binding_trap",
    "melee_binder",
]
BindType = Literal[
    "rope_classic",
    "rope_tech",
    "tape",
    "cuffs",
    "straps",
    "chain",
    "net",
    "foam",
    "gravity_field",
]
GagType = Literal[
    "ball_gag",
    "bit_gag",
    "ring_gag",
    "panel_gag",
    "muzzle",
    "tape_gag",
    "high_tech_muzzle",
]
BlindfoldType = Literal["cloth", "leather", "padded", "high_tech_visor"]

AttachmentType = Literal["scope", "barrel", "grip", "stock", "magazine", "ammo"]
ConsumableType = Literal["heal", "stamina", "bind_remover", "emp", "smoke", "flash"]
MatchPhase = Literal["warmup", "waiting", "starting", "active", "ended"]
FurnitureType = Literal["bed", "chair", "frame", "cross", "cage", "pole", "table"]
TrapKind = Literal["tripwire", "pressure", "proximity", "remote"]
BotDifficulty = Literal["easy", "normal", "hard", "expert"]
BotRole = Literal["assault", "support", "trapper", "sniper", "flanker"]
BotAiState = Literal[
    "idle",
    "patrol",
    "engage",
    "flank",
    "retreat",
    "rescue",
    "objective",
    "place_trap",
    "place_mine",
]
HitLocation = Literal["head", "torso", "arms", "legs"]
ReplayEventType = Literal[
    "kill",
    "bind",
    "capture",
    "rescue",
    "revive",
    "score",
    "furniture_bind",
    "escape",
]
TournamentStatus = Literal["upcoming", "registration", "active", "completed"]
BracketMatchStatus = Literal["pending", "active", "completed"]
MatchResult = Literal["win", "loss", "draw"]


@dataclass
class Vector3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


@dataclass
class Quaternion:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    w: float = 1.0


@dataclass
class BindPose:
    id: str
    name: str
    restrictionLevel: int
    animationKey: str
    furnitureRequired: str | None = None


@dataclass
class AttachmentConfig:
    id: str
    name: str
    type: AttachmentType
    effect: dict[str, float]
    compatible: list[str] | None = None


@dataclass
class ArmorConfig:
    id: str
    name: str
    bindResistance: float
    mobilityPenalty: float
    slots: int


@dataclass
class ConsumableConfig:
    id: str
    name: str
    type: ConsumableType
    effectValue: float
    cooldown: float


@dataclass
class WeaponConfig:
    id: str
    name: str
    category: WeaponCategory
    bindType: BindType
    damage: float
    range: float
    fireRate: float
    magazineSize: int
    reloadTime: float
    projectileSpeed: float
    spread: float
    recoil: Vector3
    attachments: list[AttachmentConfig] = field(default_factory=list)
    skinId: str | None = None
    burstCount: int | None = None
    burstDelay: float | None = None
    pellets: int | None = None
    fuseTime: float | None = None
    blastRadius: float | None = None
    empDuration: float | None = None
    armTime: float | None = None
    triggerRadius: float | None = None
    meleeRange: float | None = None
    lifeTime: float | None = None
    smokeDuration: float | None = None
    tripwireLength: float | None = None
    pressureRadius: float | None = None
    meleeArc: float | None = None
    projectile: bool | None = None


@dataclass
class Loadout:
    primary: WeaponConfig | None = None
    secondary: WeaponConfig | None = None
    grenade: WeaponConfig | None = None
    mine: WeaponConfig | None = None
    trap: WeaponConfig | None = None
    melee: WeaponConfig | None = None
    armor: ArmorConfig | None = None
    consumables: list[ConsumableConfig] = field(default_factory=list)


@dataclass
class BotBehavior:
    aggression: float
    coordination: float
    bindPreference: float
    rescuePriority: float
    objectiveFocus: float
    flanking: float
    coverUsage: float


@dataclass
class BotConfig:
    id: str
    name: str
    team: TeamId
    difficulty: BotDifficulty
    role: BotRole
    loadout: list[str]
    behavior: BotBehavior


@dataclass
class PlayerState:
    id: str
    name: str
    team: TeamId
    position: Vector3
    rotation: Quaternion
    velocity: Vector3
    health: float
    maxHealth: float
    isBound: bool
    bindLevel: float
    bindType: BindType | None
    gagType: GagType | None
    blindfoldType: BlindfoldType | None
    pose: BindPose | None
    stamina: float
    maxStamina: float
    isGrounded: bool
    isRagdoll: bool
    isBot: bool | None = None
    botConfig: BotConfig | None = None
    loadout: Loadout = field(default_factory=Loadout)
    score: float = 0.0
    kills: int = 0
    assists: int = 0
    captures: int = 0
    revives: int = 0
    binds: int | None = None


@dataclass
class Mutator:
    id: str
    name: str
    description: str
    effects: dict[str, float]


@dataclass
class MatchSettings:
    mode: MatchMode
    mapId: str
    maxPlayers: int
    teamCount: int
    timeLimit: float
    scoreLimit: float
    respawnTime: float
    friendlyFire: bool
    weaponsAllowed: list[str]
    mutators: list[Mutator]


@dataclass
class BindingFurniture:
    id: str
    name: str
    position: Vector3
    rotation: Quaternion
    type: FurnitureType
    poseSlots: list[BindPose]
    interactionRadius: float


@dataclass
class MapConfig:
    id: str
    name: str
    description: str
    previewImage: str
    boundsMin: Vector3
    boundsMax: Vector3
    spawnPoints: list[tuple[TeamId, Vector3, Quaternion]]
    flagPositions: list[tuple[TeamId, Vector3]] | None = None
    controlPoints: list[tuple[str, Vector3, float]] | None = None
    hostagePositions: list[Vector3] | None = None
    extractionPoints: list[Vector3] | None = None
    bindingFurniture: list[BindingFurniture] = field(default_factory=list)


@dataclass
class ProjectileState:
    id: str
    ownerId: str
    weaponId: str
    position: Vector3
    velocity: Vector3
    spawnTime: float
    bindType: BindType
    damage: float
    lifeTime: float | None = None
    hit: bool | None = None
    hitPoint: Vector3 | None = None
    hitNormal: Vector3 | None = None


@dataclass
class GrenadeState(ProjectileState):
    fuseTime: float = 0.0
    blastRadius: float = 0.0
    empDuration: float | None = None
    smokeDuration: float | None = None
    exploded: bool | None = None


@dataclass
class MineState:
    id: str
    ownerId: str
    position: Vector3
    team: TeamId
    armed: bool
    triggerRadius: float
    blastRadius: float
    bindType: BindType
    armTime: float | None = None
    armTimer: float | None = None
    triggered: bool | None = None
    targetId: str | None = None
    damage: float | None = None


@dataclass
class TrapState:
    id: str
    ownerId: str
    position: Vector3
    team: TeamId
    type: TrapKind
    armed: bool
    bindType: BindType
    armTime: float | None = None
    armTimer: float | None = None
    tripwireLength: float | None = None
    pressureRadius: float | None = None
    triggered: bool | None = None
    targetId: str | None = None
    damage: float | None = None


@dataclass
class BotState:
    targetId: str | None = None
    lastSeenTarget: float = 0.0
    path: list[Vector3] = field(default_factory=list)
    pathIndex: int = 0
    state: BotAiState = "idle"
    stateTimer: float = 0.0
    coverPosition: Vector3 | None = None
    lastShot: float = 0.0
    ammo: dict[str, float] = field(default_factory=dict)


@dataclass
class ZoneState:
    center: Vector3
    radius: float
    shrinkRate: float


@dataclass
class FlagState:
    carrierId: str | None
    position: Vector3
    homePosition: Vector3
    team: TeamId


@dataclass
class ControlPointState:
    team: TeamId | None
    captureProgress: float
    capturingTeam: TeamId | None


@dataclass
class HostageState:
    position: Vector3
    rescuerId: str | None
    rescued: bool


@dataclass
class MatchState:
    id: str
    settings: MatchSettings
    phase: MatchPhase
    timeRemaining: float
    warmupTimeRemaining: float | None = None
    scores: dict[str, float] = field(default_factory=dict)
    players: dict[str, PlayerState] = field(default_factory=dict)
    projectiles: dict[str, ProjectileState] = field(default_factory=dict)
    grenades: dict[str, GrenadeState] = field(default_factory=dict)
    mines: dict[str, MineState] = field(default_factory=dict)
    traps: dict[str, TrapState] = field(default_factory=dict)
    flags: dict[str, FlagState] = field(default_factory=dict)
    controlPoints: dict[str, ControlPointState] = field(default_factory=dict)
    hostages: dict[str, HostageState] = field(default_factory=dict)
    spectators: list[str] = field(default_factory=list)
    zone: ZoneState | None = None
    winner: TeamId | None = None
    mvp: str | None = None
    startedAt: float | None = None
    endedAt: float | None = None


@dataclass
class PlayerInput:
    move: Vector3 = field(default_factory=Vector3)
    look: Vector3 = field(default_factory=Vector3)
    jump: bool = False
    sprint: bool = False
    crouch: bool = False
    prone: bool = False
    fire: bool = False
    altFire: bool = False
    reload: bool = False
    interact: bool = False
    weaponSwitch: int = 0
    useConsumable: int = 0
    ads: bool = False
    lean: float = 0.0
    roll: bool = False
    mantle: bool = False
    isCooking: bool = False


@dataclass
class ReplayFrameSnapshot:
    position: Vector3
    rotation: Quaternion
    animation: str


@dataclass
class ReplayEvent:
    type: ReplayEventType
    timestamp: float
    details: dict[str, Any]
    attackerId: str | None = None
    victimId: str | None = None
    team: TeamId | None = None


@dataclass
class ReplayFrame:
    timestamp: float
    players: dict[str, ReplayFrameSnapshot]
    projectiles: dict[str, ProjectileState]
    events: list[ReplayEvent]


@dataclass
class CareerStats:
    matchesPlayed: int
    matchesWon: int
    totalBinds: int
    totalRevives: int
    totalCaptures: int
    favoriteWeapon: str
    favoriteMode: MatchMode
    kdRatio: float
    winRate: float
    longestBindStreak: int


@dataclass
class LoadoutPreset:
    id: str
    name: str
    loadout: Loadout
    mode: MatchMode | Literal["all"]


@dataclass
class MatchHistoryEntry:
    matchId: str
    timestamp: float
    mode: MatchMode
    mapId: str
    team: TeamId
    result: MatchResult
    score: float
    kills: int
    binds: int
    revives: int
    captures: int
    xpEarned: float
    currencyEarned: float
    mvp: bool
    duration: float
    loadoutUsed: str


@dataclass
class CareerProfile:
    playerId: str
    rank: int
    xp: float
    currency: float
    unlockedWeapons: list[str]
    unlockedAttachments: list[str]
    unlockedSkins: list[str]
    unlockedMaps: list[str]
    unlockedModes: list[MatchMode]
    statistics: CareerStats
    loadoutPresets: list[LoadoutPreset]
    matchHistory: list[MatchHistoryEntry]
    activeLoadoutId: str


@dataclass
class TournamentMatch:
    id: str
    teamA: str
    teamB: str
    winner: str | None
    scoreA: float
    scoreB: float
    status: BracketMatchStatus


@dataclass
class TournamentRound:
    matches: list[TournamentMatch]


@dataclass
class TournamentBracket:
    rounds: list[TournamentRound]


@dataclass
class Tournament:
    id: str
    name: str
    mode: MatchMode
    mapId: str
    maxTeams: int
    entryFee: float
    prizePool: float
    startTime: float
    status: TournamentStatus
    bracket: TournamentBracket


TypeAliasMap: TypeAlias = None  # placeholder to keep typing import meaningful
