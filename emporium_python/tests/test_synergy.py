"""Fresh tests for synergy engine (no TS test existed)."""

from __future__ import annotations

from emporium_core.engines.synergy import calculate_venue_synergies
from emporium_core.game_types import Character


def test_empty() -> None:
    r = calculate_venue_synergies([])
    assert r.active_synergies == []
    assert r.total_revenue_multiplier == 1.0
    assert r.total_efficiency_multiplier == 1.0


def test_professional_synergy() -> None:
    chars = [
        Character(id="1", managerialRole="administrator", skill=90),
        Character(id="2", skill=85),
        Character(id="3", skill=80),
    ]
    r = calculate_venue_synergies(chars)
    ids = {s.id for s in r.active_synergies}
    assert "prof_synergy" in ids
    assert abs(r.total_revenue_multiplier - 1.15) < 1e-9


def test_charisma_intelligence() -> None:
    chars = [Character(id="1", charisma=75, intelligence=80)]
    r = calculate_venue_synergies(chars)
    assert "intel_char_synergy" in {s.id for s in r.active_synergies}


def test_diversity() -> None:
    chars = [Character(id="1", region="a"), Character(id="2", region="b"), Character(id="3", region="c")]
    r = calculate_venue_synergies(chars)
    assert "diversity_synergy" in {s.id for s in r.active_synergies}


def test_loyalty_efficiency() -> None:
    chars = [Character(id="1", loyalty=90), Character(id="2", loyalty=90)]
    r = calculate_venue_synergies(chars)
    assert "loyalty_synergy" in {s.id for s in r.active_synergies}
    assert abs(r.total_efficiency_multiplier - 1.10) < 1e-9