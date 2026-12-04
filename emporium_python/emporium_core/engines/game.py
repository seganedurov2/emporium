"""Game aggregator — port of ``src/gameEngine.ts``.

Re-exports the shared game types and character factory, and adds the Global
Marketplace pool refresh plus the attractiveness appraisal that the TS engine
keeps alongside the character generator.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from emporium_core.character_factory import (
    REGION_CITIES,
    REGION_COUNTRIES,
    REGIONS,
    ROLES,
    Region,
    SlaveCharacterParams,
    generateCharacter,
    generateSlaveCharacter,
    pickAge,
    pickCity,
    pickCountry,
)
from emporium_core.game_types import (
    CampaignState,
    Caravan,
    Character,
    Dependent,
    PregnancyState,
    WeeklyFinanceReport,
)

RandomFn = Callable[[], float]

MARKET_POOL_MIN_SIZE = 1
MARKET_POOL_MAX_SIZE = 10
MARKET_POOL_SIZE = MARKET_POOL_MAX_SIZE

__all__ = [
    "REGION_CITIES", "REGION_COUNTRIES", "REGIONS",
    "ROLES", "Region", "SlaveCharacterParams", "generateCharacter",
    "generateSlaveCharacter", "pickAge", "pickCity", "pickCountry",
    "CampaignState", "Caravan", "Character", "Dependent",
    "PregnancyState", "WeeklyFinanceReport",
    "MARKET_POOL_MIN_SIZE", "MARKET_POOL_MAX_SIZE", "MARKET_POOL_SIZE",
    "refreshMarketPool", "calculateAttractiveness",
]


def refreshMarketPool(  # noqa: N802
    pool: list[Character],
    reservedCharacterIds: list[str] | None = None,  # noqa: N803
    random: RandomFn | None = None,  # noqa: A002
) -> list[Character]:
    import random as _random

    rng: RandomFn = random or _random.random
    reserved = reservedCharacterIds or []
    preserved = [c for c in pool if not c.acquired and c.id in reserved][:MARKET_POOL_SIZE]
    replacement_count = MARKET_POOL_SIZE - len(preserved)
    used_images = {c.image or c.id for c in preserved}
    replacements: list[Character] = []
    guard = 0
    while len(replacements) < replacement_count and guard < 60:
        guard += 1
        if pool:
            source_region = pool[math.floor(rng() * len(pool))].region
        else:
            source_region = REGIONS[math.floor(rng() * len(REGIONS))].id
        fresh = generateCharacter(source_region, None, rng)
        key = fresh.image or fresh.id
        if key in used_images:
            continue
        used_images.add(key)
        replacements.append(fresh)
    return [*preserved, *replacements]


def calculateAttractiveness(char: Character) -> int:  # noqa: N802
    score = 50.0
    score += (15 if char.headHairLength > 10 else 5)
    score += 10 if ("Layered" in char.headHairStyle or "Designer" in char.headHairStyle) else 0
    score += 8 if char.pubicHairStyle else 0
    score += 5 if (char.facialHairStyle != "None" and char.facialHairStyle != "Clean Shaven") else 2
    score += 10 if char.tanningLevel > 20 else 0
    score += 12 if char.skinCondition in ("Flawless", "Clear") else -5
    score += math.floor(char.skill * 0.1)
    return min(100, max(10, round(score)))