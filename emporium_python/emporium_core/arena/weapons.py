"""Arena weapons — port of ``src/shooter/weapons.ts`` (TS).

Deterministic headless port:
- ``Math._as_fn(random)()`` -> an injected ``RandomFn`` (``random=`` parameter).
- ``Date.now()`` -> an injected monotonic ms counter (``now_ms=`` parameter).
- rapier3d ray casts -> an injected ``world`` object with
  ``castRay(origin, direction, maxToi) -> (toi, normal) | None`` (the physics
  layer stays out of the deterministic core, like in the TS engine).

Pure data tables (``BIND_TYPES``, ``GAG_TYPES``, ``BLINDFOLD_TYPES``,
``BIND_POSES``, ``WEAPON_DATABASE``, ``ATTACHMENT_DATABASE``) are ported
verbatim.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, replace
from typing import Any, cast

from emporium_core.arena.types import (
    ArmorConfig,
    AttachmentConfig,
    BindPose,
    BindType,
    BlindfoldType,
    GrenadeState,
    GagType,
    HitLocation,
    MineState,
    ProjectileState,
    TeamId,
    TrapKind,
    TrapState,
    Vector3,
    WeaponCategory,
    WeaponConfig,
)
from emporium_core.rng import RandomFn

def _as_fn(rng: Any) -> RandomFn:
    """Accept both a plain callable and a ``SeededRandom`` instance."""
    if callable(rng):
        return cast(RandomFn, rng)
    if hasattr(rng, "random") and callable(rng.random):
        return cast(RandomFn, rng.random)
    raise TypeError(f"not a random source: {rng!r}")


# ---------------------------------------------------------------- lookup tables


@dataclass(frozen=True)
class BindTypeData:
    name: str
    color: str
    escapeDifficulty: float
    duration: float


BIND_TYPES: dict[BindType, BindTypeData] = {
    "rope_classic": BindTypeData("Classic Rope", "#8B4513", 30, 120),
    "rope_tech": BindTypeData("Tech Rope", "#4A90D9", 50, 180),
    "tape": BindTypeData("Binding Tape", "#C0C0C0", 40, 90),
    "cuffs": BindTypeData("Handcuffs", "#2C2C2C", 60, 240),
    "straps": BindTypeData("Leather Straps", "#4A2C1A", 45, 150),
    "chain": BindTypeData("Chain", "#555555", 70, 300),
    "net": BindTypeData("Capture Net", "#228B22", 35, 100),
    "foam": BindTypeData("Expanding Foam", "#FFD700", 55, 200),
    "gravity_field": BindTypeData("Gravity Field", "#8A2BE2", 80, 60),
}


@dataclass(frozen=True)
class GagTypeData:
    name: str
    silenceLevel: float
    droolFactor: float


GAG_TYPES: dict[GagType, GagTypeData] = {
    "ball_gag": GagTypeData("Ball Gag", 0.7, 0.8),
    "bit_gag": GagTypeData("Bit Gag", 0.5, 0.6),
    "ring_gag": GagTypeData("Ring Gag", 0.4, 0.9),
    "panel_gag": GagTypeData("Panel Gag", 0.9, 0.3),
    "muzzle": GagTypeData("Muzzle", 0.95, 0.2),
    "tape_gag": GagTypeData("Tape Gag", 0.85, 0.4),
    "high_tech_muzzle": GagTypeData("High-Tech Muzzle", 1.0, 0.1),
}


@dataclass(frozen=True)
class BlindfoldTypeData:
    name: str
    visionBlock: float
    comfort: float
    holoDisplay: bool


BLINDFOLD_TYPES: dict[BlindfoldType, BlindfoldTypeData] = {
    "cloth": BlindfoldTypeData("Cloth Blindfold", 0.95, 0.7, False),
    "leather": BlindfoldTypeData("Leather Blindfold", 1.0, 0.5, False),
    "padded": BlindfoldTypeData("Padded Blindfold", 1.0, 0.9, False),
    "high_tech_visor": BlindfoldTypeData("High-Tech Visor", 1.0, 0.8, True),
}


BIND_POSES: list[BindPose] = [
    BindPose("hands_front", "Hands Front", 20, "bind_hands_front"),
    BindPose("hands_back", "Hands Behind Back", 40, "bind_hands_back"),
    BindPose("hogtie", "Hogtie", 80, "bind_hogtie"),
    BindPose("spread_eagle", "Spread Eagle", 90, "bind_spread_eagle", "bed"),
    BindPose("chair_tied", "Chair Bound", 60, "bind_chair", "chair"),
    BindPose("frame_bound", "Frame Bound", 85, "bind_frame", "frame"),
    BindPose("cross_bound", "St. Andrews Cross", 95, "bind_cross", "cross"),
    BindPose("cage_confined", "Cage Confined", 100, "bind_cage", "cage"),
    BindPose("pole_dance", "Pole Bound", 50, "bind_pole", "pole"),
    BindPose("table_strapped", "Table Strapped", 75, "bind_table", "table"),
    BindPose("suspended", "Suspended", 90, "bind_suspended", "frame"),
    BindPose("frog_tie", "Frog Tie", 55, "bind_frog"),
    BindPose("shrimp_tie", "Shrimp Tie", 70, "bind_shrimp"),
    BindPose("box_tie", "Box Tie", 65, "bind_box"),
]


def _w(
    id: str,
    name: str,
    category: WeaponCategory,
    bindType: BindType,
    damage: float,
    range: float,
    fireRate: float,
    magazineSize: int,
    reloadTime: float,
    projectileSpeed: float,
    spread: float,
    recoil: tuple[float, float, float],
    **extra: Any,
) -> WeaponConfig:
    kwargs: dict[str, Any] = {}
    for key, value in extra.items():
        if value is not None:
            kwargs[key] = value
    return WeaponConfig(
        id=id,
        name=name,
        category=category,
        bindType=bindType,
        damage=damage,
        range=range,
        fireRate=fireRate,
        magazineSize=magazineSize,
        reloadTime=reloadTime,
        projectileSpeed=projectileSpeed,
        spread=spread,
        recoil=Vector3(*recoil),
        **kwargs,
    )


WEAPON_DATABASE: list[WeaponConfig] = [
    _w("binder_ar_standard", "Standard Binding Rifle", "binding_rifle", "rope_tech",
       25, 80, 600, 30, 2.5, 120, 0.02, (0.5, 0.8, 0.1), burstCount=1, burstDelay=0.0),
    _w("binder_ar_precision", "Precision Binding Rifle", "binding_rifle", "rope_tech",
       35, 150, 180, 10, 3.0, 200, 0.005, (0.8, 1.2, 0.2), burstCount=1, burstDelay=0.0),
    _w("binder_ar_burst", "Burst Binding Rifle", "binding_rifle", "rope_tech",
       22, 100, 450, 30, 2.8, 110, 0.03, (0.6, 0.9, 0.15), burstCount=3, burstDelay=0.06),
    _w("binder_smg_compact", "Compact Binding SMG", "binding_rifle", "tape",
       15, 40, 900, 40, 2.0, 80, 0.05, (0.3, 0.5, 0.05), burstCount=1, burstDelay=0.0),
    _w("binder_shotgun", "Binding Shotgun", "binding_rifle", "net",
       8, 25, 80, 8, 3.5, 60, 0.15, (1.5, 2.0, 0.3), pellets=12, burstCount=1, burstDelay=0.0),
    _w("binder_pistol_standard", "Standard Binding Pistol", "binding_pistol", "rope_classic",
       20, 35, 300, 15, 1.8, 90, 0.03, (0.4, 0.6, 0.1), burstCount=1, burstDelay=0.0),
    _w("binder_pistol_heavy", "Heavy Binding Revolver", "binding_pistol", "cuffs",
       45, 40, 120, 6, 3.0, 100, 0.02, (1.2, 1.8, 0.3), burstCount=1, burstDelay=0.0),
    _w("binder_pistol_machine", "Machine Binding Pistol", "binding_pistol", "tape",
       12, 30, 800, 30, 2.2, 75, 0.06, (0.5, 0.7, 0.1), burstCount=1, burstDelay=0.0),
    _w("binder_grenade_standard", "Binding Grenade", "binding_grenade", "foam",
       10, 15, 0, 1, 0, 25, 0, (0, 0, 0), fuseTime=3.0, blastRadius=4.0),
    _w("binder_grenade_emp", "EMP Binding Grenade", "binding_grenade", "gravity_field",
       5, 12, 0, 1, 0, 20, 0, (0, 0, 0), fuseTime=2.0, blastRadius=5.0, empDuration=4.0),
    _w("binder_grenade_smoke", "Smoke Binding Grenade", "binding_grenade", "net",
       8, 10, 0, 1, 0, 22, 0, (0, 0, 0), fuseTime=1.5, blastRadius=6.0, smokeDuration=15.0),
    _w("binder_mine_standard", "Binding Mine", "binding_mine", "cuffs",
       30, 3, 0, 1, 0, 0, 0, (0, 0, 0), armTime=2.0, triggerRadius=2.0, blastRadius=3.0),
    _w("binder_mine_proximity", "Proximity Binding Mine", "binding_mine", "chain",
       25, 4, 0, 1, 0, 0, 0, (0, 0, 0), armTime=3.0, triggerRadius=3.0, blastRadius=4.0),
    _w("binder_trap_tripwire", "Tripwire Trap", "binding_trap", "rope_classic",
       20, 5, 0, 1, 0, 0, 0, (0, 0, 0), armTime=1.0, tripwireLength=4.0),
    _w("binder_trap_pressure", "Pressure Plate Trap", "binding_trap", "straps",
       15, 2, 0, 1, 0, 0, 0, (0, 0, 0), armTime=1.5, pressureRadius=1.5),
    _w("binder_melee_whip", "Binding Whip", "melee_binder", "rope_classic",
       35, 5, 100, 1, 0, 0, 0, (0.8, 0.4, 0.2), meleeRange=5.0, meleeArc=120.0),
    _w("binder_melee_bolas", "Bolas", "melee_binder", "chain",
       40, 8, 80, 3, 2.0, 30, 0.05, (0.5, 0.3, 0.1), meleeRange=8.0, meleeArc=60.0, projectile=True),
]

ATTACHMENT_DATABASE: list[AttachmentConfig] = [
    AttachmentConfig("scope_red_dot", "Red Dot Sight", "scope", {"spread": -0.01, "range": 1.2}, ["binding_rifle", "binding_pistol"]),
    AttachmentConfig("scope_holo", "Holographic Sight", "scope", {"spread": -0.005, "range": 1.15}, ["binding_rifle", "binding_pistol"]),
    AttachmentConfig("scope_2x", "2x Scope", "scope", {"spread": -0.015, "range": 1.5}, ["binding_rifle"]),
    AttachmentConfig("scope_4x", "4x Scope", "scope", {"spread": -0.02, "range": 2.0}, ["binding_rifle"]),
    AttachmentConfig("barrel_long", "Extended Barrel", "barrel", {"range": 1.3, "projectileSpeed": 1.2, "mobility": -0.1}, ["binding_rifle", "binding_pistol"]),
    AttachmentConfig("barrel_suppressed", "Suppressor", "barrel", {"noise": -0.8, "range": 0.9, "damage": 0.95}, ["binding_rifle", "binding_pistol"]),
    AttachmentConfig("barrel_compensator", "Compensator", "barrel", {"recoil": -0.3, "noise": 0.2}, ["binding_rifle", "binding_pistol"]),
    AttachmentConfig("grip_vertical", "Vertical Grip", "grip", {"recoil": -0.2, "spread": -0.005}, ["binding_rifle", "binding_pistol"]),
    AttachmentConfig("grip_angled", "Angled Grip", "grip", {"recoil": -0.15, "adsSpeed": 1.1}, ["binding_rifle", "binding_pistol"]),
    AttachmentConfig("grip_stippled", "Stippled Grip", "grip", {"recoil": -0.1, "mobility": 0.05}, ["binding_rifle", "binding_pistol"]),
    AttachmentConfig("stock_tactical", "Tactical Stock", "stock", {"recoil": -0.25, "adsSpeed": 1.15, "mobility": -0.05}, ["binding_rifle"]),
    AttachmentConfig("stock_minimal", "Minimal Stock", "stock", {"mobility": 0.15, "recoil": 0.1}, ["binding_rifle"]),
    AttachmentConfig("mag_extended", "Extended Magazine", "magazine", {"magazineSize": 1.5, "reloadTime": 1.2}, ["binding_rifle", "binding_pistol"]),
    AttachmentConfig("mag_fast", "Fast Mag", "magazine", {"reloadTime": 0.7, "magazineSize": 0.9}, ["binding_rifle", "binding_pistol"]),
    AttachmentConfig("mag_drum", "Drum Magazine", "magazine", {"magazineSize": 2.0, "reloadTime": 1.5, "mobility": -0.15}, ["binding_rifle"]),
    AttachmentConfig("ammo_binding_enhanced", "Enhanced Binding Ammo", "ammo", {"damage": 1.2, "bindDuration": 1.3}, ["binding_rifle", "binding_pistol", "binding_grenade"]),
    AttachmentConfig("ammo_piercing", "Piercing Ammo", "ammo", {"armorPen": 1.5, "bindDuration": 0.8}, ["binding_rifle", "binding_pistol", "binding_grenade"]),
    AttachmentConfig("ammo_sticky", "Sticky Ammo", "ammo", {"stickChance": 1.0, "projectileSpeed": 0.9}, ["binding_rifle", "binding_pistol", "binding_grenade"]),
]


# ---------------------------------------------------------------- helpers


def getWeaponConfig(weaponId: str) -> WeaponConfig | None:
    for w in WEAPON_DATABASE:
        if w.id == weaponId:
            return w
    return None


def getAttachmentsForWeapon(weaponId: str) -> list[AttachmentConfig]:
    weapon = getWeaponConfig(weaponId)
    if weapon is None:
        return []
    return [
        a
        for a in ATTACHMENT_DATABASE
        if a.compatible is not None and weapon.category in a.compatible
    ]


def applyAttachments(weapon: WeaponConfig, attachmentIds: list[str]) -> WeaponConfig:
    attachments = [
        a
        for a in (next((x for x in ATTACHMENT_DATABASE if x.id == i), None) for i in attachmentIds)
        if a is not None
    ]
    modified = replace(weapon)

    for attachment in attachments:
        for key, value in attachment.effect.items():
            if hasattr(modified, key):
                current = getattr(modified, key)
                if isinstance(current, (int, float)) and not isinstance(current, bool):
                    setattr(modified, key, current * value)

    modified.attachments = attachments
    return modified


# ---------------------------------------------------------------- weapon state


@dataclass
class WeaponState:
    currentSlot: str
    fireTimer: float
    reloadTimer: float
    isReloading: bool
    ammo: dict[str, float]
    burstCounter: int
    burstTimer: float
    isBursting: bool
    cookTimer: float
    isCooking: bool
    adsProgress: float
    isADS: bool


SLOT_WEAPON_IDS: dict[str, str] = {
    "primary": "binder_ar_standard",
    "secondary": "binder_pistol_standard",
    "grenade": "binder_grenade_standard",
    "mine": "binder_mine_standard",
    "trap": "binder_trap_pressure",
    "melee": "binder_melee_whip",
}


def createDefaultWeaponState() -> WeaponState:
    return WeaponState(
        currentSlot="primary",
        fireTimer=0.0,
        reloadTimer=0.0,
        isReloading=False,
        ammo={"primary": 30, "secondary": 15, "grenade": 2, "mine": 2, "trap": 2, "melee": 1},
        burstCounter=0,
        burstTimer=0.0,
        isBursting=False,
        cookTimer=0.0,
        isCooking=False,
        adsProgress=0.0,
        isADS=False,
    )


def _slot_weapon(slot: str) -> WeaponConfig | None:
    return getWeaponConfig(SLOT_WEAPON_IDS.get(slot, "binder_ar_standard"))


def updateWeaponState(
    state: WeaponState,
    deltaTime: float,
    input: dict[str, Any],
) -> WeaponState:
    newState = replace(state)
    slots = ["primary", "secondary", "grenade", "mine", "trap", "melee"]

    if newState.fireTimer > 0:
        newState.fireTimer -= deltaTime
    if newState.reloadTimer > 0:
        newState.reloadTimer -= deltaTime
        if newState.reloadTimer <= 0:
            newState.isReloading = False
            slot = newState.currentSlot if newState.currentSlot in slots else "primary"
            weapon = _slot_weapon(slot)
            newState.ammo[slot] = weapon.magazineSize if weapon else 1

    if newState.burstTimer > 0:
        newState.burstTimer -= deltaTime
    if newState.isBursting and newState.burstTimer <= 0 and newState.burstCounter > 0:
        slot = newState.currentSlot if newState.currentSlot in slots else "primary"
        weapon = _slot_weapon(slot)
        if weapon is not None and weapon.burstCount is not None and weapon.burstCount > 1:
            newState.burstTimer = weapon.burstDelay if weapon.burstDelay is not None else 0.06
            newState.burstCounter -= 1
        else:
            newState.isBursting = False

    if input["ads"]:
        newState.adsProgress = min(1.0, newState.adsProgress + deltaTime * 8)
        newState.isADS = newState.adsProgress > 0.5
    else:
        newState.adsProgress = max(0.0, newState.adsProgress - deltaTime * 10)
        newState.isADS = False

    if input["isCooking"]:
        newState.cookTimer = min(3.0, newState.cookTimer + deltaTime)
        newState.isCooking = True
    elif newState.isCooking:
        newState.isCooking = False

    return newState


def canFire(state: WeaponState) -> bool:
    if state.isReloading:
        return False
    if state.fireTimer > 0:
        return False
    if state.ammo.get(state.currentSlot, 0) <= 0:
        return False
    return True


def fireWeapon(
    state: WeaponState,
    weapon: WeaponConfig,
    position: Vector3,
    direction: Vector3,
    spread: float,
    *,
    random: Any,
    now_ms: float,
) -> tuple[list[ProjectileState | MineState | TrapState], WeaponState, Vector3]:
    """Fires the weapon. ``random`` replaces ``Math._as_fn(random)()`` and ``now_ms``
    replaces ``Date.now()`` so the core stays deterministic."""
    newState = replace(state)
    projectiles: list[ProjectileState | MineState | TrapState] = []
    zero = Vector3(0, 0, 0)

    if weapon.category == "binding_grenade":
        grenade = createGrenade("owner", weapon, position, direction, random=random, now_ms=now_ms)
        return [grenade], newState, zero

    if weapon.category == "binding_mine":
        mine = createMine("owner", "alpha", weapon, position, now_ms=now_ms, random=random)
        return [mine], newState, zero

    if weapon.category == "binding_trap":
        trap = createTrap("owner", "alpha", weapon, position, "pressure", now_ms=now_ms, random=random)
        return [trap], newState, zero

    if weapon.category == "melee_binder":
        if weapon.projectile:
            bolas = createProjectile("owner", weapon, position, direction, random=random, now_ms=now_ms)
            newState.ammo[newState.currentSlot] = newState.ammo.get(newState.currentSlot, 0) - 1
            newState.fireTimer = 60 / (weapon.fireRate or 60)
            return (
                [bolas],
                newState,
                Vector3(weapon.recoil.x, weapon.recoil.y, weapon.recoil.z),
            )

        meleeHit = createProjectile("owner", weapon, position, direction, random=random, now_ms=now_ms)
        meleeHit.position = Vector3(position.x, position.y, position.z)
        newState.ammo[newState.currentSlot] = newState.ammo.get(newState.currentSlot, 0) - 1
        newState.fireTimer = 60 / (weapon.fireRate or 60)
        return (
            [meleeHit],
            newState,
            Vector3(weapon.recoil.x, weapon.recoil.y, weapon.recoil.z),
        )

    burstCount = weapon.burstCount if weapon.burstCount is not None else 1
    burstDelay = weapon.burstDelay if weapon.burstDelay is not None else 0.0
    pellets = weapon.pellets if weapon.pellets is not None else 1

    if burstCount > 1:
        newState.isBursting = True
        newState.burstCounter = burstCount - 1
        newState.burstTimer = burstDelay

    for _ in range(pellets):
        if pellets > 1:
            pelletSpread = Vector3(
                (_as_fn(random)() - 0.5) * spread * 2,
                (_as_fn(random)() - 0.5) * spread * 2,
                (_as_fn(random)() - 0.5) * spread * 2,
            )
        else:
            pelletSpread = Vector3(0, 0, 0)

        pelletDir = Vector3(
            direction.x + pelletSpread.x,
            direction.y + pelletSpread.y,
            direction.z + pelletSpread.z,
        )
        length = (pelletDir.x**2 + pelletDir.y**2 + pelletDir.z**2) ** 0.5
        if length > 0:
            pelletDir.x /= length
            pelletDir.y /= length
            pelletDir.z /= length

        projectiles.append(
            createProjectile("owner", weapon, position, pelletDir, random=random, now_ms=now_ms)
        )

    newState.ammo[newState.currentSlot] = max(
        0, newState.ammo.get(newState.currentSlot, 0) - 1
    )
    newState.fireTimer = 60 / (weapon.fireRate or 60)

    recoilMult = 0.5 if newState.isADS else 1.0
    recoil = Vector3(
        (_as_fn(random)() - 0.5) * weapon.recoil.x * recoilMult * 2,
        _as_fn(random)() * weapon.recoil.y * recoilMult,
        (_as_fn(random)() - 0.5) * weapon.recoil.z * recoilMult,
    )

    return projectiles, newState, recoil


def createProjectile(
    ownerId: str,
    weapon: WeaponConfig,
    position: Vector3,
    direction: Vector3,
    *,
    random: Any,
    now_ms: float,
) -> ProjectileState:
    return ProjectileState(
        id=f"proj_{now_ms}_{_id_suffix(random)}",
        ownerId=ownerId,
        weaponId=weapon.id,
        position=Vector3(position.x, position.y, position.z),
        velocity=Vector3(
            direction.x * weapon.projectileSpeed,
            direction.y * weapon.projectileSpeed,
            direction.z * weapon.projectileSpeed,
        ),
        spawnTime=now_ms,
        bindType=weapon.bindType,
        damage=weapon.damage,
        lifeTime=weapon.range / weapon.projectileSpeed if weapon.projectileSpeed else None,
    )


def _id_suffix(random: Any) -> str:
    # JS: Math._as_fn(random)().toString(36).slice(2, 9) -> 7 base36 chars.
    value = _as_fn(random)() * (36**7)
    chars = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = []
    for _ in range(7):
        out.append(chars[int(value) % 36])
        value = int(value) // 36
    return "".join(out)


def createGrenade(
    ownerId: str,
    weapon: WeaponConfig,
    position: Vector3,
    direction: Vector3,
    *,
    random: Any,
    now_ms: float,
) -> GrenadeState:
    createProjectile(ownerId, weapon, position, direction, random=random, now_ms=now_ms)
    return GrenadeState(
        id=f"grenade_{now_ms}_{_id_suffix(random)}",
        ownerId=ownerId,
        weaponId=weapon.id,
        position=Vector3(position.x, position.y, position.z),
        velocity=Vector3(
            direction.x * weapon.projectileSpeed,
            direction.y * weapon.projectileSpeed + 5,
            direction.z * weapon.projectileSpeed,
        ),
        spawnTime=now_ms,
        bindType=weapon.bindType,
        damage=weapon.damage,
        lifeTime=weapon.range / weapon.projectileSpeed if weapon.projectileSpeed else None,
        fuseTime=(weapon.fuseTime if weapon.fuseTime is not None else 3) * 1000,
        blastRadius=weapon.blastRadius if weapon.blastRadius is not None else 4,
        empDuration=weapon.empDuration,
        smokeDuration=weapon.smokeDuration,
    )


def createMine(
    ownerId: str,
    team: TeamId,
    weapon: WeaponConfig,
    position: Vector3,
    *,
    now_ms: float,
    random: Any,
) -> MineState:
    return MineState(
        id=f"mine_{now_ms}_{_id_suffix(random)}",
        ownerId=ownerId,
        position=Vector3(position.x, position.y, position.z),
        team=team,
        armed=False,
        armTime=(weapon.armTime if weapon.armTime is not None else 2) * 1000,
        armTimer=0.0,
        triggerRadius=weapon.triggerRadius if weapon.triggerRadius is not None else 2,
        blastRadius=weapon.blastRadius if weapon.blastRadius is not None else 3,
        bindType=weapon.bindType,
    )


def createTrap(
    ownerId: str,
    team: TeamId,
    weapon: WeaponConfig,
    position: Vector3,
    type: TrapKind,
    *,
    now_ms: float,
    random: Any,
) -> TrapState:
    return TrapState(
        id=f"trap_{now_ms}_{_id_suffix(random)}",
        ownerId=ownerId,
        position=Vector3(position.x, position.y, position.z),
        team=team,
        type=type,
        armed=False,
        armTime=(weapon.armTime if weapon.armTime is not None else 1) * 1000,
        armTimer=0.0,
        tripwireLength=weapon.tripwireLength,
        pressureRadius=weapon.pressureRadius,
        bindType=weapon.bindType,
    )


# ---------------------------------------------------------------- projectiles


def updateProjectiles(
    projectiles: dict[str, ProjectileState],
    deltaTime: float,
    world: Any,
) -> dict[str, ProjectileState]:
    """``world.castRay(origin, direction, maxToi)`` must return
    ``(toi, normal: Vector3)`` or ``None``."""
    updated: dict[str, ProjectileState] = {}

    for id, proj in projectiles.items():
        newProj = replace(proj)
        newProj.position = Vector3(
            proj.position.x + proj.velocity.x * deltaTime,
            proj.position.y + proj.velocity.y * deltaTime - 4.9 * deltaTime**2,
            proj.position.z + proj.velocity.z * deltaTime,
        )
        newProj.velocity = Vector3(
            proj.velocity.x * 0.999,
            proj.velocity.y - 9.81 * deltaTime,
            proj.velocity.z * 0.999,
        )
        newProj.lifeTime = (newProj.lifeTime if newProj.lifeTime is not None else 10) - deltaTime

        if newProj.lifeTime <= 0:
            continue

        speed = (newProj.velocity.x**2 + newProj.velocity.y**2 + newProj.velocity.z**2) ** 0.5
        hit = world.castRay(newProj.position, newProj.velocity, speed * deltaTime + 0.1) if world is not None else None

        if hit is not None:
            toi, normal = hit
            hitPoint = Vector3(
                newProj.position.x + newProj.velocity.x * toi,
                newProj.position.y + newProj.velocity.y * toi,
                newProj.position.z + newProj.velocity.z * toi,
            )
            newProj.position = hitPoint
            newProj.hit = True
            newProj.hitPoint = hitPoint
            newProj.hitNormal = normal

        updated[id] = newProj

    return updated


def updateGrenades(
    grenades: dict[str, GrenadeState],
    deltaTime: float,
    world: Any,
) -> dict[str, GrenadeState]:
    updated: dict[str, GrenadeState] = {}

    for id, grenade in grenades.items():
        newGrenade = replace(grenade)
        newGrenade.fuseTime -= deltaTime * 1000

        if newGrenade.fuseTime <= 0:
            newGrenade.exploded = True
            updated[id] = newGrenade
            continue

        newGrenade.position = Vector3(
            grenade.position.x + grenade.velocity.x * deltaTime,
            grenade.position.y + grenade.velocity.y * deltaTime - 4.9 * deltaTime**2,
            grenade.position.z + grenade.velocity.z * deltaTime,
        )
        newGrenade.velocity = Vector3(
            grenade.velocity.x * 0.99,
            grenade.velocity.y - 9.81 * deltaTime,
            grenade.velocity.z * 0.99,
        )

        speed = (newGrenade.velocity.x**2 + newGrenade.velocity.y**2 + newGrenade.velocity.z**2) ** 0.5
        hit = world.castRay(newGrenade.position, newGrenade.velocity, speed * deltaTime + 0.1) if world is not None else None

        if hit is not None:
            toi, _normal = hit
            newGrenade.position = Vector3(
                newGrenade.position.x + newGrenade.velocity.x * toi,
                newGrenade.position.y + newGrenade.velocity.y * toi,
                newGrenade.position.z + newGrenade.velocity.z * toi,
            )
            newGrenade.velocity = Vector3(0, 0, 0)

        updated[id] = newGrenade

    return updated


def updateMines(
    mines: dict[str, MineState],
    deltaTime: float,
    players: dict[str, Any],
) -> dict[str, MineState]:
    updated: dict[str, MineState] = {}

    for id, mine in mines.items():
        newMine = replace(mine)

        if not newMine.armed:
            newMine.armTimer = (newMine.armTimer if newMine.armTimer is not None else 0) + deltaTime * 1000
            if newMine.armTimer >= (newMine.armTime if newMine.armTime is not None else 2000):
                newMine.armed = True

        if newMine.armed:
            for player in players.values():
                if player.id == newMine.ownerId:
                    continue
                if player.team == newMine.team:
                    continue
                dx = player.position.x - newMine.position.x
                dy = player.position.y - newMine.position.y
                dz = player.position.z - newMine.position.z
                dist = (dx * dx + dy * dy + dz * dz) ** 0.5
                if dist <= newMine.triggerRadius:
                    newMine.triggered = True
                    newMine.targetId = player.id
                    break

        updated[id] = newMine

    return updated


def updateTraps(
    traps: dict[str, TrapState],
    deltaTime: float,
    players: dict[str, Any],
) -> dict[str, TrapState]:
    updated: dict[str, TrapState] = {}

    for id, trap in traps.items():
        newTrap = replace(trap)

        if not newTrap.armed:
            newTrap.armTimer = (newTrap.armTimer if newTrap.armTimer is not None else 0) + deltaTime * 1000
            if newTrap.armTimer >= (newTrap.armTime if newTrap.armTime is not None else 1000):
                newTrap.armed = True

        if newTrap.armed:
            for player in players.values():
                if player.id == newTrap.ownerId:
                    continue
                if player.team == newTrap.team:
                    continue
                dx = player.position.x - newTrap.position.x
                dy = player.position.y - newTrap.position.y
                dz = player.position.z - newTrap.position.z
                dist = (dx * dx + dy * dy + dz * dz) ** 0.5

                triggered = False
                if newTrap.type == "tripwire" and dist <= (newTrap.tripwireLength if newTrap.tripwireLength is not None else 4):
                    triggered = True
                elif newTrap.type == "pressure" and dist <= (newTrap.pressureRadius if newTrap.pressureRadius is not None else 1.5):
                    triggered = True

                if triggered:
                    newTrap.triggered = True
                    newTrap.targetId = player.id
                    break

        updated[id] = newTrap

    return updated


# ---------------------------------------------------------------- bind effects


def calculateBindEffect(
    weapon: WeaponConfig,
    target: Any,
    hitLocation: HitLocation,
    *,
    random: Any,
) -> dict[str, Any]:
    bindData = BIND_TYPES[weapon.bindType]
    bindLevel = bindData.escapeDifficulty

    if hitLocation == "head":
        bindLevel *= 1.5
    elif hitLocation == "torso":
        bindLevel *= 1.0
    elif hitLocation == "arms":
        bindLevel *= 0.8
    elif hitLocation == "legs":
        bindLevel *= 0.7

    armor: ArmorConfig | None = target.loadout.armor
    armorResistance = armor.bindResistance if armor is not None else 0
    bindLevel *= 1 - armorResistance

    poseName = "hogtie" if bindLevel > 70 else "hands_back" if bindLevel > 50 else "hands_front"
    pose = next((p for p in BIND_POSES if p.id == poseName), None)
    gag = bindLevel > 60 and _as_fn(random)() < 0.5
    blindfold = bindLevel > 80 and _as_fn(random)() < 0.3

    return {
        "bindLevel": min(100, round(bindLevel)),
        "pose": pose,
        "gag": gag,
        "blindfold": blindfold,
    }


def canEscapeBind(player: Any, bindType: BindType, timeBound: float) -> dict[str, Any]:
    bindData = BIND_TYPES[bindType]
    baseEscapeChance = 100 - bindData.escapeDifficulty
    staminaFactor = player.stamina / player.maxStamina
    timeFactor = min(1, timeBound / bindData.duration)

    progress = (baseEscapeChance * staminaFactor * timeFactor) / 100

    return {"canEscape": progress >= 1, "progress": min(1, progress)}


def processBindStruggle(player: Any, deltaTime: float) -> Any:
    if not player.isBound:
        return player

    bindData = BIND_TYPES[player.bindType]
    # Consume the stamina for this struggle frame first, so the last frame is
    # computed with the stamina that is actually left.
    newStamina = max(0, player.stamina - deltaTime * 5)
    staminaFactor = newStamina / player.maxStamina if player.maxStamina > 0 else 0
    escapeRate = ((100 - bindData.escapeDifficulty) / 100) * staminaFactor
    newBindLevel = max(0, player.bindLevel - escapeRate * deltaTime * 10)
    # Struggling is free of the bind only once it is fully worn down; the frame
    # where that happens returns the player to an unbound state.
    if newBindLevel <= 0:
        return dataclasses.replace(player, bindLevel=0, isBound=False, stamina=newStamina)
    return dataclasses.replace(player, bindLevel=newBindLevel, isBound=True, stamina=newStamina)


def processHit(
    target: Any,
    _projectile: ProjectileState,
    hitLocation: HitLocation,
    weapon: WeaponConfig,
    *,
    random: Any,
) -> Any:
    bindEffect = calculateBindEffect(weapon, target, hitLocation, random=random)

    newBindLevel = min(100, target.bindLevel + bindEffect["bindLevel"])

    result = dataclasses.replace(
        target,
        isBound=newBindLevel > 10,
        bindLevel=newBindLevel,
        bindType=weapon.bindType,
        pose=bindEffect["pose"] if bindEffect["pose"] is not None else target.pose,
        health=max(0, target.health - weapon.damage * 0.1),
        stamina=max(0, target.stamina - bindEffect["bindLevel"] * 0.5),
    )
    if bindEffect["gag"]:
        result.gagType = list(GAG_TYPES.keys())[int(_as_fn(random)() * len(GAG_TYPES)) % len(GAG_TYPES)]
    if bindEffect["blindfold"]:
        result.blindfoldType = list(BLINDFOLD_TYPES.keys())[
            int(_as_fn(random)() * len(BLINDFOLD_TYPES)) % len(BLINDFOLD_TYPES)
        ]
    return result


def processExplosion(
    target: Any,
    explosion: dict[str, Any],
    _hitLocation: HitLocation,
) -> Any:
    dx = target.position.x - explosion["position"].x
    dy = target.position.y - explosion["position"].y
    dz = target.position.z - explosion["position"].z
    dist = (dx * dx + dy * dy + dz * dz) ** 0.5

    if dist > explosion["radius"]:
        return target

    falloff = 1 - dist / explosion["radius"]
    bindData = BIND_TYPES[explosion["bindType"]]
    bindLevel = bindData.escapeDifficulty * falloff

    newTarget = dataclasses.replace(
        target,
        isBound=bindLevel > 10,
        bindLevel=min(100, target.bindLevel + bindLevel),
        bindType=explosion["bindType"],
        health=max(0, target.health - explosion["damage"] * falloff * 0.1),
    )

    if explosion.get("empDuration") and newTarget.loadout.armor:
        # empDuration would be handled by game logic; TS keeps the armor as-is.
        pass

    return newTarget
