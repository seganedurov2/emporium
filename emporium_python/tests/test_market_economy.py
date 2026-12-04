"""Parity tests for market_economy — mirror of src/marketEconomyEngine.test.ts."""

from __future__ import annotations

import math

from emporium_core.engines import market_economy as me

NAN = float("nan")


def test_safe_number_amount() -> None:
    assert me.safe_number(NAN, 7) == 7
    assert me.safe_number("Infinity") == 0
    assert me.safe_number("12.5") == 12.5
    assert me.safe_number(None, 3) == 3
    assert me.safe_amount(-40) == 0
    assert me.safe_amount(-40.5) == 0
    assert me.safe_amount(41.9) == 41
    assert me.safe_amount("abc") == 0


def test_compute_weekly_totals() -> None:
    totals = me.compute_weekly_totals(
        {"venue": 5000, "caravans": NAN, "city": None, "boiler": 120},
        {"wages": 2000, "hospital": 500, "city": "Infinity", "warehouse": 200},
    )
    assert (totals.revenue, totals.expenses, totals.net) == (5120, 2700, 2420)
    assert math.isfinite(totals.net)


def test_compute_weekly_totals_all_broken() -> None:
    totals = me.compute_weekly_totals({"a": NAN}, {"b": NAN})
    assert (totals.revenue, totals.expenses, totals.net) == (0, 0, 0)


def test_clamps() -> None:
    assert me.clamp_demand(NAN) == me.MARKET_DEMAND_BASE
    assert me.clamp_demand(9) == me.MARKET_DEMAND_MAX
    assert me.clamp_demand(0) == me.MARKET_DEMAND_MIN
    assert me.clamp_standing(-5) == 0
    assert me.clamp_standing(150) == 100
    assert me.clamp_standing(None) == me.MARKET_STANDING_DEFAULT
    assert me.market_demand_of({}, "nowhere") == me.MARKET_DEMAND_BASE
    assert me.market_standing_of({}, "nowhere") == me.MARKET_STANDING_DEFAULT


def test_purchase_raises() -> None:
    demand = {"r1": 1.0}
    standing = {"r1": 50.0}
    nxt = me.update_regional_market_after_purchase(demand, standing, "r1")
    assert nxt.nextDemand["r1"] == 1.05 or abs(nxt.nextDemand["r1"] - 1.05) < 1e-9
    assert nxt.nextStanding["r1"] == 51
    assert demand == {"r1": 1.0}
    assert standing == {"r1": 50.0}


def test_purchase_bulk_caps() -> None:
    nxt = me.update_regional_market_after_purchase({"r1": 1.99}, {}, "r1", 50)
    assert nxt.nextDemand["r1"] == me.MARKET_DEMAND_MAX
    assert nxt.nextStanding["r1"] == me.MARKET_STANDING_DEFAULT + 50


def test_decay() -> None:
    nxt = me.decay_market_dynamics({"r1": 1.5, "r2": NAN}, {"r1": 80, "r2": NAN})
    assert abs(nxt.nextDemand["r1"] - 1.48) < 1e-9
    assert nxt.nextDemand["r2"] >= me.MARKET_DEMAND_MIN
    assert abs(nxt.nextStanding["r1"] - 79.5) < 1e-9
    assert nxt.nextStanding["r2"] >= 0
    assert math.isfinite(nxt.nextStanding["r2"])


def test_decay_never_below_floor() -> None:
    demand = {"r1": 1.0}
    standing = {"r1": 2.0}
    for _ in range(40):
        nxt = me.decay_market_dynamics(demand, standing)
        demand = nxt.nextDemand
        standing = nxt.nextStanding
    assert demand["r1"] == me.MARKET_DEMAND_MIN
    assert standing["r1"] == 0
    assert math.isfinite(demand["r1"])


def test_pricing() -> None:
    assert me.calculate_final_market_price(100000, 1, 0) == 100000
    assert me.calculate_final_market_price(100000, 1, 100) == 80000
    assert me.calculate_final_market_price(100000, 1.5, 50) == 135000
    assert me.calculate_final_market_price(100000, 1, 50) == 90000


def test_pricing_broken() -> None:
    assert me.calculate_final_market_price(NAN, NAN, NAN) == 0
    assert me.calculate_final_market_price(-500, 1, 50) == 0
    assert math.isfinite(me.calculate_final_market_price(1000, 99, 99))
    assert me.market_adjusted_price(100000, {}, {}, "r1") == 90000


DEMAND = {"src": 0.75, "mid": 1.0, "dst": 1.6}
STANDING = {"src": 50.0, "mid": 50.0, "dst": 50.0}


def test_arbitrage_profitable() -> None:
    quote = me.calculate_arbitrage(me.ArbitrageInput(100000, "src", "dst", DEMAND, STANDING))
    assert quote.buyPrice == 67500
    assert quote.sellPrice == 144000
    assert quote.margin == 76500
    assert quote.profitable is True
    assert quote.marginPct > me.ARBITRAGE_MIN_MARGIN_PCT


def test_arbitrage_upside_down() -> None:
    quote = me.calculate_arbitrage(me.ArbitrageInput(100000, "dst", "src", DEMAND, STANDING))
    assert quote.margin < 0
    assert quote.profitable is False


def test_find_best() -> None:
    best = me.find_best_arbitrage(me.FindBestInput(100000, DEMAND, STANDING))
    assert best is not None
    assert best.sourceRegionId == "src"
    assert best.targetRegionId == "dst"
    assert me.ARBITRAGE_TARGET_DEMAND < me.MARKET_DEMAND_MAX
    assert me.find_best_arbitrage(me.FindBestInput(100000, {"a": 1.0}, {})) is None
    assert me.find_best_arbitrage(me.FindBestInput(100000, {"a": 1.0, "b": 1.0}, {})) is None


def test_market_tiers() -> None:
    assert me.market_tier(me.MARKET_DEMAND_MIN) == "source"
    assert me.market_tier(me.ARBITRAGE_SOURCE_DEMAND) == "source"
    assert me.market_tier(me.ARBITRAGE_TARGET_DEMAND) == "premium"
    assert me.market_tier(1.4) == "premium"
    assert me.MARKET_TIER_LABELS["premium"] == "Рынок сбыта"


def test_normalize() -> None:
    demand = me.normalize_demand_map(
        {"r1": 1.4, "r2": NAN, "r3": "2.9", "r4": None, "other": 1.2},
        ["r1", "r2", "r3", "r4"],
    )
    assert demand == {"r1": 1.4, "r3": me.MARKET_DEMAND_MAX}
    assert me.normalize_standing_map({"r1": 120, "r2": "abc", "r3": -4}, ["r1", "r2", "r3"]) == {"r1": 100, "r3": 0}


def test_normalize_corrupt() -> None:
    assert me.normalize_demand_map("not-a-map") == {}
    assert me.normalize_standing_map(None) == {}
    assert me.normalize_demand_map([1, 2, 3]) == {"0": 1, "1": 2, "2": me.MARKET_DEMAND_MAX}


def test_initial_maps() -> None:
    demand = me.create_initial_market_demand()
    assert set(demand) == set(me.MARKET_REGION_IDS)
    standing = me.create_initial_regional_standing()
    assert set(standing) == set(me.MARKET_REGION_IDS)
    assert all(v == me.MARKET_STANDING_DEFAULT for v in standing.values())