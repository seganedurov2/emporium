"""Fresh tests for pleasure house upgrades (no TS test existed)."""

from __future__ import annotations

from emporium_core.engines.pleasure_house import (
    PLEASURE_HOUSE_UPGRADE_IDS,
    PLEASURE_HOUSE_UPGRADES,
    pleasure_house_exhaustion_bump,
    pleasure_house_revenue_multiplier,
)


def test_ids_match_record() -> None:
    assert sorted(PLEASURE_HOUSE_UPGRADES.keys()) == sorted(PLEASURE_HOUSE_UPGRADE_IDS)
    assert len(PLEASURE_HOUSE_UPGRADE_IDS) == 4


def test_all_have_four_levels() -> None:
    for upg in PLEASURE_HOUSE_UPGRADES.values():
        assert upg.max_level == 3
        assert len(upg.costs) == 4
        assert upg.costs[0] == 0
        assert len(upg.effect_descriptions) == 4


def test_revenue_multiplier_base() -> None:
    assert pleasure_house_revenue_multiplier({}) == 1


def test_revenue_multiplier_scales() -> None:
    assert pleasure_house_revenue_multiplier({"bdsm_services": 3}) == 1 + 0.15 * 3
    assert pleasure_house_revenue_multiplier({"fetish_services": 2, "alcohol_service": 1}) == 1 + 0.10 * 2 + 0.08


def test_exhaustion_bump_min_one() -> None:
    assert pleasure_house_exhaustion_bump({}, 1) == 1


def test_exhaustion_bump_alcohol_penalty() -> None:
    assert pleasure_house_exhaustion_bump({"alcohol_service": 1}, 1) == 3