"""Parity tests for ``emporium_core.arena.types`` (port of ``src/shooter/types.ts``)."""
from __future__ import annotations


from emporium_core.arena import types as t


def test_literal_domains_match_ts() -> None:
    """Read the Literal domains through the module's TypeAlias annotations."""
    import typing

    expected = {
        "TeamId": ("alpha", "bravo", "charlie", "delta", "spectator"),
        "MatchMode": (
            "team_deathmatch", "battle_royale", "capture_flag", "control_points",
            "hostage_rescue", "one_vs_all", "custom",
        ),
        "WeaponCategory": (
            "binding_rifle", "binding_pistol", "binding_grenade",
            "binding_mine", "binding_trap", "melee_binder",
        ),
        "BindType": (
            "rope_classic", "rope_tech", "tape", "cuffs", "straps",
            "chain", "net", "foam", "gravity_field",
        ),
        "GagType": (
            "ball_gag", "bit_gag", "ring_gag", "panel_gag",
            "muzzle", "tape_gag", "high_tech_muzzle",
        ),
        "BlindfoldType": ("cloth", "leather", "padded", "high_tech_visor"),
    }
    for name, values in expected.items():
        ann = getattr(t, name)
        assert typing.get_args(ann) == values, name


def test_player_state_defaults() -> None:
    p = t.PlayerState(
        id="p1",
        name="Player 1",
        team="alpha",
        position=t.Vector3(0, 0, 0),
        rotation=t.Quaternion(),
        velocity=t.Vector3(),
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
    assert p.score == 0 and p.kills == 0 and p.assists == 0
    assert p.loadout.consumables == []
    assert p.binds is None and p.isBot is None


def test_match_state_maps() -> None:
    m = t.MatchState(
        id="m1",
        settings=t.MatchSettings(
            mode="team_deathmatch",
            mapId="map1",
            maxPlayers=8,
            teamCount=2,
            timeLimit=300,
            scoreLimit=50,
            respawnTime=5,
            friendlyFire=False,
            weaponsAllowed=[],
            mutators=[],
        ),
        phase="waiting",
        timeRemaining=300,
    )
    assert m.players == {} and m.spectators == []
    assert m.winner is None and m.startedAt is None


def test_grenade_extends_projectile() -> None:
    g = t.GrenadeState(
        id="g1",
        ownerId="o",
        weaponId="w",
        position=t.Vector3(),
        velocity=t.Vector3(),
        spawnTime=0,
        bindType="foam",
        damage=10,
        fuseTime=3000,
        blastRadius=4,
    )
    assert isinstance(g, t.ProjectileState)
    assert g.exploded is None
