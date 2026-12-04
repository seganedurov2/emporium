"""Parity port of src/beautySalonEngine.test.ts."""

from __future__ import annotations

from emporium_core.engines.beauty_salon import MANAGER_TRAITS, SALON_LEVELS, TREATMENTS

_CATEGORIES = {"hair_color", "hair_length", "hairstyle", "facial_hair", "body_hair", "tanning", "skin"}


def test_treatments_fields() -> None:
    for t in TREATMENTS:
        assert isinstance(t.id, str) and len(t.id) > 0
        assert t.category in _CATEGORIES
        assert t.base_cost > 0
        assert t.time_hours > 0
        assert t.supplies_consumed > 0
        assert isinstance(t.description, str) and len(t.description) > 0


def test_treatments_known() -> None:
    by_id = {t.id: t for t in TREATMENTS}
    assert by_id["t_hairstyle"].category == "hairstyle"
    assert by_id["t_skin_condition"].category == "skin"
    assert by_id["t_tanning"].category == "tanning"
    assert by_id["t_hair_color"].base_cost == 150
    assert by_id["t_hair_length"].time_hours == 3
    assert by_id["t_body_hair"].supplies_consumed == 4


def test_treatments_unique_ids() -> None:
    ids = [t.id for t in TREATMENTS]
    assert len(set(ids)) == len(ids)


def test_manager_traits_fields() -> None:
    for m in MANAGER_TRAITS:
        assert isinstance(m.id, str) and len(m.id) > 0
        assert isinstance(m.name, str)
        assert m.cost_modifier > 0


def test_manager_traits_known() -> None:
    by_id = {m.id: m for m in MANAGER_TRAITS}
    assert by_id["mt_master_stylist"].tip_bonus == 0.25
    assert by_id["mt_efficient_supply"].cost_modifier == 0.8
    assert by_id["mt_high_capacity"].capacity_bonus == 2
    assert by_id["mt_charisma"].client_bonus == 0.3


def test_manager_traits_unique_ids() -> None:
    ids = [m.id for m in MANAGER_TRAITS]
    assert len(set(ids)) == len(ids)


def test_salon_levels_ascending() -> None:
    assert len(SALON_LEVELS) == 4
    for i in range(1, len(SALON_LEVELS)):
        assert SALON_LEVELS[i].level == SALON_LEVELS[i - 1].level + 1
        assert SALON_LEVELS[i].workstations > SALON_LEVELS[i - 1].workstations
        assert SALON_LEVELS[i].upgrade_cost > SALON_LEVELS[i - 1].upgrade_cost
        assert SALON_LEVELS[i].supply_capacity > SALON_LEVELS[i - 1].supply_capacity


def test_salon_level1_starter() -> None:
    l1 = SALON_LEVELS[0]
    assert l1.level == 1
    assert l1.upgrade_cost == 0
    assert l1.workstations == 2
    assert "Бутик" in l1.name


def test_salon_level4_imperial() -> None:
    l4 = SALON_LEVELS[3]
    assert l4.level == 4
    assert l4.workstations == 15
    assert l4.upgrade_cost == 200000
    assert "Имперский" in l4.name