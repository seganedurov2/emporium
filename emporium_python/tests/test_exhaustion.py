"""Parity port of src/exhaustionEngine.test.ts."""

from __future__ import annotations

from emporium_core.engines.exhaustion import EXHAUSTION_UPGRADES, weekly_health_wear


def test_unassigned_heals() -> None:
    assert weekly_health_wear("unassigned", 0) <= 0
    assert weekly_health_wear("unassigned", 100) == -2
    assert weekly_health_wear("unassigned", 50) == -2
    assert weekly_health_wear("unassigned", 25) == -1


def test_trade_cost() -> None:
    assert weekly_health_wear("trade", 0) == 1
    assert weekly_health_wear("trade", 24) == 1
    assert weekly_health_wear("trade", 25) == 2
    assert weekly_health_wear("trade", 50) == 3
    assert weekly_health_wear("trade", 100) == 5


def test_non_trade_cost() -> None:
    assert weekly_health_wear("pleasure_house", 0) == 2
    assert weekly_health_wear("pleasure_house", 24) == 2
    assert weekly_health_wear("pleasure_house", 25) == 3
    assert weekly_health_wear("pleasure_house", 100) == 6


def test_clamps_exhaustion() -> None:
    assert weekly_health_wear("trade", -10) == 1
    assert weekly_health_wear("trade", 200) == 5


def test_upgrade_tiers() -> None:
    for upg in EXHAUSTION_UPGRADES.values():
        assert upg.level == 0
        assert upg.max_level >= 1
        assert len(upg.costs) == 4
        assert upg.costs[0] == 0
        assert len(upg.effect_descriptions) == 4
        assert all(c >= 0 for c in upg.costs)


def test_pleasure_house_costs() -> None:
    upg = EXHAUSTION_UPGRADES["pleasure_house"]
    assert upg.costs == [0, 20000, 50000, 100000]
    assert upg.costs == sorted(upg.costs)


def test_strip_club_costs() -> None:
    assert EXHAUSTION_UPGRADES["strip_club"].costs == [0, 25000, 60000, 120000]


def test_beauty_salon_costs() -> None:
    assert EXHAUSTION_UPGRADES["beauty_salon"].costs == [0, 15000, 40000, 90000]