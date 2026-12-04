"""Региональный рынок и спрос (0.6.5) — port of ``src/marketEconomyEngine.ts``.

Чистый модуль: функции принимают числа/словари и возвращают новые словари,
ничего не мутируя. Все значения приходят из сейва, поэтому расчёты проходят
через ``safe_number``/``safe_amount`` — NaN не должен попасть ни в цену, ни в
недельный отчёт.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from emporium_core._js import js_round

MARKET_DEMAND_BASE = 1.0
MARKET_DEMAND_MIN = 0.75
MARKET_DEMAND_MAX = 2.0
MARKET_DEMAND_PER_PURCHASE = 0.05
MARKET_DEMAND_DECAY = 0.02

MARKET_STANDING_DEFAULT = 50.0
MARKET_STANDING_PER_PURCHASE = 1.0
MARKET_STANDING_DECAY = 0.5
MARKET_STANDING_MAX_DISCOUNT = 0.2

ARBITRAGE_SOURCE_DEMAND = 0.8
ARBITRAGE_TARGET_DEMAND = 1.2
ARBITRAGE_MIN_MARGIN_PCT = 0.15


def safe_number(value: object, fallback: float = 0.0) -> float:
    try:
        parsed = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return fallback
    return parsed if math.isfinite(parsed) else fallback


def safe_amount(value: object) -> int:
    return max(0, math.floor(safe_number(value, 0.0)))


def clamp_demand(value: object) -> float:
    return min(MARKET_DEMAND_MAX, max(MARKET_DEMAND_MIN, safe_number(value, MARKET_DEMAND_BASE)))


def clamp_standing(value: object) -> float:
    return min(100.0, max(0.0, safe_number(value, MARKET_STANDING_DEFAULT)))


@dataclass(frozen=True, slots=True)
class WeeklyTotals:
    revenue: int
    expenses: int
    net: int


def compute_weekly_totals(
    revenue: dict[str, object],
    expenses: dict[str, object],
) -> WeeklyTotals:
    revenue_sum = 0.0
    for key in revenue:
        revenue_sum += safe_number(revenue[key], 0.0)
    expense_sum = 0.0
    for key in expenses:
        expense_sum += safe_number(expenses[key], 0.0)
    safe_revenue = js_round(revenue_sum) if math.isfinite(revenue_sum) else 0
    safe_expenses = js_round(expense_sum) if math.isfinite(expense_sum) else 0
    return WeeklyTotals(revenue=safe_revenue, expenses=safe_expenses, net=safe_revenue - safe_expenses)


def calculate_final_market_price(base_price: float, demand: float, standing: float) -> int:
    base = safe_amount(base_price)
    price_demand = clamp_demand(demand)
    standing_discount = 1 - (clamp_standing(standing) / 100) * MARKET_STANDING_MAX_DISCOUNT
    return max(0, math.floor(base * price_demand * standing_discount))


def market_demand_of(demand: dict[str, float], region_id: str) -> float:
    return clamp_demand(demand.get(region_id, MARKET_DEMAND_BASE))


def market_standing_of(standing: dict[str, float], region_id: str) -> float:
    return clamp_standing(standing.get(region_id, MARKET_STANDING_DEFAULT))


@dataclass(frozen=True, slots=True)
class MarketDynamics:
    nextDemand: dict[str, float]
    nextStanding: dict[str, float]


def update_regional_market_after_purchase(
    demand: dict[str, float],
    standing: dict[str, float],
    region_id: str,
    units: float = 1,
) -> MarketDynamics:
    bought = max(1, math.floor(safe_number(units, 1.0)))
    next_demand = dict(demand)
    next_demand[region_id] = clamp_demand(
        market_demand_of(demand, region_id) + MARKET_DEMAND_PER_PURCHASE * bought
    )
    next_standing = dict(standing)
    next_standing[region_id] = clamp_standing(
        market_standing_of(standing, region_id) + MARKET_STANDING_PER_PURCHASE * bought
    )
    return MarketDynamics(nextDemand=next_demand, nextStanding=next_standing)


def decay_market_dynamics(
    demand: dict[str, float],
    standing: dict[str, float],
) -> MarketDynamics:
    next_demand: dict[str, float] = {}
    for region_id in (demand or {}):
        next_demand[region_id] = clamp_demand(market_demand_of(demand, region_id) - MARKET_DEMAND_DECAY)
    next_standing: dict[str, float] = {}
    for region_id in (standing or {}):
        next_standing[region_id] = clamp_standing(market_standing_of(standing, region_id) - MARKET_STANDING_DECAY)
    return MarketDynamics(nextDemand=next_demand, nextStanding=next_standing)


MarketTier = str

MARKET_TIER_LABELS: dict[str, str] = {
    "source": "Рынок-источник",
    "neutral": "Смешанный рынок",
    "premium": "Рынок сбыта",
}


def market_tier(demand: float) -> MarketTier:
    value = clamp_demand(demand)
    if value <= ARBITRAGE_SOURCE_DEMAND:
        return "source"
    if value >= ARBITRAGE_TARGET_DEMAND:
        return "premium"
    return "neutral"


@dataclass(frozen=True, slots=True)
class ArbitrageQuote:
    sourceRegionId: str
    targetRegionId: str
    buyPrice: int
    sellPrice: int
    margin: int
    marginPct: float
    profitable: bool


@dataclass(frozen=True, slots=True)
class ArbitrageInput:
    basePrice: float
    sourceRegionId: str
    targetRegionId: str
    demand: dict[str, float]
    standing: dict[str, float]


def calculate_arbitrage(data: ArbitrageInput) -> ArbitrageQuote:
    buy_price = calculate_final_market_price(
        data.basePrice,
        market_demand_of(data.demand, data.sourceRegionId),
        market_standing_of(data.standing, data.sourceRegionId),
    )
    sell_price = calculate_final_market_price(
        data.basePrice,
        market_demand_of(data.demand, data.targetRegionId),
        market_standing_of(data.standing, data.targetRegionId),
    )
    margin = sell_price - buy_price
    margin_pct = margin / buy_price if buy_price > 0 else 0.0
    return ArbitrageQuote(
        sourceRegionId=data.sourceRegionId,
        targetRegionId=data.targetRegionId,
        buyPrice=buy_price,
        sellPrice=sell_price,
        margin=margin,
        marginPct=margin_pct,
        profitable=margin > 0 and margin_pct >= ARBITRAGE_MIN_MARGIN_PCT,
    )


@dataclass(frozen=True, slots=True)
class FindBestInput:
    basePrice: float
    demand: dict[str, float]
    standing: dict[str, float]
    regionIds: list[str] | None = None


def find_best_arbitrage(data: FindBestInput) -> ArbitrageQuote | None:
    region_ids = data.regionIds if data.regionIds is not None else list((data.demand or {}).keys())
    if len(region_ids) < 2:
        return None
    best: ArbitrageQuote | None = None
    for source_region_id in region_ids:
        for target_region_id in region_ids:
            if source_region_id == target_region_id:
                continue
            quote = calculate_arbitrage(
                ArbitrageInput(
                    basePrice=data.basePrice,
                    sourceRegionId=source_region_id,
                    targetRegionId=target_region_id,
                    demand=data.demand,
                    standing=data.standing,
                )
            )
            if best is None or quote.marginPct > best.marginPct:
                best = quote
    return best if best is not None and best.profitable else None


def _normalize_map(
    raw: object,
    known_region_ids: list[str] | None,
    clamp: Callable[[float], float],
) -> dict[str, float]:
    if isinstance(raw, dict):
        items: list[tuple[str, object]] = list(raw.items())
    elif isinstance(raw, (list, tuple)):
        # JS arrays are objects: Object.entries yields index-string keys.
        items = [(str(i), v) for i, v in enumerate(raw)]
    else:
        return {}
    allowed = set(known_region_ids) if known_region_ids is not None else None
    result: dict[str, float] = {}
    for region_id, value in items:
        if allowed is not None and region_id not in allowed:
            continue
        if value is None or value == "":
            continue
        try:
            parsed = float(value)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        if not math.isfinite(parsed):
            continue
        result[region_id] = clamp(parsed)
    return result


def normalize_demand_map(raw: object, known_region_ids: list[str] | None = None) -> dict[str, float]:
    return _normalize_map(raw, known_region_ids, clamp_demand)


def normalize_standing_map(raw: object, known_region_ids: list[str] | None = None) -> dict[str, float]:
    return _normalize_map(raw, known_region_ids, clamp_standing)


def market_adjusted_price(
    list_price: float,
    demand: dict[str, float],
    standing: dict[str, float],
    region_id: str,
) -> int:
    return calculate_final_market_price(
        list_price,
        market_demand_of(demand, region_id),
        market_standing_of(standing, region_id),
    )


MARKET_REGION_IDS: tuple[str, ...] = (
    "01_north_america",
    "02_south_america",
    "03_western_europe",
    "04_eastern_europe",
    "05_middle_east",
    "06_north_africa",
    "07_west_africa",
    "08_central_africa",
    "09_east_south_africa",
    "10_central_asia",
    "11_east_asia",
    "12_south_asia",
    "13_southeast_asia",
    "14_australia_oceania",
    "15_roma",
    "16_jewish_diaspora",
    "17_pacific_islands",
)

_INITIAL_DEMAND: dict[str, float] = {
    "01_north_america": 1.1,
    "02_south_america": 0.85,
    "03_western_europe": 1.25,
    "04_eastern_europe": 0.8,
    "05_middle_east": 1.4,
    "06_north_africa": 1.35,
    "07_west_africa": 0.78,
    "08_central_africa": 0.75,
    "09_east_south_africa": 0.9,
    "10_central_asia": 0.8,
    "11_east_asia": 1.2,
    "12_south_asia": 0.82,
    "13_southeast_asia": 0.88,
    "14_australia_oceania": 1.0,
    "15_roma": 0.92,
    "16_jewish_diaspora": 1.05,
    "17_pacific_islands": 0.9,
}


def create_initial_market_demand() -> dict[str, float]:
    return normalize_demand_map(_INITIAL_DEMAND, list(MARKET_REGION_IDS))


def create_initial_regional_standing() -> dict[str, float]:
    return {region_id: MARKET_STANDING_DEFAULT for region_id in MARKET_REGION_IDS}