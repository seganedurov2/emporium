"""Slave-purchase contracts — port of ``src/slaveContractsEngine.ts``.

Certain countries and buyers approach the syndicate offering to buy captured
slaves. Legitimate fronts surface in the Global Marketplace; discreet criminal
buyers surface in the Black Market. Also covers caravan-driven supply offers,
captive-lot arbitrage, per-buyer standing, unrest/escape risk, breaking /
training, and arena sponsorship contracts.
"""

from __future__ import annotations

import math
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any, Literal

from emporium_core._js import to_base36
from emporium_core.character_factory import REGION_COUNTRIES, SlaveCharacterParams, generateSlaveCharacter
from emporium_core.currency import format_money
from emporium_core.engines.caravan_raids import regionNameToId
from emporium_core.engines.market_improvements import NO_MARKET_EFFECTS, MarketImprovementEffects
from emporium_core.game_types import Character

RandomFn = Callable[[], float]

SlaveContractChannel = Literal["market", "black_market"]
SlaveQuality = Literal["low", "medium", "high", "legendary"]
MinQuality = Literal["any", "low", "medium", "high", "legendary"]
DemandTierName = Literal["low", "medium", "high"]
ContractStatus = Literal["active", "completed", "failed"]

QUALITY_RANK: dict[str, int] = {"low": 1, "medium": 2, "high": 3, "legendary": 4}
QUALITY_TIER_FLOOR: dict[str, float] = {"low": 0, "medium": 45, "high": 70, "legendary": 90}

REGION_SLAVE_DEMAND: dict[str, float] = {
    "01_north_america": 0.65, "02_south_america": 0.3, "03_western_europe": 0.92,
    "04_eastern_europe": 0.35, "05_middle_east": 1.0, "06_north_africa": 1.0,
    "07_west_africa": 0.15, "08_central_africa": 0.1, "09_east_south_africa": 0.55,
    "10_central_asia": 0.4, "11_east_asia": 0.9, "12_south_asia": 0.45,
    "13_southeast_asia": 0.5, "14_australia_oceania": 0.65, "15_roma": 0.6,
    "16_jewish_diaspora": 0.75, "17_pacific_islands": 0.5, "99_ceo": 0.85,
}

PREMIUM_MARKET_REGION = "06_north_africa"


@dataclass(slots=True)
class SlaveBuyerContract:
    id: str
    channel: SlaveContractChannel
    buyerName: str  # noqa: N815
    buyerType: str  # noqa: N815
    title: str
    description: str
    regionId: str  # noqa: N815
    regionName: str  # noqa: N815
    quantityWanted: int  # noqa: N815
    quantityDelivered: int  # noqa: N815
    minQuality: MinQuality  # noqa: N815
    pricePerHead: float  # noqa: N815
    demandTier: DemandTierName  # noqa: N815
    sourcePriceBenchmark: float  # noqa: N815
    rewardReputation: float  # noqa: N815
    riskReputation: float  # noqa: N815
    riskPercent: float  # noqa: N815
    weeksRemaining: int  # noqa: N815
    status: ContractStatus
    startWeek: int | None = None  # noqa: N815
    termWeeks: int | None = None  # noqa: N815
    failurePenalty: float | None = None  # noqa: N815
    completionBonusReputation: float | None = None  # noqa: N815
    deadlineWeek: int | None = None  # noqa: N815
    quantityOverDelivered: int | None = None  # noqa: N815
    kpiOverdeliveryBonusPerHead: float | None = None  # noqa: N815
    kpiDeadlineBonusReputation: float | None = None  # noqa: N815
    kpiDeadlineBonusMoney: float | None = None  # noqa: N815
    kpiBonusPaid: bool | None = None  # noqa: N815


def demandTier(regionId: str) -> DemandTierName:  # noqa: N802
    d = REGION_SLAVE_DEMAND.get(regionId, 0.4)
    if d >= 0.85:
        return "high"
    if d >= 0.5:
        return "medium"
    return "low"


def regionalSlavePrice(regionId: str, quality: SlaveQuality) -> int:  # noqa: N802
    demand = REGION_SLAVE_DEMAND.get(regionId, 0.4)
    base_by_quality: dict[str, int] = {"low": 5000, "medium": 15000, "high": 35000, "legendary": 80000}
    demand_multiplier = 0.35 + demand * 1.65
    return round(base_by_quality[quality] * demand_multiplier)


def slaveQualityOf(char: Character) -> SlaveQuality:  # noqa: N802
    score = (char.submission or 0) * 0.6 + char.skill * 0.4
    if score >= 90:
        return "legendary"
    if score >= 70:
        return "high"
    if score >= 45:
        return "medium"
    return "low"


def meetsQualityRequirement(char: Character, min_quality: MinQuality) -> bool:  # noqa: N802
    if min_quality == "any":
        return True
    return QUALITY_RANK[slaveQualityOf(char)] >= QUALITY_RANK[min_quality]


def _market_score_of(char: Character) -> float:
    return (char.submission or 0) * 0.6 + char.skill * 0.4


def marketValueOf(char: Character) -> int:  # noqa: N802
    quality = slaveQualityOf(char)
    floor = QUALITY_TIER_FLOOR[quality]
    within_tier = min(1, max(0, (_market_score_of(char) - floor) / (100 - floor)))
    tier_price = regionalSlavePrice(PREMIUM_MARKET_REGION, quality)
    return round(tier_price * (0.85 + within_tier * 0.3))


MARKET_BUYERS: list[dict[str, str]] = [
    {"type": "Дипломатический дом", "title": "Заявка на постоянных домашних слуг", "blurb": "посольство, набирающее постоянных незаметных домашних слуг для дипломатической резиденции"},
    {"type": "Частное имение", "title": "Закупка рабочей силы для имения", "blurb": "закрытый магнат, обставляющий уединённое частное имение постоянной рабочей силой"},
    {"type": "Люксовая гостиничная группа", "title": "Соглашение о персонале курорта", "blurb": "заморский люксовый курорт в поисках обслуживающего экипажа по обезличенному контракту, не числящегося в штате"},
    {"type": "Судоходный консорциум", "title": "Контракт на сопровождающих для офицеров", "blurb": "судоходный консорциум, снабжающий своих офицеров сопровождающим персоналом на долгие рейсы"},
]

BLACK_MARKET_BUYERS: list[dict[str, str]] = [
    {"type": "Подпольный аукционист", "title": "Заказ лота на частном аукционе", "blurb": "подпольный аукционист, собирающий лоты для секретной сети покупателей"},
    {"type": "Брокер картеля", "title": "Заказ рабочей силы для картеля", "blurb": "брокер картеля, скупающий расходный людской материал для удалённых производственных комплексов"},
    {"type": "Контрабандистский синдикат", "title": "Заказ по описи грузового трюма", "blurb": "контрабандистский синдикат, набивающий грузовой трюм человеческим товаром"},
    {"type": "Теневой брокер", "title": "Контракт на тихое приобретение", "blurb": "теневой брокер, оформляющий неотслеживаемый заказ через подставные фирмы"},
]

HIGH_DEMAND_REGIONS = ["05_middle_east", "06_north_africa", "03_western_europe", "11_east_asia", "16_jewish_diaspora"]
MID_DEMAND_REGIONS = ["01_north_america", "14_australia_oceania", "15_roma", "09_east_south_africa", "13_southeast_asia", "12_south_asia", "17_pacific_islands"]
LOW_DEMAND_REGIONS = ["07_west_africa", "08_central_africa", "04_eastern_europe", "10_central_asia", "02_south_america"]

SMUGGLER_ALIASES = ["Хорёк", "Марла Кнут", "Кобра Васкес", "Молчаливый Оно", "Мадам Золотова", "Эль Фантасма", "Барон Каде", "Сестра Векс"]


def _pick(arr: list[Any], rng: RandomFn) -> Any:
    return arr[math.floor(rng() * len(arr))]


def _country_for(region_id: str, rng: RandomFn) -> str:
    pool = REGION_COUNTRIES.get(region_id)
    if not pool:
        return "Неизвестная территория"
    return str(_pick(pool, rng))


def _pick_buyer_region(channel: SlaveContractChannel, rng: RandomFn) -> str:
    roll = rng()
    if channel == "market":
        if roll < 0.6:
            return str(_pick(HIGH_DEMAND_REGIONS, rng))
        if roll < 0.9:
            return str(_pick(MID_DEMAND_REGIONS, rng))
        return str(_pick(LOW_DEMAND_REGIONS, rng))
    if roll < 0.35:
        return str(_pick(HIGH_DEMAND_REGIONS, rng))
    if roll < 0.7:
        return str(_pick(MID_DEMAND_REGIONS, rng))
    return str(_pick(LOW_DEMAND_REGIONS, rng))


def _region_label(region_id: str) -> str:
    labels = {
        "01_north_america": "Северная Америка и Карибы", "02_south_america": "Южная Америка",
        "03_western_europe": "Западная Европа и Скандинавия", "04_eastern_europe": "Восточная Европа и Балканы",
        "05_middle_east": "Ближний Восток и Кавказ", "06_north_africa": "Северная Африка и Сахель",
        "07_west_africa": "Западная Африка", "08_central_africa": "Центральная Африка",
        "09_east_south_africa": "Восточная и Южная Африка", "10_central_asia": "Центральная Азия и Сибирь",
        "11_east_asia": "Восточная Азия", "12_south_asia": "Южная Азия",
        "13_southeast_asia": "Юго-Восточная Азия", "14_australia_oceania": "Австралия и Океания",
        "15_roma": "Диаспора рома", "16_jewish_diaspora": "Еврейская диаспора",
        "17_pacific_islands": "Тихоокеанские острова",
    }
    return labels.get(region_id, "Неизвестный регион")


def _num(value: object, default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        f = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    if math.isnan(f) or math.isinf(f):
        return default
    return f


def generateSlaveContract(  # noqa: N802
    channel: SlaveContractChannel,
    week: int = 1,
    effects: MarketImprovementEffects = NO_MARKET_EFFECTS,
    standings: dict[str, BuyerStanding] | None = None,
    random: RandomFn = random.random,  # noqa: A002
) -> SlaveBuyerContract:
    is_black = channel == "black_market"
    buyer = _pick(BLACK_MARKET_BUYERS if is_black else MARKET_BUYERS, random)
    region_id = _pick_buyer_region(channel, random)
    region_name = _region_label(region_id)
    country = _country_for(region_id, random)
    standing = 0.0
    if standings is not None:
        standing = max(0, min(10, _num(getStanding(standings, buyer["type"]).reputation)))
    standing_multiplier = 1 + min(0.2, standing * 0.04)

    base_qty = (math.floor(random() * 3) + 2) if is_black else (math.floor(random() * 2) + 1)
    quantity_wanted = max(1, math.floor(_num(base_qty + effects.buyerQuantityBonus) or 1))
    quality_roll = random()
    region_demand = REGION_SLAVE_DEMAND.get(region_id, 0.4)
    min_quality: MinQuality
    if region_demand >= 0.95 and quality_roll < 0.05:
        min_quality = "legendary"
    elif quality_roll < 0.4:
        min_quality = "any"
    elif quality_roll < 0.7:
        min_quality = "medium"
    elif quality_roll < 0.9:
        min_quality = "high"
    else:
        min_quality = "legendary"

    tier_for_price: SlaveQuality = "low" if min_quality == "any" else min_quality
    raw_regional_price = regionalSlavePrice(region_id, tier_for_price)
    channel_multiplier = 0.85 if is_black else 1.0
    effects_multiplier = 1 + max(0, _num(effects.buyerPriceMultiplier))
    price_per_head = max(1, round(raw_regional_price * channel_multiplier * standing_multiplier * effects_multiplier))
    source_price_benchmark = regionalSlavePrice("08_central_africa", "low")

    if is_black:
        buyer_name = f"{_pick(SMUGGLER_ALIASES, random)} ({country})"
    else:
        buyer_name = f"{buyer['type']} — {country}"

    tier = demandTier(region_id)
    if tier == "high":
        tier_blurb = "премиальный рынок, где пленные уходят за лучшие деньги"
    elif tier == "medium":
        tier_blurb = "стабильный региональный рынок"
    else:
        tier_blurb = "низкоценовой рынок-источник, где пленные стоят дёшево"

    weeks_remaining = (3 + math.floor(random() * 2)) if is_black else (3 + math.floor(random() * 3))
    failure_penalty = round(price_per_head * quantity_wanted * (0.12 if is_black else 0.05))
    completion_bonus_reputation = 1 if quantity_wanted >= 3 else 0
    over_cap = max(1, math.ceil(quantity_wanted * 0.5))
    kpi_overdelivery_bonus_per_head = max(250, round(price_per_head * (0.18 if is_black else 0.12)))
    kpi_deadline_bonus_money = round(price_per_head * quantity_wanted * (0.08 if is_black else 0.05))
    kpi_deadline_bonus_reputation = 1 if quantity_wanted >= 2 else 0
    quality_suffix = "" if min_quality == "any" else f" качеством не ниже {min_quality}"
    rep_suffix = f" и +{kpi_deadline_bonus_reputation} реп." if kpi_deadline_bonus_reputation else ""
    description = (
        f"Клиент: {buyer['blurb']} — база в {country} ({region_name}), {tier_blurb}. "
        f"Предлагает {format_money(price_per_head)} за одного пленного, нужно {quantity_wanted} чел.{quality_suffix}. "
        f"KPI: дедлайн нед. {week + weeks_remaining}, перевыполнение до +{over_cap} за +{format_money(kpi_overdelivery_bonus_per_head)}/гол., "
        f"закрытие в срок +{format_money(kpi_deadline_bonus_money)}{rep_suffix}. Срыв: штраф {format_money(failure_penalty)}."
    )

    return SlaveBuyerContract(
        id="slavecontract_" + to_base36(math.floor(random() * 1e15)),
        channel=channel,
        buyerName=buyer_name,
        buyerType=buyer["type"],
        title=buyer["title"],
        description=description,
        regionId=region_id,
        regionName=region_name,
        quantityWanted=quantity_wanted,
        quantityDelivered=0,
        minQuality=min_quality,
        pricePerHead=price_per_head,
        demandTier=tier,
        sourcePriceBenchmark=source_price_benchmark,
        rewardReputation=(math.floor(quantity_wanted * 1.5) if is_black else quantity_wanted * 3) + completion_bonus_reputation,
        riskReputation=quantity_wanted * 3 if is_black else quantity_wanted * 2,
        riskPercent=(math.floor(random() * 25) + 20) if is_black else (math.floor(random() * 15) + 5),
        startWeek=week,
        termWeeks=weeks_remaining,
        failurePenalty=failure_penalty,
        completionBonusReputation=completion_bonus_reputation,
        deadlineWeek=week + weeks_remaining,
        quantityOverDelivered=0,
        kpiOverdeliveryBonusPerHead=kpi_overdelivery_bonus_per_head,
        kpiDeadlineBonusReputation=kpi_deadline_bonus_reputation,
        kpiDeadlineBonusMoney=kpi_deadline_bonus_money,
        kpiBonusPaid=False,
        weeksRemaining=weeks_remaining,
        status="active",
    )


def eligibleSlaves(roster: list[Character], contract: SlaveBuyerContract) -> list[Character]:  # noqa: N802
    if not isinstance(roster, list):
        return []
    return [c for c in roster if c and c.isSlave and meetsQualityRequirement(c, contract.minQuality)]


def contractOverdeliveryCap(contract: SlaveBuyerContract) -> int:  # noqa: N802
    return max(1, math.ceil(max(1, _num(contract.quantityWanted, 1)) * 0.5))


@dataclass(slots=True)
class ContractKpiReward:
    money: float
    reputation: float
    deadlineMet: bool  # noqa: N815
    overDelivered: int  # noqa: N815


@dataclass(slots=True)
class ClaimKpiResult:
    contract: SlaveBuyerContract
    reward: ContractKpiReward | None


def claimContractKpi(contract: SlaveBuyerContract, currentWeek: int) -> ClaimKpiResult:  # noqa: N802
    wanted = max(1, math.floor(_num(contract.quantityWanted, 1)))
    delivered = max(0, math.floor(_num(contract.quantityDelivered)))
    if delivered < wanted or contract.kpiBonusPaid or contract.status == "failed":
        return ClaimKpiResult(contract, None)
    deadline: float
    if contract.deadlineWeek is not None:
        deadline = math.floor(_num(contract.deadlineWeek))
    elif contract.startWeek is not None and contract.termWeeks is not None:
        deadline = math.floor(_num(contract.startWeek)) + math.floor(_num(contract.termWeeks))
    else:
        deadline = math.inf
    deadline_met = currentWeek <= deadline
    over = max(0, math.floor(_num(contract.quantityOverDelivered)))
    over_per_head = max(0, math.floor(_num(contract.kpiOverdeliveryBonusPerHead)))
    deadline_money = max(0, math.floor(_num(contract.kpiDeadlineBonusMoney))) if deadline_met else 0
    deadline_rep = max(0, math.floor(_num(contract.kpiDeadlineBonusReputation))) if deadline_met else 0
    money = round(deadline_money + over * over_per_head)
    return ClaimKpiResult(
        replace(contract, kpiBonusPaid=True),
        ContractKpiReward(money, deadline_rep, deadline_met, over),
    )


@dataclass(slots=True)
class DeliverResult:
    contract: SlaveBuyerContract
    deliveredIds: list[str]  # noqa: N815
    overdelivery: int


def deliverSlaves(  # noqa: N802
    contract: SlaveBuyerContract,
    roster: list[Character],
    allowOverdelivery: bool = False,  # noqa: N803
) -> DeliverResult:
    wanted = max(1, math.floor(_num(contract.quantityWanted, 1)))
    delivered_base = max(0, math.floor(_num(contract.quantityDelivered)))
    over_base = max(0, math.floor(_num(contract.quantityOverDelivered)))
    delivered_wanted = min(wanted, delivered_base)
    need_wanted = max(0, wanted - delivered_wanted)
    cap = contractOverdeliveryCap(replace(contract, quantityWanted=wanted))
    allow_over = allowOverdelivery and delivered_wanted >= wanted and over_base < cap
    need_over = max(0, cap - over_base) if allow_over else 0
    need = need_wanted if need_wanted > 0 else need_over
    if need <= 0:
        status: ContractStatus = ("failed" if contract.status == "failed" else "completed") if delivered_wanted >= wanted else contract.status
        return DeliverResult(
            replace(contract, quantityWanted=wanted, quantityDelivered=delivered_wanted,
                    quantityOverDelivered=min(cap, over_base), status=status),
            [], 0,
        )

    eligible = eligibleSlaves(roster, contract)[:need]
    delivered_ids = [c.id for c in eligible]
    next_wanted_delivered = min(wanted, delivered_wanted + (len(delivered_ids) if need_wanted > 0 else 0))
    over_added = 0 if need_wanted > 0 else len(delivered_ids)
    next_over = min(cap, over_base + over_added)
    delivered = replace(contract, quantityWanted=wanted, quantityDelivered=next_wanted_delivered, quantityOverDelivered=next_over)
    if next_wanted_delivered >= wanted:
        delivered.status = "failed" if contract.status == "failed" else "completed"
    return DeliverResult(delivered, delivered_ids, over_added)


@dataclass(slots=True)
class CaravanRegionFlow:
    regionId: str  # noqa: N815
    regionName: str  # noqa: N815
    caravansDelivered: int  # noqa: N815


@dataclass(slots=True)
class TradeSupplyContract:
    id: str
    channel: str
    regionId: str  # noqa: N815
    regionName: str  # noqa: N815
    buyerName: str  # noqa: N815
    title: str
    description: str
    caravansDelivered: int  # noqa: N815
    pricePerHead: float  # noqa: N815
    weeklyQuantity: int  # noqa: N815
    quality: SlaveQuality
    signed: bool
    startWeek: int  # noqa: N815
    termWeeks: int  # noqa: N815
    weeksRemaining: int  # noqa: N815
    purchasedThisWeek: int  # noqa: N815
    totalPurchased: int  # noqa: N815
    totalSpent: float  # noqa: N815
    status: Literal["active", "completed"]
    supplyRiskPercent: float | None = None  # noqa: N815
    lastRiskReason: str | None = None  # noqa: N815


SUPPLY_CONTRACT_MIN_CARAVANS = 5
SUPPLY_CONTRACT_MAX_CARAVANS = 15

SUPPLY_REGION_SELLERS: list[dict[str, str]] = [
    {"type": "Региональный торговый дом", "blurb": "торговый дом, связанный с караванными путями, готовый уступить часть своего живого товара со складов"},
    {"type": "Консорциум плантаций", "blurb": "консорциум плантаций, распродающий излишки рабочей силы после расширения маршрутов"},
    {"type": "Гильдия караванщиков", "blurb": "гильдия караванщиков, открывающая свои пены в счёт за открытые маршруты"},
]


def detectCaravanSupplyTriggers(caravans: list[dict[str, str]]) -> list[CaravanRegionFlow]:  # noqa: N802
    arrived_by_region: dict[str, int] = {}
    for caravan in caravans:
        if caravan.get("status") != "completed":
            continue
        dest = caravan.get("destRegion", "")
        arrived_by_region[dest] = arrived_by_region.get(dest, 0) + 1

    flows: list[CaravanRegionFlow] = []
    for region_name, count in arrived_by_region.items():
        if count < SUPPLY_CONTRACT_MIN_CARAVANS:
            continue
        region_id = regionNameToId(region_name)
        if not region_id:
            continue
        flows.append(CaravanRegionFlow(region_id, region_name, min(SUPPLY_CONTRACT_MAX_CARAVANS, count)))
    flows.sort(key=lambda f: f.caravansDelivered, reverse=True)
    return flows


def generateTradeSupplyContract(  # noqa: N802
    flow: CaravanRegionFlow,
    week: int,
    activeContractsCount: int = 0,  # noqa: N803
    effects: MarketImprovementEffects = NO_MARKET_EFFECTS,
) -> TradeSupplyContract:
    tier = demandTier(flow.regionId)
    seller = _pick(SUPPLY_REGION_SELLERS, random.random)
    term_weeks = min(12, 4 + math.floor(flow.caravansDelivered / 3))
    weekly_quantity = max(1, round(flow.caravansDelivered / 5) + (1 if tier == "high" else 0))
    if activeContractsCount > 2:
        weekly_quantity += math.floor(random.random() * 4) + 2
    quality_roll = random.random()
    quality: SlaveQuality
    if tier == "high":
        quality = "medium" if quality_roll < 0.4 else "high" if quality_roll < 0.9 else "legendary"
    elif tier == "medium":
        quality = "low" if quality_roll < 0.6 else "medium"
    else:
        quality = "low"
    discount = min(0.5, min(0.3, 0.08 + flow.caravansDelivered * 0.014) + effects.supplyDiscountBonus)
    price_per_head = round(regionalSlavePrice(flow.regionId, quality) * (1 - discount))
    region_name = _region_label(flow.regionId)
    caravans_delivered = max(0, math.floor(_num(flow.caravansDelivered)))
    supply_risk_percent = max(2, min(45, 24 - math.floor(caravans_delivered / 2) - round(effects.supplyDiscountBonus * 100 * 0.2)))
    return TradeSupplyContract(
        id="supplycontract_" + to_base36(math.floor(random.random() * 1e15))[:7],
        channel="market",
        regionId=flow.regionId,
        regionName=region_name,
        buyerName=seller["type"],
        title=f"Поставка рабов из региона: {region_name}",
        description=(
            f"Караваны вышли на {region_name} крупной партией ({caravans_delivered} прибыли за неделю) — {seller['blurb']}. "
            f"Регион открывает вам поставку на {term_weeks} нед.: можно выкупать до {weekly_quantity} пленник(ов) в неделю "
            f"качеством «{quality}» по {format_money(price_per_head)} за голову (скидка партнёра {round(discount * 100)}%)."
        ),
        caravansDelivered=caravans_delivered,
        pricePerHead=price_per_head,
        weeklyQuantity=weekly_quantity,
        quality=quality,
        signed=False,
        startWeek=week,
        termWeeks=term_weeks,
        weeksRemaining=term_weeks,
        purchasedThisWeek=0,
        totalPurchased=0,
        totalSpent=0,
        supplyRiskPercent=supply_risk_percent,
        status="active",
    )


@dataclass(slots=True)
class SupplyRisk:
    percent: float
    reason: str


@dataclass(slots=True)
class SupplyRiskContext:
    logisticsHealth: float | None = None  # noqa: N815
    securityLevel: float | None = None  # noqa: N815
    effects: MarketImprovementEffects | None = None


def supplyContractRisk(contract: TradeSupplyContract, ctx: SupplyRiskContext | None = None) -> SupplyRisk:  # noqa: N802
    ctx = ctx or SupplyRiskContext()
    effects = ctx.effects or NO_MARKET_EFFECTS
    base = max(2, min(45, _num(contract.supplyRiskPercent if contract.supplyRiskPercent is not None else (22 - min(12, math.floor((contract.caravansDelivered or 0) / 2))))))
    health = max(0, min(100, _num(ctx.logisticsHealth if ctx.logisticsHealth is not None else 65)))
    sec = max(0, min(100, _num(ctx.securityLevel if ctx.securityLevel is not None else 40)))
    health_penalty = round(max(0, 70 - health) * 0.18)
    sec_bonus = round(sec * 0.12)
    market_bonus = round((_num(effects.supplyDiscountBonus) * 100) * 0.25 + _num(effects.riskReduction) * 0.35)
    percent = max(0, min(80, base + health_penalty - sec_bonus - market_bonus))
    health_part = f"+{health_penalty}%" if health_penalty > 0 else "ок"
    reason = f"срыв {percent}%: база {base}%, логистика/здоровье {health_part}, безопасность −{sec_bonus}%, рынок −{market_bonus}%"
    return SupplyRisk(percent, reason)


def signTradeSupplyContract(contract: TradeSupplyContract, ctx: SupplyRiskContext | None = None) -> TradeSupplyContract:  # noqa: N802
    if contract.status != "active" or contract.signed:
        return contract
    if ctx is not None:
        risk = supplyContractRisk(contract, ctx)
        return replace(contract, signed=True, supplyRiskPercent=risk.percent, lastRiskReason=risk.reason)
    return replace(contract, signed=True)


@dataclass(slots=True)
class BuySupplyResult:
    contract: TradeSupplyContract
    bought: list[Character]
    cost: float
    disrupted: bool
    riskPercent: float  # noqa: N815
    reason: str


def buyFromSupplyContract(  # noqa: N802
    contract: TradeSupplyContract,
    funds: float,
    week: int,
    requested: int | None = None,
    ctx: SupplyRiskContext | None = None,
) -> BuySupplyResult:
    if requested is None:
        requested = contract.weeklyQuantity - contract.purchasedThisWeek
    risk = supplyContractRisk(contract, ctx)
    if contract.status != "active" or not contract.signed:
        return BuySupplyResult(contract, [], 0, False, risk.percent, risk.reason)

    if risk.percent > 0 and random.random() * 100 < risk.percent:
        return BuySupplyResult(
            replace(contract, purchasedThisWeek=contract.weeklyQuantity, lastRiskReason=risk.reason, supplyRiskPercent=risk.percent),
            [], 0, True, risk.percent, risk.reason,
        )

    room = max(0, contract.weeklyQuantity - contract.purchasedThisWeek)
    affordable = math.floor(funds / max(1, contract.pricePerHead))
    quantity = max(0, min(room, affordable, math.floor(requested)))
    if quantity <= 0:
        return BuySupplyResult(replace(contract, lastRiskReason=risk.reason, supplyRiskPercent=risk.percent), [], 0, False, risk.percent, risk.reason)

    bought: list[Character] = []
    for _ in range(quantity):
        slave = generateSlaveCharacter(SlaveCharacterParams(regionId=contract.regionId, quality=contract.quality, origin=f"supply_contract:{contract.regionId}"))
        bought.append(replace(slave, acquiredWeek=week, assignedVenue="unassigned"))

    cost = quantity * contract.pricePerHead
    return BuySupplyResult(
        replace(contract, purchasedThisWeek=contract.purchasedThisWeek + quantity,
                totalPurchased=contract.totalPurchased + quantity, totalSpent=contract.totalSpent + cost,
                lastRiskReason=risk.reason, supplyRiskPercent=risk.percent),
        bought, cost, False, risk.percent, risk.reason,
    )


@dataclass(slots=True)
class CaptiveLotOffer:
    id: str
    regionId: str  # noqa: N815
    regionName: str  # noqa: N815
    quality: SlaveQuality
    quantity: int
    cost: float
    pricePerHead: float  # noqa: N815


def generateCaptiveLotOffer(effects: MarketImprovementEffects = NO_MARKET_EFFECTS) -> CaptiveLotOffer:  # noqa: N802
    region_id = _pick(LOW_DEMAND_REGIONS, random.random) if random.random() < 0.6 else _pick(MID_DEMAND_REGIONS, random.random)
    region_id = str(region_id)
    quality_roll = random.random()
    quality: SlaveQuality
    if quality_roll < 0.5:
        quality = "low"
    elif quality_roll < 0.85:
        quality = "medium"
    elif quality_roll < 0.98:
        quality = "high"
    else:
        quality = "legendary"
    quantity = math.floor(random.random() * 2) + 1
    price_per_head = regionalSlavePrice(region_id, quality)
    cost = round(price_per_head * quantity * 0.85 * effects.lotCostMultiplier)
    return CaptiveLotOffer(
        id="lot_" + to_base36(math.floor(random.random() * 1e15))[:7],
        regionId=region_id, regionName=_region_label(region_id), quality=quality,
        quantity=quantity, cost=cost, pricePerHead=price_per_head,
    )


@dataclass(slots=True)
class BuyerStanding:
    buyerType: str  # noqa: N815
    reputation: float
    scandals: float
    lockedUntilWeek: float  # noqa: N815
    lastActiveWeek: float | None = None  # noqa: N815


StandingMap = dict[str, BuyerStanding]


def standingTier(standing: float) -> Literal["cold", "neutral", "trusted", "favoured"]:  # noqa: N802
    if standing >= 6:
        return "favoured"
    if standing >= 3:
        return "trusted"
    if standing >= 1:
        return "neutral"
    return "cold"


def maxOrdersForStanding(standing: float) -> int:  # noqa: N802
    tier = standingTier(standing)
    return 3 if tier == "favoured" else 2 if tier == "trusted" else 1


def getStanding(map_: StandingMap | None, buyerType: str) -> BuyerStanding:  # noqa: N802
    if map_ and buyerType in map_:
        return map_[buyerType]
    return BuyerStanding(buyerType, 0, 0, 0)


def applyStandingOutcome(  # noqa: N802
    map_: StandingMap | None,
    buyerType: str,  # noqa: N803
    completed: bool,
    scandal: bool,
    week: int,
    lockWeeks: int = 4,  # noqa: N803
) -> StandingMap:
    next_map: StandingMap = dict(map_ or {})
    current = getStanding(map_, buyerType)
    if scandal:
        next_map[buyerType] = replace(current, reputation=max(0, current.reputation - 3),
                                       scandals=current.scandals + 1, lockedUntilWeek=week + lockWeeks, lastActiveWeek=week)
    elif completed:
        next_map[buyerType] = replace(current, reputation=min(10, current.reputation + 1), lastActiveWeek=week)
    else:
        next_map[buyerType] = replace(current, lastActiveWeek=week)
    return next_map


def decayBuyerStandings(map_: StandingMap | None, week: int, idleWeeks: int = 3) -> StandingMap:  # noqa: N802
    if not map_:
        return {}
    next_map: StandingMap = {}
    for k, s in map_.items():
        last = max(0, _num(s.lastActiveWeek))
        idle = week - last if last > 0 else 0
        drop = 1 if idle >= idleWeeks else 0
        next_map[k] = replace(
            s,
            reputation=max(0, min(10, math.floor(_num(s.reputation) - drop))),
            scandals=max(0, math.floor(_num(s.scandals))),
            lockedUntilWeek=max(0, math.floor(_num(s.lockedUntilWeek))),
            lastActiveWeek=(week if drop else last) if last > 0 else None,
        )
    return next_map


def standingThresholdLabel(standing: float) -> str:  # noqa: N802
    tier = standingTier(standing)
    if tier == "favoured":
        return "favoured (6+): макс. заказы, лучшие условия"
    if tier == "trusted":
        return "trusted (3-5): расширенные заказы"
    if tier == "neutral":
        return "neutral (1-2): базовые заказы"
    return "cold (0): минимальные заказы"


def isBuyerLocked(standing: BuyerStanding | None, week: int) -> bool:  # noqa: N802
    return standing is not None and standing.lockedUntilWeek > week


def effectiveRiskPercent(  # noqa: N802
    contract: SlaveBuyerContract,
    reductionPoints: float = 0,  # noqa: N803
    effects: MarketImprovementEffects = NO_MARKET_EFFECTS,
) -> float:
    if reductionPoints <= 0 and effects.riskReduction <= 0:
        return contract.riskPercent
    return max(0, contract.riskPercent - reductionPoints - effects.riskReduction)


def contractRiskReason(  # noqa: N802
    contract: SlaveBuyerContract,
    reductionPoints: float = 0,  # noqa: N803
    effects: MarketImprovementEffects = NO_MARKET_EFFECTS,
) -> str:
    base = max(0, min(100, _num(contract.riskPercent)))
    legal = max(0, _num(reductionPoints))
    market = max(0, _num(effects.riskReduction))
    eff = max(0, base - legal - market)
    parts = [f"база {base}%"]
    if legal > 0:
        parts.append(f"право/здания −{legal}%")
    if market > 0:
        parts.append(f"рынок −{market}%")
    return f"{eff}% ({', '.join(parts)}) · удар реп. −{max(0, _num(contract.riskReputation))}"


@dataclass(slots=True)
class UnrestAssessment:
    unrestIndex: int  # noqa: N815
    escapeChance: int  # noqa: N815
    atRiskIds: list[str]  # noqa: N815


def _clamp01(v: float) -> float:
    return min(1, max(0, v))


def assessSlaveUnrest(slaves: list[Character], roster: list[Character]) -> UnrestAssessment:  # noqa: N802
    if len(slaves) == 0:
        return UnrestAssessment(0, 0, [])
    crowding = min(1, len(slaves) / 12)
    unrest_sum = 0.0
    at_risk_ids: list[str] = []
    for s in slaves:
        loyalty = s.loyalty
        loyalty_unrest = max(0, 60 - loyalty) / 60
        if s.exhaustionLevel == "Burned Out":
            exhaust_unrest = 0.35
        elif s.exhaustionLevel == "Exhausted":
            exhaust_unrest = 0.22
        elif s.exhaustionLevel == "Tired":
            exhaust_unrest = 0.1
        else:
            exhaust_unrest = 0.0
        if s.healthLevel == "Critical":
            health_unrest = 0.3
        elif s.healthLevel == "Poor":
            health_unrest = 0.18
        elif s.healthLevel == "Fair":
            health_unrest = 0.08
        else:
            health_unrest = 0.0
        if s.assignedVenue in ("trade", "security"):
            venue_exposure = -0.12
        elif s.assignedVenue in ("pleasure_house", "strip_club"):
            venue_exposure = 0.08
        elif s.assignedVenue == "unassigned":
            venue_exposure = -0.04
        else:
            venue_exposure = 0.0

        overseer_bonus = 0.0
        if s.managedBy:
            overseer = next((r for r in roster if r.id == s.managedBy), None)
            if overseer:
                overseer_bonus = -(overseer.skill * 0.0025)

        individual = _clamp01(loyalty_unrest * 0.6 + exhaust_unrest + health_unrest + venue_exposure + overseer_bonus)
        unrest_sum += individual
        chance = round(_clamp01(individual * 0.5 + crowding * 0.15) * 100)
        if chance >= 12:
            at_risk_ids.append(s.id)

    avg_unrest = unrest_sum / len(slaves)
    unrest_index = round(_clamp01(avg_unrest * 0.7 + crowding * 0.3) * 100)
    escape_chance = round(_clamp01(avg_unrest * 0.55 + crowding * 0.2) * 55)
    return UnrestAssessment(unrest_index, escape_chance, at_risk_ids)


def rollSlaveEscapes(  # noqa: N802
    slaves: list[Character],
    escapeChance: float,  # noqa: N803
    securityFactor: float = 1,  # noqa: N803
    random: RandomFn = random.random,  # noqa: A002
) -> list[str]:
    if len(slaves) == 0:
        return []
    escaped: list[str] = []
    for s in slaves:
        loyalty = s.loyalty
        individual_mod = 1 + max(0, 50 - loyalty) / 50 + (0.4 if s.exhaustionLevel == "Burned Out" else 0.2 if s.exhaustionLevel == "Exhausted" else 0)
        chance = _clamp01((escapeChance / 100) * individual_mod * securityFactor)
        if random() < chance:
            escaped.append(s.id)
    return escaped


def applySlaveBreaking(char: Character) -> Character:  # noqa: N802
    new_submission = min(100, char.submission + math.floor(random.random() * 4) + 3)
    new_loyalty = min(100, char.loyalty + math.floor(random.random() * 3) + 1)
    return replace(char, submission=new_submission, loyalty=new_loyalty)


def applyBdsmTraining(char: Character, gain: float) -> Character:  # noqa: N802
    if gain <= 0 or not char.isSlave:
        return char
    new_submission = min(100, char.submission + gain)
    new_loyalty = min(100, char.loyalty + max(1, round(gain / 2)))
    return replace(char, submission=new_submission, loyalty=new_loyalty)


def lifetimeSlaveRevenue(slaves: list[Character]) -> float:  # noqa: N802
    total = 0.0
    for c in slaves:
        stats = c.pleasureStats
        total += (getattr(stats, "totalEarnings", 0) if stats else 0)
    return total


SponsorshipLogoPlacement = Literal["arena_banner", "broadcast_overlay", "team_jersey", "match_ball", "vip_lounge"]

SPONSOR_NAMES = [
    "Apex Dynamics", "Velocity Sports", "Neon Pulse Media", "Ironclad Industries",
    "Shadow Syndicate", "Crimson Capital", "Void Ventures", "Phantom Finance",
    "Titan Tactical", "Zenith Zero", "Obsidian Operations", "Prism Partners",
]

PLACEMENT_MULTIPLIERS: dict[str, float] = {
    "arena_banner": 1.0, "broadcast_overlay": 1.3, "team_jersey": 1.5, "match_ball": 1.2, "vip_lounge": 1.8,
}

PLACEMENT_LABELS: dict[str, str] = {
    "arena_banner": "Баннер на арене", "broadcast_overlay": "Наложение на трансляцию",
    "team_jersey": "Форма команды", "match_ball": "Мяч/снаряд матча", "vip_lounge": "VIP-лаунж",
}


@dataclass(slots=True)
class SponsorshipContract:
    id: str
    sponsorName: str  # noqa: N815
    logoPlacement: SponsorshipLogoPlacement  # noqa: N815
    weeklyPayout: float  # noqa: N815
    durationWeeks: int  # noqa: N815
    weeksRemaining: int  # noqa: N815
    arenaImpressions: int  # noqa: N815
    status: Literal["offered", "active", "completed", "cancelled"]
    signedWeek: int  # noqa: N815
    minArenaRank: int | None = None  # noqa: N815
    weeklyReputationBonus: float | None = None  # noqa: N815


def _pick_sponsor() -> str:
    return SPONSOR_NAMES[math.floor(random.random() * len(SPONSOR_NAMES))]


def _pick_placement(rank: float) -> SponsorshipLogoPlacement:
    placements: list[SponsorshipLogoPlacement] = ["arena_banner", "broadcast_overlay", "team_jersey", "match_ball", "vip_lounge"]
    available = placements[: min(len(placements), 1 + math.floor(rank / 5))]
    return available[math.floor(random.random() * len(available))]


def generateSponsorshipOffer(arenaRank: float, weeklyMatches: float, week: int) -> SponsorshipContract:  # noqa: N802
    sponsor_name = _pick_sponsor()
    placement = _pick_placement(arenaRank)
    base_payout = 500 + arenaRank * 200 + weeklyMatches * 50
    multiplier = PLACEMENT_MULTIPLIERS[placement]
    weekly_payout = round(base_payout * multiplier)
    duration_weeks = 4 + math.floor(random.random() * 5) + math.floor(arenaRank / 10)
    impressions = round((10000 + arenaRank * 5000 + weeklyMatches * 2000) * multiplier)
    min_arena_rank = max(1, math.floor(arenaRank - 2))
    return SponsorshipContract(
        id=f"sponsor_{int(time.time() * 1000)}_{to_base36(math.floor(random.random() * 1e15))[:7]}",
        sponsorName=sponsor_name, logoPlacement=placement, weeklyPayout=weekly_payout,
        durationWeeks=duration_weeks, weeksRemaining=duration_weeks, arenaImpressions=impressions,
        status="offered", signedWeek=week, minArenaRank=min_arena_rank,
        weeklyReputationBonus=math.floor(arenaRank / 10),
    )


def acceptSponsorship(contracts: list[SponsorshipContract], id: str) -> list[SponsorshipContract]:  # noqa: A002, N802
    return [
        replace(c, status="active", weeksRemaining=c.durationWeeks) if c.id == id and c.status == "offered" else c
        for c in contracts
    ]


def rejectSponsorship(contracts: list[SponsorshipContract], id: str) -> list[SponsorshipContract]:  # noqa: A002, N802
    return [c for c in contracts if not (c.id == id and c.status == "offered")]


@dataclass(slots=True)
class SponsorshipAdvance:
    contracts: list[SponsorshipContract]
    expired: list[SponsorshipContract]
    revenue: float
    reputationBonus: float  # noqa: N815


def advanceSponsorshipWeek(contracts: list[SponsorshipContract], currentArenaRank: float, _week: int) -> SponsorshipAdvance:  # noqa: N802
    total_revenue = 0.0
    total_rep_bonus = 0.0
    expired: list[SponsorshipContract] = []
    active: list[SponsorshipContract] = []
    for contract in contracts:
        if contract.status == "offered":
            active.append(contract)
            continue
        if contract.status != "active":
            active.append(contract)
            continue
        if currentArenaRank < (contract.minArenaRank or 1):
            expired.append(replace(contract, status="cancelled"))
            continue
        total_revenue += contract.weeklyPayout
        total_rep_bonus += contract.weeklyReputationBonus or 0
        next_weeks_remaining = contract.weeksRemaining - 1
        if next_weeks_remaining <= 0:
            expired.append(replace(contract, weeksRemaining=0, status="completed"))
            continue
        active.append(replace(contract, weeksRemaining=next_weeks_remaining))
    return SponsorshipAdvance(active, expired, total_revenue, total_rep_bonus)


def shouldOfferSponsorship(arenaRank: float, weeklyMatches: float, existingActive: int, existingOffers: int = 0) -> bool:  # noqa: N802
    if existingActive >= 3:
        return False
    if existingOffers >= 2:
        return False
    base_chance = 0.3
    rank_bonus = min(0.25, arenaRank * 0.02)
    activity_bonus = min(0.2, weeklyMatches * 0.03)
    return random.random() < (base_chance + rank_bonus + activity_bonus)