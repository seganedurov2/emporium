"""Tests for the market improvements engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import market_improvements as mi


def _ctx(**kw: object) -> mi.MarketImprovementContext:
    base = dict(week=0, funds=1_000_000.0, marketImprovements={}, lastWeeklyReport=None)
    base.update(kw)
    return mi.MarketImprovementContext(**base)  # type: ignore[arg-type]


def test_no_effects_neutral() -> None:
    e = mi.NO_MARKET_EFFECTS
    assert e.buyerPriceMultiplier == 1
    assert e.lotCostMultiplier == 1
    assert e.proceedsMultiplier == 1
    assert e.buyerQuantityBonus == 0


def test_effects_aggregate() -> None:
    e = mi.marketImprovementEffects(
        {"buyer_network": 5, "market_research": 3, "logistics": 5, "risk_management": 5, "trade_financing": 5}
    )
    assert e.buyerPriceMultiplier == 1 + 5 * 0.08
    assert e.buyerQuantityBonus == 3
    assert e.supplyDiscountBonus == 5 * 0.03
    assert e.lotCostMultiplier == 1 - 5 * 0.04
    assert e.riskReduction == 10
    assert e.proceedsMultiplier == 1 + 5 * 0.06


def test_effects_clamp_and_nan() -> None:
    e = mi.marketImprovementEffects({"buyer_network": 999, "logistics": -5})
    assert e.buyerPriceMultiplier == 1 + 5 * 0.08  # clamped to 5
    assert e.supplyDiscountBonus == 0  # clamped to 0
    e2 = mi.marketImprovementEffects({"buyer_network": float("nan")})
    assert e2.buyerPriceMultiplier == 1


def test_next_cost_and_max() -> None:
    assert mi.nextMarketImprovementCost("buyer_network", 0) == 20000
    assert mi.nextMarketImprovementCost("buyer_network", 4) == 250000
    assert mi.nextMarketImprovementCost("buyer_network", 5) is None


def test_request_rotates_by_week() -> None:
    r0 = mi.generateMarketImprovementRequest(_ctx(week=0))
    assert r0 is not None
    assert r0.track == "buyer_network"
    assert r0.author == "administrator"
    assert r0.requestId == "market_buyer_network_0"
    r1 = mi.generateMarketImprovementRequest(_ctx(week=1))
    assert r1 is not None and r1.track == "market_research"


def test_request_skips_maxed_tracks() -> None:
    levels = {tid: 5 for tid in mi.MARKET_IMPROVEMENT_IDS}
    levels["trade_financing"] = 0
    r = mi.generateMarketImprovementRequest(_ctx(week=0, marketImprovements=levels))
    assert r is not None
    assert r.track == "trade_financing"
    assert r.author == "financier"


def test_request_none_when_all_maxed() -> None:
    levels = {tid: 5 for tid in mi.MARKET_IMPROVEMENT_IDS}
    assert mi.generateMarketImprovementRequest(_ctx(week=0, marketImprovements=levels)) is None


def test_priority_low_when_unaffordable() -> None:
    r = mi.generateMarketImprovementRequest(_ctx(week=0, funds=0.0))
    assert r is not None
    assert r.priority == "Low"