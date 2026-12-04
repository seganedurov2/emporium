"""Global market improvements — port of ``src/marketImprovementsEngine.ts``.

Five independent upgrade tracks offered weekly by the auction-house
administrator (operational tracks) and the market financier (money tracks).
Effects aggregate in {@link marketImprovementEffects} and are consumed by the
slave-contracts engine.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from emporium_core.engines.administrator import VenueFinanceSnapshot, venueFinanceSnapshot
from emporium_core.engines.auction_house import AUCTION_HOUSE_ADMINISTRATOR
from emporium_core.finance_types import WeeklyFinanceReport

MarketImprovementId = Literal[
    "buyer_network", "market_research", "logistics", "risk_management", "trade_financing"
]
MarketImprovementAuthor = Literal["administrator", "financier"]
MarketRequestPriority = Literal["Low", "Medium", "High"]


@dataclass(frozen=True, slots=True)
class MarketImprovementTrack:
    id: MarketImprovementId
    name: str
    tagline: str
    author: MarketImprovementAuthor
    maxLevel: int  # noqa: N815
    costs: list[int]
    effectDescriptions: list[str]  # noqa: N815


MARKET_IMPROVEMENT_TRACKS: dict[str, MarketImprovementTrack] = {
    "buyer_network": MarketImprovementTrack(
        "buyer_network", "Сеть покупателей",
        "Брокеры и посредники, расширяющие круг легальных покупателей",
        "administrator", 5, [0, 20000, 45000, 90000, 160000, 250000],
        [
            "Базовая сеть покупателей.",
            "Уровень 1: первые брокерские контакты, +8% к ценам контрактов покупателей.",
            "Уровень 2: региональные агенты, +16% к ценам контрактов.",
            "Уровень 3: дипломатические каналы, +24% к ценам контрактов.",
            "Уровень 4: привилегированные покупатели, +32% к ценам контрактов.",
            "Уровень 5: закрытый клуб покупателей, +40% к ценам контрактов.",
        ],
    ),
    "market_research": MarketImprovementTrack(
        "market_research", "Маркетинговые исследования",
        "Аналитика спроса, увеличивающая размер заказов покупателей",
        "administrator", 5, [0, 15000, 35000, 70000, 120000, 190000],
        [
            "Базовая аналитика спроса.",
            "Уровень 1: отчёты по спросу, +1 пленник к заказам покупателей.",
            "Уровень 2: профили покупателей, +2 пленника к заказам.",
            "Уровень 3: прогнозы рынка, +3 пленника к заказам.",
            "Уровень 4: эксклюзивные заказы, +4 пленника к заказам.",
            "Уровень 5: полный охват рынка, +5 пленников к заказам.",
        ],
    ),
    "logistics": MarketImprovementTrack(
        "logistics", "Логистика поставок",
        "Маршруты и склады, удешевляющие закупки на рынке",
        "administrator", 5, [0, 18000, 40000, 80000, 140000, 220000],
        [
            "Базовые маршруты.",
            "Уровень 1: собственные караванные пути, +3% скидки партнёра и -4% к цене лотов.",
            "Уровень 2: региональные склады, +6% скидки и -8% к цене лотов.",
            "Уровень 3: экспедиторы, +9% скидки и -12% к цене лотов.",
            "Уровень 4: сопровождение грузов, +12% скидки и -16% к цене лотов.",
            "Уровень 5: монополия на маршруты, +15% скидки и -20% к цене лотов.",
        ],
    ),
    "risk_management": MarketImprovementTrack(
        "risk_management", "Управление рисками",
        "Страховки и юридическое прикрытие сделок",
        "financier", 5, [0, 22000, 50000, 100000, 175000, 270000],
        [
            "Базовая оценка рисков.",
            "Уровень 1: страховки сделок, -2 п.п. риска скандала.",
            "Уровень 2: юридическое прикрытие, -4 п.п. риска.",
            "Уровень 3: офшорные структуры, -6 п.п. риска.",
            "Уровень 4: компромат на проверяющих, -8 п.п. риска.",
            "Уровень 5: полная невидимость, -10 п.п. риска.",
        ],
    ),
    "trade_financing": MarketImprovementTrack(
        "trade_financing", "Торговое финансирование",
        "Кредиты и авансы, повышающие выручку от сделок",
        "financier", 5, [0, 25000, 55000, 110000, 190000, 300000],
        [
            "Базовый расчёт по сделкам.",
            "Уровень 1: авансы покупателей, +6% к выручке от контрактов.",
            "Уровень 2: факторинг, +12% к выручке.",
            "Уровень 3: кредитные линии, +18% к выручке.",
            "Уровень 4: синдикация сделок, +24% к выручке.",
            "Уровень 5: финансовая империя, +30% к выручке.",
        ],
    ),
}

MARKET_IMPROVEMENT_IDS: list[str] = [
    "buyer_network", "market_research", "logistics", "risk_management", "trade_financing",
]

MARKET_FINANCIER = {
    "name": "Грета Кёлер",
    "role": "Финансист рынка",
    "workplace": "Глобальный рынок",
    "blurb": "Считает маржу каждой сделки, страхует риски и финансирует торговые операции синдиката.",
}

MARKET_ADMINISTRATOR_NAME = AUCTION_HOUSE_ADMINISTRATOR


@dataclass(frozen=True, slots=True)
class MarketImprovementEffects:
    buyerPriceMultiplier: float  # noqa: N815
    buyerQuantityBonus: int  # noqa: N815
    supplyDiscountBonus: float  # noqa: N815
    lotCostMultiplier: float  # noqa: N815
    riskReduction: float  # noqa: N815
    proceedsMultiplier: float  # noqa: N815


NO_MARKET_EFFECTS = MarketImprovementEffects(
    buyerPriceMultiplier=1, buyerQuantityBonus=0, supplyDiscountBonus=0,
    lotCostMultiplier=1, riskReduction=0, proceedsMultiplier=1,
)


def _clamp_level(value: object) -> int:
    try:
        num = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        num = 0.0
    if math.isnan(num):
        num = 0.0
    return max(0, min(5, math.floor(num)))


def marketImprovementEffects(levels: dict[str, object]) -> MarketImprovementEffects:  # noqa: N802
    buyer_network = _clamp_level(levels.get("buyer_network", 0))
    market_research = _clamp_level(levels.get("market_research", 0))
    logistics = _clamp_level(levels.get("logistics", 0))
    risk_management = _clamp_level(levels.get("risk_management", 0))
    trade_financing = _clamp_level(levels.get("trade_financing", 0))
    return MarketImprovementEffects(
        buyerPriceMultiplier=1 + buyer_network * 0.08,
        buyerQuantityBonus=market_research,
        supplyDiscountBonus=logistics * 0.03,
        lotCostMultiplier=1 - logistics * 0.04,
        riskReduction=risk_management * 2,
        proceedsMultiplier=1 + trade_financing * 0.06,
    )


def nextMarketImprovementCost(track: str, level: float) -> int | None:  # noqa: N802
    definition = MARKET_IMPROVEMENT_TRACKS[track]
    nxt = max(0, math.floor(level)) + 1
    if nxt > definition.maxLevel:
        return None
    return definition.costs[nxt]


@dataclass(slots=True)
class MarketImprovementRequest:
    requestId: str  # noqa: N815
    type: str
    track: str
    author: MarketImprovementAuthor
    authorName: str  # noqa: N815
    description: str
    cost: int
    benefit: str
    priority: MarketRequestPriority


@dataclass(slots=True)
class MarketImprovementContext:
    week: int
    funds: float
    marketImprovements: dict[str, object]  # noqa: N815
    lastWeeklyReport: WeeklyFinanceReport | None  # noqa: N815


def _market_request_priority(cost: float, funds: float, finance: VenueFinanceSnapshot) -> MarketRequestPriority:
    if funds < cost:
        return "Low"
    if not finance.healthy:
        return "Low"
    if finance.netIncome >= cost * 0.2:
        return "High"
    return "Medium"


def generateMarketImprovementRequest(context: MarketImprovementContext) -> MarketImprovementRequest | None:  # noqa: N802
    finance = venueFinanceSnapshot(context.lastWeeklyReport)
    start = context.week % len(MARKET_IMPROVEMENT_IDS)
    for offset in range(len(MARKET_IMPROVEMENT_IDS)):
        track_id = MARKET_IMPROVEMENT_IDS[(start + offset) % len(MARKET_IMPROVEMENT_IDS)]
        track = MARKET_IMPROVEMENT_TRACKS[track_id]
        level = _clamp_level(context.marketImprovements.get(track_id, 0))
        if level >= track.maxLevel:
            continue
        cost = track.costs[level + 1]
        if track.author == "administrator":
            author_name = f"Администратор аукционного дома {MARKET_ADMINISTRATOR_NAME}"
        else:
            author_name = f"Финансист рынка {MARKET_FINANCIER['name']}"
        return MarketImprovementRequest(
            requestId=f"market_{track_id}_{context.week}",
            type="upgrade",
            track=track_id,
            author=track.author,
            authorName=author_name,
            description=f"Улучшить глобальный рынок: «{track.name}» (уровень {level} → {level + 1}).",
            cost=cost,
            benefit=track.effectDescriptions[level + 1],
            priority=_market_request_priority(cost, context.funds, finance),
        )
    return None