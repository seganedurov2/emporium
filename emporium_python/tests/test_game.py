"""Tests for the game aggregator (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import game as g
from emporium_core.rng import create_seeded_random


def test_market_pool_constants() -> None:
    assert g.MARKET_POOL_MIN_SIZE == 1
    assert g.MARKET_POOL_MAX_SIZE == 10
    assert g.MARKET_POOL_SIZE == 10


def test_refresh_market_pool_size() -> None:
    rng = create_seeded_random(7).random
    pool = g.refreshMarketPool([], random=rng)
    assert len(pool) == g.MARKET_POOL_SIZE
    pool2 = g.refreshMarketPool([], random=create_seeded_random(7).random)
    assert [c.image for c in pool] == [c.image for c in pool2]


def test_refresh_preserves_reserved() -> None:
    rng = create_seeded_random(1).random
    seed = g.generateCharacter("03_western_europe", None, rng)
    reserved = g.generateCharacter("03_western_europe", None, rng)
    reserved.acquired = False
    pool = g.refreshMarketPool([seed, reserved], reservedCharacterIds=[reserved.id], random=rng)
    ids = [c.id for c in pool]
    assert reserved.id in ids
    assert len(pool) == g.MARKET_POOL_SIZE


def test_attractiveness_bounds() -> None:
    c = g.generateCharacter("03_western_europe", None, create_seeded_random(3).random)
    score = g.calculateAttractiveness(c)
    assert 10 <= score <= 100


def test_attractiveness_high_appearance() -> None:
    base = g.generateCharacter("03_western_europe", None, create_seeded_random(4).random)
    from dataclasses import replace

    glam = replace(base, headHairLength=30, headHairStyle="Designer Layered", pubicHairStyle="Trimmed",
                   facialHairStyle="Stubble", tanningLevel=50, skinCondition="Flawless", skill=100)
    plain = replace(base, headHairLength=1, headHairStyle="None", pubicHairStyle="",
                    facialHairStyle="Clean Shaven", tanningLevel=0, skinCondition="Irritated", skill=0)
    assert g.calculateAttractiveness(glam) > g.calculateAttractiveness(plain)