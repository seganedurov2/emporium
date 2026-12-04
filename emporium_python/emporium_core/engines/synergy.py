"""Venue synergy calculation — port of ``src/synergyEngine.ts``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from emporium_core.game_types import Character

SynergyType = Literal["revenue", "efficiency"]


@dataclass(frozen=True, slots=True)
class SynergyBonus:
    id: str
    name: str
    description: str
    multiplier: float
    type: SynergyType


@dataclass(frozen=True, slots=True)
class SynergyResult:
    active_synergies: list[SynergyBonus]
    total_revenue_multiplier: float
    total_efficiency_multiplier: float


def calculate_venue_synergies(characters: list[Character]) -> SynergyResult:
    active: list[SynergyBonus] = []
    revenue_mult = 1.0
    efficiency_mult = 1.0

    if not characters:
        return SynergyResult(active, revenue_mult, efficiency_mult)

    has_admin = any(c.managerialRole == "administrator" for c in characters)
    high_skill_count = sum(1 for c in characters if c.skill >= 80)
    if has_admin and high_skill_count >= 2:
        bonus = SynergyBonus("prof_synergy", "Professional Management", "An administrator leading high-skill operatives increases efficiency.", 1.15, "revenue")
        active.append(bonus)
        revenue_mult *= bonus.multiplier

    high_charisma = any((c.charisma or 0) >= 70 for c in characters)
    high_intelligence = any((c.intelligence or 0) >= 70 for c in characters)
    if high_charisma and high_intelligence:
        bonus = SynergyBonus("intel_char_synergy", "Perfect Balance", "A mix of raw intelligence and high charisma attracts premium clients.", 1.10, "revenue")
        active.append(bonus)
        revenue_mult *= bonus.multiplier

    unique_regions = len({c.region for c in characters})
    if unique_regions >= 3:
        bonus = SynergyBonus("diversity_synergy", "Global Appeal", "Diverse origins attract a wider range of international clientele.", 1.05, "revenue")
        active.append(bonus)
        revenue_mult *= bonus.multiplier

    avg_loyalty = sum(c.loyalty for c in characters) / len(characters)
    if avg_loyalty >= 85:
        bonus = SynergyBonus("loyalty_synergy", "Unshakable Trust", "High team loyalty reduces operational friction.", 1.10, "efficiency")
        active.append(bonus)
        efficiency_mult *= bonus.multiplier

    return SynergyResult(active, revenue_mult, efficiency_mult)