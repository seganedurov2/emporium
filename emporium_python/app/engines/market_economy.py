from typing import Dict, List, Optional, Any
from pydantic import BaseModel
import math


MARKET_DEMAND_BASE = 1.0
MARKET_DEMAND_MIN = 0.75
MARKET_DEMAND_MAX = 2.0
MARKET_DEMAND_PER_PURCHASE = 0.05
MARKET_DEMAND_DECAY = 0.02

MARKET_STANDING_DEFAULT = 50
MARKET_STANDING_PER_PURCHASE = 1
MARKET_STANDING_DECAY = 0.5
MARKET_STANDING_MAX_DISCOUNT = 0.2

ARBITRAGE_SOURCE_DEMAND = 0.8
ARBITRAGE_TARGET_DEMAND = 1.2
ARBITRAGE_MIN_MARGIN_PCT = 0.15

MARKET_REGION_IDS = [
    "01_north_america", "02_south_america", "03_western_europe",
    "04_eastern_europe", "05_middle_east", "06_north_africa",
    "07_west_africa", "08_central_africa", "09_east_south_africa",
    "10_central_asia", "11_east_asia", "12_south_asia",
    "13_southeast_asia", "14_australia_oceania", "15_roma",
    "16_jewish_diaspora", "17_pacific_islands",
]

INITIAL_DEMAND = {
    "01_north_america": 1.1, "02_south_america": 0.85, "03_western_europe": 1.25,
    "04_eastern_europe": 0.8, "05_middle_east": 1.4, "06_north_africa": 1.35,
    "07_west_africa": 0.78, "08_central_africa": 0.75, "09_east_south_africa": 0.9,
    "10_central_asia": 0.8, "11_east_asia": 1.2, "12_south_asia": 0.82,
    "13_southeast_asia": 0.88, "14_australia_oceania": 1.0, "15_roma": 0.92,
    "16_jewish_diaspora": 1.05, "17_pacific_islands": 0.9,
}


def safe_number(value: Any, fallback: float = 0) -> float:
    try:
        parsed = float(value)
        return parsed if math.isfinite(parsed) else fallback
    except (ValueError, TypeError):
        return fallback


def safe_amount(value: Any) -> int:
    return max(0, int(math.floor(safe_number(value))))


def clamp_demand(value: float) -> float:
    return max(MARKET_DEMAND_MIN, min(MARKET_DEMAND_MAX, safe_number(value, MARKET_DEMAND_BASE)))


def clamp_standing(value: float) -> float:
    return max(0, min(100, safe_number(value, MARKET_STANDING_DEFAULT)))


def compute_weekly_totals(revenue: Dict[str, Any], expenses: Dict[str, Any]) -> Dict[str, int]:
    revenue_sum = sum(safe_number(v) for v in revenue.values())
    expense_sum = sum(safe_number(v) for v in expenses.values())
    return {
        "revenue": int(round(revenue_sum)),
        "expenses": int(round(expense_sum)),
        "net": int(round(revenue_sum)) - int(round(expense_sum)),
    }


def calculate_final_market_price(base_price: float, demand: float, standing: float) -> int:
    base = safe_amount(base_price)
    price_demand = clamp_demand(demand)
    standing_discount = 1.0 - (clamp_standing(standing) / 100.0) * MARKET_STANDING_MAX_DISCOUNT
    return max(0, int(math.floor(base * price_demand * standing_discount)))


def market_demand_of(demand: Dict[str, float], region_id: str) -> float:
    return clamp_demand(demand.get(region_id, MARKET_DEMAND_BASE))


def market_standing_of(standing: Dict[str, float], region_id: str) -> float:
    return clamp_standing(standing.get(region_id, MARKET_STANDING_DEFAULT))


def update_regional_market_after_purchase(
    demand: Dict[str, float],
    standing: Dict[str, float],
    region_id: str,
    units: int = 1
) -> Dict[str, Dict[str, float]]:
    bought = max(1, int(math.floor(safe_number(units, 1))))
    next_demand = demand.copy()
    next_demand[region_id] = clamp_demand(market_demand_of(demand, region_id) + MARKET_DEMAND_PER_PURCHASE * bought)
    next_standing = standing.copy()
    next_standing[region_id] = clamp_standing(market_standing_of(standing, region_id) + MARKET_STANDING_PER_PURCHASE * bought)
    return {"next_demand": next_demand, "next_standing": next_standing}


def decay_market_dynamics(
    demand: Dict[str, float],
    standing: Dict[str, float]
) -> Dict[str, Dict[str, float]]:
    next_demand = {}
    for region_id, value in demand.items():
        next_demand[region_id] = clamp_demand(value - MARKET_DEMAND_DECAY)
    next_standing = {}
    for region_id, value in standing.items():
        next_standing[region_id] = clamp_standing(value - MARKET_STANDING_DECAY)
    return {"next_demand": next_demand, "next_standing": next_standing}


def market_tier(demand: float) -> str:
    value = clamp_demand(demand)
    if value <= ARBITRAGE_SOURCE_DEMAND:
        return "source"
    if value >= ARBITRAGE_TARGET_DEMAND:
        return "premium"
    return "neutral"


def market_tier_labels() -> Dict[str, str]:
    return {
        "source": "Рынок-источник",
        "neutral": "Смешанный рынок",
        "premium": "Рынок сбыта",
    }


def calculate_arbitrage(
    base_price: float,
    source_region_id: str,
    target_region_id: str,
    demand: Dict[str, float],
    standing: Dict[str, float]
) -> Dict[str, Any]:
    buy_price = calculate_final_market_price(base_price, market_demand_of(demand, source_region_id), market_standing_of(standing, source_region_id))
    sell_price = calculate_final_market_price(base_price, market_demand_of(demand, target_region_id), market_standing_of(standing, target_region_id))
    margin = sell_price - buy_price
    margin_pct = margin / buy_price if buy_price > 0 else 0.0
    return {
        "source_region_id": source_region_id,
        "target_region_id": target_region_id,
        "buy_price": buy_price,
        "sell_price": sell_price,
        "margin": margin,
        "margin_pct": margin_pct,
        "profitable": margin > 0 and margin_pct >= ARBITRAGE_MIN_MARGIN_PCT,
    }


def find_best_arbitrage(
    base_price: float,
    demand: Dict[str, float],
    standing: Dict[str, float],
    region_ids: Optional[List[str]] = None
) -> Optional[Dict[str, Any]]:
    ids = region_ids if region_ids is not None else list(demand.keys())
    if len(ids) < 2:
        return None
    best = None
    for source in ids:
        for target in ids:
            if source == target:
                continue
            quote = calculate_arbitrage(base_price, source, target, demand, standing)
            if best is None or quote["margin_pct"] > best["margin_pct"]:
                best = quote
    return best if best and best["profitable"] else None


def normalize_demand_map(raw: Any, known_region_ids: Optional[List[str]] = None) -> Dict[str, float]:
    if not raw or not isinstance(raw, dict):
        return {}
    allowed = known_region_ids
    result = {}
    for key, value in raw.items():
        if allowed is not None and key not in allowed:
            continue
        if value is None:
            continue
        parsed = safe_number(value)
        if not math.isfinite(parsed):
            continue
        result[key] = clamp_demand(parsed)
    return result


def normalize_standing_map(raw: Any, known_region_ids: Optional[List[str]] = None) -> Dict[str, float]:
    if not raw or not isinstance(raw, dict):
        return {}
    allowed = known_region_ids
    result = {}
    for key, value in raw.items():
        if allowed is not None and key not in allowed:
            continue
        if value is None:
            continue
        parsed = safe_number(value)
        if not math.isfinite(parsed):
            continue
        result[key] = clamp_standing(parsed)
    return result


def market_adjusted_price(list_price: float, demand: Dict[str, float], standing: Dict[str, float], region_id: str) -> int:
    return calculate_final_market_price(list_price, market_demand_of(demand, region_id), market_standing_of(standing, region_id))


def create_initial_market_demand() -> Dict[str, float]:
    return normalize_demand_map(INITIAL_DEMAND, MARKET_REGION_IDS)


def create_initial_regional_standing() -> Dict[str, float]:
    standing = {}
    for region_id in MARKET_REGION_IDS:
        standing[region_id] = MARKET_STANDING_DEFAULT
    return standing