"""Fresh tests for strip club upgrades (no TS test existed)."""

from __future__ import annotations

from emporium_core.engines.strip_club import (
    STRIP_CLUB_UPGRADE_IDS,
    STRIP_CLUB_UPGRADES,
    strip_club_exhaustion_bump,
    strip_club_revenue_multiplier,
)


def test_ids_match_record() -> None:
    assert sorted(STRIP_CLUB_UPGRADES.keys()) == sorted(STRIP_CLUB_UPGRADE_IDS)
    assert len(STRIP_CLUB_UPGRADE_IDS) == 5


def test_all_have_four_levels() -> None:
    for upg in STRIP_CLUB_UPGRADES.values():
        assert upg.max_level == 3
        assert len(upg.costs) == 4
        assert upg.costs[0] == 0
        assert len(upg.effect_descriptions) == 4


def test_revenue_multiplier_base() -> None:
    assert strip_club_revenue_multiplier({}) == 1


def test_revenue_multiplier_scales() -> None:
    assert strip_club_revenue_multiplier({"client_capacity": 3}) == 1 + 0.10 * 3
    assert strip_club_revenue_multiplier({"dancer_capacity": 2, "vip_zones": 1}) == 1 + 0.12 * 2 + 0.15


def test_exhaustion_bump_min_one() -> None:
    assert strip_club_exhaustion_bump({}, 1) == 1
    assert strip_club_exhaustion_bump({"interior_music": 3}, 1) == 1


def test_exhaustion_bump_alcohol_penalty() -> None:
    # base 1, interior reduces to max(1, round(1*0.9))=1, +2*1 alcohol = 3
    assert strip_club_exhaustion_bump({"food_alcohol": 1}, 1) == 3