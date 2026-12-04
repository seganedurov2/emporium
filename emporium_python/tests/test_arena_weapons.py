"""Parity tests for ``emporium_core.arena.weapons`` (port of ``src/shooter/weapons.ts``).

Mirrors ``src/shooter/weapons.test.ts`` semantics; randomness is injected.
"""
from __future__ import annotations

from emporium_core.arena import weapons as w
from emporium_core.arena.types import (
    ArmorConfig,
    Loadout,
    PlayerState,
    ProjectileState,
    Quaternion,
    Vector3,
    WeaponConfig,
)
from emporium_core.rng import create_seeded_random


def _player(bindType: str | None = None, armor: ArmorConfig | None = None) -> PlayerState:
    return PlayerState(
        id="p1",
        name="P1",
        team="alpha",
        position=Vector3(0, 0, 0),
        rotation=Quaternion(),
        velocity=Vector3(),
        health=100,
        maxHealth=100,
        isBound=False,
        bindLevel=0,
        bindType=bindType,
        gagType=None,
        blindfoldType=None,
        pose=None,
        stamina=100,
        maxStamina=100,
        isGrounded=True,
        isRagdoll=False,
        loadout=Loadout(armor=armor),
    )


def _weapon(**over: object) -> WeaponConfig:
    base = w.getWeaponConfig("binder_ar_standard")
    assert base is not None
    return base if not over else WeaponConfig(**{**base.__dict__, **over})  # type: ignore[arg-type]


# ---------------------------------------------------------------- tables


def test_bind_types_table() -> None:
    assert w.BIND_TYPES["cuffs"].escapeDifficulty == 60
    assert w.BIND_TYPES["gravity_field"].duration == 60
    assert len(w.BIND_TYPES) == 9


def test_gag_and_blindfold_tables() -> None:
    assert w.GAG_TYPES["muzzle"].silenceLevel == 0.95
    assert len(w.GAG_TYPES) == 7
    assert w.BLINDFOLD_TYPES["high_tech_visor"].holoDisplay is True
    assert len(w.BLINDFOLD_TYPES) == 4


def test_bind_poses() -> None:
    ids = {p.id for p in w.BIND_POSES}
    assert "hogtie" in ids and "spread_eagle" in ids
    spread = next(p for p in w.BIND_POSES if p.id == "spread_eagle")
    assert spread.restrictionLevel == 90 and spread.furnitureRequired == "bed"


def test_weapon_database() -> None:
    assert len(w.WEAPON_DATABASE) == 17
    rifle = w.getWeaponConfig("binder_ar_standard")
    assert rifle is not None
    assert rifle.damage == 25 and rifle.magazineSize == 30
    burst = w.getWeaponConfig("binder_ar_burst")
    assert burst is not None and burst.burstCount == 3 and burst.burstDelay == 0.06
    assert w.getWeaponConfig("nonexistent") is None


def test_attachment_database() -> None:
    assert len(w.ATTACHMENT_DATABASE) == 18
    scoped = w.getAttachmentsForWeapon("binder_ar_precision")
    ids = {a.id for a in scoped}
    assert "scope_4x" in ids and "mag_drum" in ids


# ---------------------------------------------------------------- state machine


def test_default_weapon_state() -> None:
    s = w.createDefaultWeaponState()
    assert s.currentSlot == "primary"
    assert s.ammo == {"primary": 30, "secondary": 15, "grenade": 2, "mine": 2, "trap": 2, "melee": 1}
    assert not s.isReloading and not s.isADS


def test_update_weapon_state_ads_and_reload() -> None:
    s = w.createDefaultWeaponState()
    for _ in range(10):
        s = w.updateWeaponState(s, 0.1, {"ads": True, "isCooking": False})
    assert s.isADS is True and s.adsProgress == 1.0

    s2 = w.createDefaultWeaponState()
    s2.isReloading = True
    s2.reloadTimer = 0.5
    s3 = w.updateWeaponState(s2, 1.0, {"ads": False, "isCooking": False})
    assert s3.isReloading is False
    assert s3.ammo["primary"] == 30


def test_can_fire() -> None:
    s = w.createDefaultWeaponState()
    assert w.canFire(s) is True
    s.isReloading = True
    assert w.canFire(s) is False
    s.isReloading = False
    s.fireTimer = 1
    assert w.canFire(s) is False
    s.fireTimer = 0
    s.ammo["primary"] = 0
    assert w.canFire(s) is False


# ---------------------------------------------------------------- firing


def test_fire_rifle_produces_projectile() -> None:
    s = w.createDefaultWeaponState()
    weapon = w.getWeaponConfig("binder_ar_standard")
    assert weapon is not None
    projectiles, ns, recoil = w.fireWeapon(
        s, weapon, Vector3(), Vector3(0, 0, 1), 0.02,
        random=create_seeded_random(42), now_ms=1000,
    )
    assert len(projectiles) == 1
    p = projectiles[0]
    assert isinstance(p, ProjectileState)
    assert p.ownerId == "owner" and p.weaponId == "binder_ar_standard"
    assert p.velocity.z == 120
    assert ns.ammo["primary"] == 29
    assert abs(ns.fireTimer - 60 / 600) < 1e-9
    assert recoil.x is not None  # random-driven but well-formed


def test_fire_burst_sets_bursting() -> None:
    s = w.createDefaultWeaponState()
    weapon = w.getWeaponConfig("binder_ar_burst")
    assert weapon is not None
    _, ns, _ = w.fireWeapon(
        s, weapon, Vector3(), Vector3(0, 0, 1), 0,
        random=create_seeded_random(1), now_ms=0,
    )
    assert ns.isBursting is True and ns.burstCounter == 2


def test_fire_shotgun_pellets() -> None:
    s = w.createDefaultWeaponState()
    weapon = w.getWeaponConfig("binder_shotgun")
    assert weapon is not None
    projectiles, ns, _ = w.fireWeapon(
        s, weapon, Vector3(), Vector3(0, 0, 1), 0.15,
        random=create_seeded_random(7), now_ms=0,
    )
    assert len(projectiles) == 12
    # TS: one ammo per trigger pull, not per pellet
    assert ns.ammo["primary"] == 29


def test_fire_grenade_creates_grenade() -> None:
    s = w.createDefaultWeaponState()
    weapon = w.getWeaponConfig("binder_grenade_standard")
    assert weapon is not None
    projectiles, _, _ = w.fireWeapon(
        s, weapon, Vector3(), Vector3(0, 0, 1), 0,
        random=create_seeded_random(3), now_ms=0,
    )
    from emporium_core.arena.types import GrenadeState

    g = projectiles[0]
    assert isinstance(g, GrenadeState)
    assert g.fuseTime == 3000 and g.blastRadius == 4
    assert g.velocity.y == 5  # direction*speed + 5


def test_fire_mine_and_trap() -> None:
    s = w.createDefaultWeaponState()
    mine_w = w.getWeaponConfig("binder_mine_standard")
    assert mine_w is not None
    mine_proj, _, _ = w.fireWeapon(
        s, mine_w, Vector3(), Vector3(), 0, random=create_seeded_random(1), now_ms=0
    )
    from emporium_core.arena.types import MineState

    assert isinstance(mine_proj[0], MineState)
    assert mine_proj[0].armed is False

    trap_w = w.getWeaponConfig("binder_trap_tripwire")
    assert trap_w is not None
    trap_proj, _, _ = w.fireWeapon(
        s, trap_w, Vector3(), Vector3(), 0, random=create_seeded_random(1), now_ms=0
    )
    from emporium_core.arena.types import TrapState

    assert isinstance(trap_proj[0], TrapState)
    assert trap_proj[0].tripwireLength == 4


# ---------------------------------------------------------------- projectile sim


class _FakeWorld:
    def castRay(self, origin: Vector3, direction: Vector3, maxToi: float) -> tuple[float, Vector3] | None:
        if origin.y <= 0:
            return (0.01, Vector3(0, 1, 0))
        return None


def test_update_projectiles_gravity_and_hit() -> None:
    from emporium_core.rng import create_seeded_random as csr

    weapon = w.getWeaponConfig("binder_ar_standard")
    assert weapon is not None
    proj = w.createProjectile(
        "o", weapon, Vector3(0, 0, 0), Vector3(0, 0, 1), random=csr(1), now_ms=0
    )
    updated = w.updateProjectiles({"a": proj}, 0.1, None)
    up = updated["a"]
    assert up.lifeTime is not None and up.lifeTime < proj.lifeTime
    # gravity applied
    assert up.velocity.y == -9.81 * 0.1
    assert up.hit is None  # no world -> no hit

    proj2 = w.createProjectile(
        "o", weapon, Vector3(0, 0, 0), Vector3(0, 0, 1), random=csr(1), now_ms=0
    )
    proj2.position = Vector3(0, 0, 0)
    updated2 = w.updateProjectiles({"a": proj2}, 0.1, _FakeWorld())
    assert updated2["a"].hit is True
    assert updated2["a"].hitNormal == Vector3(0, 1, 0)


def test_update_grenades_explode() -> None:
    from emporium_core.rng import create_seeded_random as csr

    weapon = w.getWeaponConfig("binder_grenade_standard")
    assert weapon is not None
    g = w.createGrenade("o", weapon, Vector3(), Vector3(0, 0, 1), random=csr(1), now_ms=0)
    assert g.fuseTime == 3000
    updated = w.updateGrenades({"g": g}, 4.0, None)
    assert updated["g"].exploded is True

    g2 = w.createGrenade("o", weapon, Vector3(), Vector3(0, 0, 1), random=csr(1), now_ms=0)
    updated2 = w.updateGrenades({"g": g2}, 0.5, None)
    ng = updated2["g"]
    assert ng.exploded is None
    assert ng.fuseTime == 2500


def _make_player(pid: str, team: str, x: float) -> PlayerState:
    p = _player()
    p.id = pid
    p.team = team  # type: ignore[assignment]
    p.position = Vector3(x, 0, 0)
    return p


def test_update_mines_arming_and_trigger() -> None:
    weapon = w.getWeaponConfig("binder_mine_standard")
    assert weapon is not None
    mine = w.createMine(
        "owner", "alpha", weapon, Vector3(0, 0, 0), now_ms=0, random=create_seeded_random(1)
    )
    assert mine.armed is False
    # armTime=2000ms -> not armed after 1s
    step1 = w.updateMines({"m": mine}, 1.0, {})
    assert step1["m"].armed is False
    step2 = w.updateMines({"m": step1["m"]}, 1.0, {})
    assert step2["m"].armed is True
    # enemy player within trigger radius triggers
    enemy = _make_player("e1", "bravo", 1.0)
    triggered = w.updateMines({"m": step2["m"]}, 0.1, {"e1": enemy})
    assert triggered["m"].triggered is True and triggered["m"].targetId == "e1"
    # same team / owner never triggers
    friend = _make_player("f1", "alpha", 1.0)
    owner = _make_player("owner", "bravo", 1.0)
    safe = w.updateMines({"m": step2["m"]}, 0.1, {"f1": friend, "owner": owner})
    assert safe["m"].triggered is not True


def test_update_traps_types() -> None:
    trip = w.getWeaponConfig("binder_trap_tripwire")
    pres = w.getWeaponConfig("binder_trap_pressure")
    assert trip is not None and pres is not None
    t1 = w.createTrap("owner", "alpha", trip, Vector3(), "tripwire", now_ms=0, random=create_seeded_random(1))
    t2 = w.createTrap("owner", "alpha", pres, Vector3(), "pressure", now_ms=0, random=create_seeded_random(1))
    armed1 = w.updateTraps({"t": t1}, 1.0, {})  # armTime 1000ms
    armed2 = w.updateTraps({"t": t2}, 2.0, {})  # armTime 1500ms
    assert armed1["t"].armed is True
    assert armed2["t"].armed is True

    far = _make_player("e1", "bravo", 10.0)
    near = _make_player("e2", "bravo", 0.5)
    hit1 = w.updateTraps({"t": armed1["t"]}, 0.1, {"e1": far, "e2": near})
    assert hit1["t"].triggered is True and hit1["t"].targetId == "e2"

    near3 = _make_player("e3", "bravo", 0.5)
    hit2 = w.updateTraps({"t": armed2["t"]}, 0.1, {"e3": near3})
    assert hit2["t"].triggered is True


# ---------------------------------------------------------------- bind effects


def test_calculate_bind_effect_hit_locations() -> None:
    weapon = w.getWeaponConfig("binder_pistol_heavy")  # cuffs, escapeDifficulty 60
    assert weapon is not None
    p = _player()
    head = w.calculateBindEffect(weapon, p, "head", random=create_seeded_random(1))
    legs = w.calculateBindEffect(weapon, p, "legs", random=create_seeded_random(1))
    assert head["bindLevel"] == 90  # 60 * 1.5
    assert legs["bindLevel"] == 42  # 60 * 0.7 -> round
    assert head["pose"] is not None and head["pose"].id == "hogtie"  # >70
    assert legs["pose"].id == "hands_front"  # <=50


def test_calculate_bind_effect_armor_resistance() -> None:
    weapon = w.getWeaponConfig("binder_pistol_heavy")
    assert weapon is not None
    armored = _player(armor=ArmorConfig("a1", "Light", 0.5, 0.1, 2))
    out = w.calculateBindEffect(weapon, armored, "torso", random=create_seeded_random(1))
    assert out["bindLevel"] == 30  # 60 * (1-0.5)


def test_process_hit() -> None:
    weapon = w.getWeaponConfig("binder_pistol_heavy")
    assert weapon is not None
    target = _player()
    rng = create_seeded_random(9)
    result = w.processHit(target, None, "head", weapon, random=rng)  # type: ignore[arg-type]
    assert result.isBound is True
    assert result.bindLevel == 90
    assert result.bindType == "cuffs"
    assert result.health == 100 - 45 * 0.1
    assert result.stamina == 100 - 90 * 0.5


def test_can_escape_bind() -> None:
    p = _player()
    p.stamina = 50
    out = w.canEscapeBind(p, "tape", 90)  # escapeDifficulty 40, duration 90
    # (100-40)*0.5*1 / 100 = 0.3
    assert out["progress"] == 0.3 and out["canEscape"] is False
    full = w.canEscapeBind(_player(), "tape", 90)
    # (100-40)*1*1 / 100 = 0.6 -> not enough yet (needs stamina and full duration)
    assert full["progress"] == 0.6 and full["canEscape"] is False


def test_process_bind_struggle() -> None:
    p = _player(bindType="tape")
    p.isBound = True
    p.bindLevel = 10
    p.stamina = 100
    out = w.processBindStruggle(p, 10.0)
    # stamina consumed: 100 - 50 = 50; rate = (60/100)*0.5 = 0.3; level - 0.3*10*10 = 10-30 -> 0
    assert out.isBound is False and out.bindLevel == 0
    assert out.stamina == 50

    p2 = _player(bindType="cuffs")
    p2.isBound = True
    p2.bindLevel = 100
    out2 = w.processBindStruggle(p2, 1.0)
    assert out2.isBound is True and out2.bindLevel < 100


def test_process_explosion() -> None:
    target = _player()
    explosion = {
        "position": Vector3(0, 0, 0),
        "radius": 5,
        "bindType": "foam",
        "damage": 10,
    }
    near = w.processExplosion(target, explosion, "torso")
    assert near.isBound is True  # foam difficulty 55
    assert near.bindLevel == 55
    assert near.health == 100 - 10 * 0.1

    far_target = _player()
    far_target.position = Vector3(10, 0, 0)
    untouched = w.processExplosion(far_target, explosion, "torso")
    assert untouched is far_target
