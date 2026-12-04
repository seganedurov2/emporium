"""Auction house — port of ``src/auctionHouseEngine.ts``.

Goods, character and progression lots are appraised, inspected (counterfeits hide
until revealed), bid on by NPC houses and sold. Character lots require player
consent via the administrator. Pure over an ``AuctionHouseState``.
"""

from __future__ import annotations

import random as _random
from collections.abc import Callable
from dataclasses import dataclass, field, replace

from emporium_core.currency import format_money
from emporium_core.engines.pleasure_house import PLEASURE_HOUSE_UPGRADES
from emporium_core.expansion_types import AuxiliaryBuildingState, Employee
from emporium_core.game_types import Caravan, Character

RandomFn = Callable[[], float]

LotAuthenticity = str
InspectionVerdict = str
AuctionSaleChannel = str
LotInterest = str

DEFAULT_AUCTIONEER_PERSONA = {
    "id": "talia", "name": "Талия", "title": "Аукционист",
    "tagline": "Ведёт торги после закрытия лавки и объявляет цену дома.",
}

AUCTION_INSPECTION_BALANCE = {
    "freeChargesPerWeek": 2, "baseConfidence": 35, "appraiserConfidenceBonus": 35,
    "counterfeitChance": 0.06, "riskyCounterfeitChance": 0.16,
    "counterfeitSalePenaltyPct": 0.5, "undisclosedScandalReputation": 4,
    "undisclosedScandalFundsPct": 0.1, "junkyardBulkRate": 0.3, "junkyardUnlockCount": 3,
}

AUCTION_HOUSE_ADMINISTRATOR = "Тимур Астори"
AUCTION_SALE_CONSENT_LIMIT = 50
AUCTION_SALES_HISTORY_LIMIT = 12
AUTO_APPRAISER_NAME = "Автоматическая оценка"

AUCTION_PROGRESSION_BALANCE = {
    "arrivalChance": 0.12, "minPrice": 50_000, "maxPrice": 200_000, "pointsPerItem": 1,
}

PROGRESSION_ITEM_NAMES = {
    "bdsm_services": "Комплект БДСМ-оборудования премиум-класса",
    "fetish_services": "Коллекция фетиш-реквизита",
    "alcohol_service": "Поставка винтажных алкоголя",
    "room_upgrades": "Набор мебели для номеров люкс",
}

GOODS_CATALOG = [
    {"productName": "Шёлковая ткань", "category": "Текстиль"},
    {"productName": "Партия специй", "category": "Пряности"},
    {"productName": "Фарфоровая посуда", "category": "Керамика"},
    {"productName": "Резные изделия", "category": "Ремесло"},
    {"productName": "Лекарственные травы", "category": "Медикаменты"},
    {"productName": "Тонкое стекло", "category": "Стекло"},
    {"productName": "Металлические инструменты", "category": "Инструменты"},
    {"productName": "Крашеная шерсть", "category": "Текстиль"},
]


@dataclass(frozen=True, slots=True)
class NpcBidder:
    id: str
    name: str
    aggression: float
    interest: LotInterest


NPC_AUCTION_BIDDERS: list[NpcBidder] = [
    NpcBidder("npc_meridian", "Торговый дом «Меридиан»", 0.22, "goods"),
    NpcBidder("npc_three_masts", "Судоходный консорциум «Три мачи»", 0.18, "goods"),
    NpcBidder("npc_east_gates", "Оптовый рынок «Восточные ворота»", 0.15, "goods"),
    NpcBidder("npc_lorin", "Двор «Лорин»", 0.25, "characters"),
    NpcBidder("npc_collector", "Частный коллекционер", 0.35, "characters"),
    NpcBidder("npc_shadows", "Черный рынок «Тени»", 0.20, "characters"),
    NpcBidder("npc_aurum", "Инвестиционный фонд «Аурум»", 0.12, "all"),
]


@dataclass(slots=True)
class AuctionLot:
    id: str
    productName: str  # noqa: N815
    category: str
    appraisedBy: str  # noqa: N815
    appraisedValue: float  # noqa: N815
    authenticity: LotAuthenticity = "genuine"
    revealedAuthenticity: bool = False  # noqa: N815
    quantity: int = 1
    caravanId: str = ""  # noqa: N815
    caravanName: str = ""  # noqa: N815
    arrivalWeek: int = 1  # noqa: N815
    characterId: str | None = None  # noqa: N815
    gender: str = "women"
    assignedVenue: str = "unassigned"  # noqa: N815
    isSlave: bool = False  # noqa: N815
    targetTrack: str | None = None  # noqa: N815
    trackName: str = ""  # noqa: N815


@dataclass(slots=True)
class AuctionSale(AuctionLot):
    soldWeek: int = 1  # noqa: N815
    saleProceeds: float = 0  # noqa: N815
    auctioneerBonusPercent: float = 0  # noqa: N815
    winningNpcBidder: str | None = None  # noqa: N815
    npcWinningBid: float | None = None  # noqa: N815
    saleChannel: AuctionSaleChannel = "auction"  # noqa: N815
    revealedCounterfeit: bool = False  # noqa: N815


@dataclass(slots=True)
class SaleConsentRequest:
    lotId: str  # noqa: N815
    lotName: str  # noqa: N815
    characterId: str  # noqa: N815
    isSlave: bool  # noqa: N815
    category: str
    appraisedValue: float  # noqa: N815
    requestedWeek: int  # noqa: N815
    administratorName: str  # noqa: N815


@dataclass(slots=True)
class LotInspection:
    lotId: str  # noqa: N815
    week: int
    inspectorName: str  # noqa: N815
    verdict: InspectionVerdict
    confidence: float
    revealedCounterfeit: bool  # noqa: N815


@dataclass(slots=True)
class AuctionHouseState:
    pendingLots: list[AuctionLot] = field(default_factory=list)  # noqa: N815
    recentSales: list[AuctionSale] = field(default_factory=list)  # noqa: N815
    pendingSaleConsents: list[SaleConsentRequest] = field(default_factory=list)  # noqa: N815
    inspections: list[LotInspection] = field(default_factory=list)
    inspectWeek: int = 1  # noqa: N815
    inspectChargesUsed: int = 0  # noqa: N815


@dataclass(slots=True)
class GoodsSaleQuote:
    appraisedValue: float  # noqa: N815
    auctioneerBonusPercent: float  # noqa: N815
    saleProceeds: float  # noqa: N815


@dataclass(slots=True)
class AuctionHouseStaff:
    auctioneer: Employee | None
    appraiser: Employee | None
    buildingLevel: int  # noqa: N815


@dataclass(slots=True)
class NpcAuctionResult:
    finalProceeds: float  # noqa: N815
    npcBidCount: int  # noqa: N815
    npcInterest: list[str]  # noqa: N815
    winningNpcBidder: str | None = None  # noqa: N815
    npcWinningBid: float | None = None  # noqa: N815


@dataclass(slots=True)
class ValuationAnnouncement:
    speaker: str
    name: str
    price: float
    text: str


@dataclass(slots=True)
class AuctionSaleResult:
    state: AuctionHouseState
    sale: AuctionSale | None
    reputationDelta: float | None = None  # noqa: N815
    fundsDelta: float | None = None  # noqa: N815
    scandal: str | None = None


def createEmptyAuctionHouse() -> AuctionHouseState:  # noqa: N802
    return AuctionHouseState()


def _is_progression(lot: AuctionLot) -> bool:
    return lot.category == "Прогрессия"


def _is_character(lot: AuctionLot) -> bool:
    return lot.characterId is not None


def createGoodsLot(  # noqa: N802
    caravan: Caravan, arrivalWeek: int, random: RandomFn | None = None,
    appraiser: Employee | None = None,
    counterfeitChance: float = AUCTION_INSPECTION_BALANCE["counterfeitChance"],
) -> AuctionLot:
    import math
    rng = random or _random.random
    catalog_index = min(len(GOODS_CATALOG) - 1, math.floor(rng() * len(GOODS_CATALOG)))
    product = GOODS_CATALOG[catalog_index]
    authenticity = "counterfeit" if rng() < max(0, min(1, counterfeitChance)) else "genuine"
    appraised_by = (
        appraiser.name
        if appraiser and appraiser.status == "active" and appraiser.specialty == "appraiser"
        else AUTO_APPRAISER_NAME
    )
    return AuctionLot(
        id=f"goods_{caravan.id}_{arrivalWeek}", productName=product["productName"],
        category=product["category"], appraisedBy=appraised_by,
        appraisedValue=max(0, round(caravan.potentialProfit or 0)),
        authenticity=authenticity, revealedAuthenticity=False,
        quantity=1 + math.floor(rng() * 4), caravanId=caravan.id,
        caravanName=caravan.name, arrivalWeek=max(1, math.floor(arrivalWeek)),
    )


def createCharacterLot(character: Character, appraiser: Employee | None = None) -> AuctionLot:  # noqa: N802
    appraised_by = (
        appraiser.name
        if appraiser and appraiser.status == "active" and appraiser.specialty == "appraiser"
        else AUTO_APPRAISER_NAME
    )
    return AuctionLot(
        id=f"char_{character.id}", productName=character.name,
        category="Раб" if character.isSlave else "Сотрудник", appraisedBy=appraised_by,
        appraisedValue=max(0, round(character.price or 0)), characterId=character.id,
        gender=character.gender, assignedVenue=character.assignedVenue or "unassigned",
        isSlave=bool(character.isSlave),
    )


def createProgressionLot(caravan: Caravan, arrivalWeek: int, targetTrack: str, random: RandomFn | None = None) -> AuctionLot:  # noqa: N802
    import math
    rng = random or _random.random
    bal = AUCTION_PROGRESSION_BALANCE
    price = bal["minPrice"] + math.floor(rng() * (bal["maxPrice"] - bal["minPrice"]))
    return AuctionLot(
        id=f"prog_{caravan.id}_{arrivalWeek}", productName=PROGRESSION_ITEM_NAMES[targetTrack],
        category="Прогрессия", appraisedBy=AUTO_APPRAISER_NAME,
        appraisedValue=max(0, round(price)), authenticity="genuine",
        revealedAuthenticity=False, targetTrack=targetTrack,
        trackName=PLEASURE_HOUSE_UPGRADES[targetTrack].name,  # type: ignore[index]
        caravanId=caravan.id, caravanName=caravan.name,
        arrivalWeek=max(1, math.floor(arrivalWeek)),
    )


def shouldSpawnProgressionItem(random: RandomFn | None = None) -> bool:  # noqa: N802
    rng = random or _random.random
    return rng() < AUCTION_PROGRESSION_BALANCE["arrivalChance"]


def countProgressionItems(state: AuctionHouseState) -> int:  # noqa: N802
    return sum(1 for lot in state.pendingLots if _is_progression(lot))


def isProgressionLot(lot: AuctionLot) -> bool:  # noqa: N802
    return _is_progression(lot)


def _sale_from_lot(lot: AuctionLot, **meta: object) -> AuctionSale:
    return AuctionSale(
        id=lot.id, productName=lot.productName, category=lot.category,
        appraisedBy=lot.appraisedBy, appraisedValue=lot.appraisedValue,
        authenticity=lot.authenticity, revealedAuthenticity=lot.revealedAuthenticity,
        quantity=lot.quantity, caravanId=lot.caravanId, caravanName=lot.caravanName,
        arrivalWeek=lot.arrivalWeek, characterId=lot.characterId, gender=lot.gender,
        assignedVenue=lot.assignedVenue, isSlave=lot.isSlave, targetTrack=lot.targetTrack,
        trackName=lot.trackName, **meta,  # type: ignore[arg-type]
    )


def sellProgressionLot(state: AuctionHouseState, lotId: str, week: int) -> tuple[AuctionHouseState, AuctionSale | None]:  # noqa: N802
    import math
    lot = next((i for i in state.pendingLots if i.id == lotId), None)
    if lot is None or not _is_progression(lot):
        return state, None
    sold_week = max(1, math.floor(week))
    sale = _sale_from_lot(
        lot, soldWeek=sold_week, saleProceeds=max(0, round(lot.appraisedValue)),
        auctioneerBonusPercent=0, saleChannel="auction", revealedCounterfeit=False,
    )
    new_state = replace(
        state,
        pendingLots=[i for i in state.pendingLots if i.id != lotId],
        recentSales=([sale, *state.recentSales])[:AUCTION_SALES_HISTORY_LIMIT],
    )
    return new_state, sale


def getAuctionHouseStaff(buildings: list[AuxiliaryBuildingState], employees: list[Employee]) -> AuctionHouseStaff:  # noqa: N802
    building = next((b for b in buildings if b.id == "auction_house"), None)
    if building is None or building.level <= 0:
        return AuctionHouseStaff(None, None, 0)
    assigned = set(building.assignedEmployeeIds)
    active = [
        e for e in employees
        if e.status == "active" and e.assignedBuildingId == "auction_house" and e.id in assigned
    ]
    auctioneer = next((e for e in active if e.specialty == "auctioneer"), None)
    appraiser = next((e for e in active if e.specialty == "appraiser"), None)
    return AuctionHouseStaff(auctioneer, appraiser, building.level)


def quoteAuctionLot(lot: AuctionLot, auctioneer: Employee | None = None, auctioneerSaleBonus: float = 0) -> GoodsSaleQuote:  # noqa: N802
    import math
    eligible = bool(
        auctioneer and auctioneer.status == "active" and auctioneer.specialty == "auctioneer"
        and auctioneer.assignedBuildingId == "auction_house" and auctioneerSaleBonus > 0
    )
    bonus = min(15, max(0, math.floor(auctioneerSaleBonus))) if eligible else 0
    appraised = max(0, math.floor(lot.appraisedValue or 0))
    return GoodsSaleQuote(appraised, bonus, round(appraised * (100 + bonus) / 100))


quoteGoodsSale = quoteAuctionLot


def valuationMismatch(marketValue: float, appraisedValue: float) -> bool:  # noqa: N802
    return abs(round(marketValue) - round(appraisedValue)) >= 1


def auctioneerDisplayName(auctioneer: Employee | None) -> str:  # noqa: N802
    if auctioneer and auctioneer.status == "active" and auctioneer.specialty == "auctioneer":
        return auctioneer.name
    return DEFAULT_AUCTIONEER_PERSONA["name"]


def buildValuationAnnouncements(  # noqa: N802
    lot: AuctionLot, marketValue: float, appraiser: Employee | None,
    auctioneer: Employee | None, auctioneerSaleBonus: float = 0, saleConfirmed: bool = True,
) -> list[ValuationAnnouncement]:
    quote = quoteAuctionLot(lot, auctioneer, auctioneerSaleBonus)
    appraiser_name = (
        appraiser.name
        if appraiser and appraiser.status == "active" and appraiser.specialty == "appraiser"
        else AUTO_APPRAISER_NAME
    )
    auctioneer_name = auctioneerDisplayName(auctioneer)
    market = max(0, round(marketValue))
    closing = "Продажа подтверждена." if saleConfirmed else "Лот выставлен."
    return [
        ValuationAnnouncement(
            "appraiser", appraiser_name, quote.appraisedValue,
            f"Оценщик {appraiser_name}: рыночная оценка {format_money(market)} не совпадает с оценкой аукционного дома {format_money(quote.appraisedValue)}. Моя цена: {format_money(quote.appraisedValue)}.",
        ),
        ValuationAnnouncement(
            "auctioneer", auctioneer_name, quote.saleProceeds,
            f"Аукционист {auctioneer_name}: прямая/рыночная цена {format_money(market)}, моя цена аукциона за «{lot.productName}» — {format_money(quote.saleProceeds)}"
            + (f" (бонус аукциониста +{quote.auctioneerBonusPercent}%)" if quote.auctioneerBonusPercent else "")
            + f". {closing}",
        ),
    ]


def inspectAuctionLot(  # noqa: N802
    state: AuctionHouseState, lotId: str, week: int, staff: AuctionHouseStaff,
    random: RandomFn | None = None,
) -> tuple[AuctionHouseState, LotInspection | None, str | None]:
    import math
    rng = random or _random.random
    lot = next((i for i in state.pendingLots if i.id == lotId), None)
    if lot is None:
        return state, None, "Лот не найден."

    current_week = max(1, math.floor(week))
    charges_used = state.inspectChargesUsed if state.inspectWeek == current_week else 0
    has_appraiser = bool(staff.appraiser and staff.appraiser.status == "active" and staff.appraiser.specialty == "appraiser")
    bal = AUCTION_INSPECTION_BALANCE
    if not has_appraiser and charges_used >= bal["freeChargesPerWeek"]:
        new_state = replace(state, inspectWeek=current_week, inspectChargesUsed=charges_used)
        return new_state, None, "Лимит бесплатных осмотров на неделю исчерпан. Назначьте оценщика в «Отделе кадров»."

    is_counterfeit = (lot.authenticity or "genuine") == "counterfeit"
    confidence_base = bal["baseConfidence"] + math.floor(rng() * 25) + (bal["appraiserConfidenceBonus"] if has_appraiser else 0)
    confidence = min(100, max(0, confidence_base))
    if is_counterfeit:
        verdict = "counterfeit" if confidence >= 70 else "suspicious" if confidence >= 45 else "unknown"
    else:
        verdict = "genuine" if confidence >= 60 else "unknown"
    revealed = verdict == "counterfeit"
    inspection = LotInspection(
        lotId, current_week, staff.appraiser.name if (has_appraiser and staff.appraiser) else "Полевой осмотр",
        verdict, confidence, revealed,
    )
    pending = [
        replace(i, revealedAuthenticity=True if revealed else i.revealedAuthenticity)
        if i.id == lotId else i
        for i in state.pendingLots
    ]
    inspections = ([inspection, *[e for e in state.inspections if e.lotId != lotId]])[:200]
    new_state = replace(
        state, pendingLots=pending, inspections=inspections, inspectWeek=current_week,
        inspectChargesUsed=charges_used if has_appraiser else charges_used + 1,
    )
    return new_state, inspection, None


def countCounterfeitLots(state: AuctionHouseState) -> int:  # noqa: N802
    return sum(1 for lot in state.pendingLots if (lot.authenticity or "genuine") == "counterfeit")


def getLotInspection(state: AuctionHouseState, lotId: str) -> LotInspection | None:  # noqa: N802
    return next((e for e in state.inspections if e.lotId == lotId), None)


def getLotNpcInterest(lot: AuctionLot) -> list[str]:  # noqa: N802
    lot_type = "characters" if _is_character(lot) else "goods"
    return [b.name for b in NPC_AUCTION_BIDDERS if b.interest in (lot_type, "all")]


def simulateNpcBidding(  # noqa: N802
    lot: AuctionLot, baseProceeds: float, auctionHouseLevel: int, reputation: float,
    random: RandomFn | None = None,
) -> NpcAuctionResult:
    rng = random or _random.random
    lot_type = "characters" if _is_character(lot) else "goods"
    interested = [b for b in NPC_AUCTION_BIDDERS if b.interest in (lot_type, "all")]
    interest_names = [b.name for b in interested]

    if auctionHouseLevel <= 0 or (lot.authenticity == "counterfeit" and lot.revealedAuthenticity):
        return NpcAuctionResult(baseProceeds, 0, interest_names)

    building_multiplier = 1.0 + (auctionHouseLevel - 1) * 0.3
    reputation_boost = reputation / 100 * 0.2
    participation_rate = min(1.0, 0.4 + auctionHouseLevel * 0.15 + reputation / 100 * 0.3)

    winning_bid = 0.0
    winning_bidder: str | None = None
    bid_count = 0
    for bidder in interested:
        if rng() > participation_rate:
            continue
        bid_count += 1
        variance = 0.7 + rng() * 0.6
        bid = round(baseProceeds * (1 + bidder.aggression * building_multiplier * (1 + reputation_boost) * variance))
        if bid > winning_bid:
            winning_bid = bid
            winning_bidder = bidder.name

    if winning_bid > baseProceeds and winning_bidder:
        return NpcAuctionResult(winning_bid, bid_count, interest_names, winning_bidder, winning_bid)
    return NpcAuctionResult(baseProceeds, bid_count, interest_names)


def sellAuctionLot(  # noqa: N802
    state: AuctionHouseState, lotId: str, week: int, auctioneer: Employee | None = None,
    auctioneerSaleBonus: float = 0, auctionHouseLevel: int = 0, reputation: float = 0,
    random: RandomFn | None = None,
) -> AuctionSaleResult:
    import math
    rng = random or _random.random
    lot = next((i for i in state.pendingLots if i.id == lotId), None)
    if lot is None:
        return AuctionSaleResult(state, None)

    if _is_progression(lot):
        sold_week = max(1, math.floor(week))
        sale = _sale_from_lot(
            lot, soldWeek=sold_week, saleProceeds=max(0, round(lot.appraisedValue)),
            auctioneerBonusPercent=0, saleChannel="auction", revealedCounterfeit=False,
        )
        new_state = replace(
            state,
            pendingLots=[i for i in state.pendingLots if i.id != lotId],
            recentSales=([sale, *state.recentSales])[:AUCTION_SALES_HISTORY_LIMIT],
        )
        return AuctionSaleResult(new_state, sale)

    quote = quoteAuctionLot(lot, auctioneer, auctioneerSaleBonus)
    revealed = lot.authenticity == "counterfeit" and lot.revealedAuthenticity is True
    undisclosed = lot.authenticity == "counterfeit" and not lot.revealedAuthenticity
    base = round(quote.saleProceeds * AUCTION_INSPECTION_BALANCE["counterfeitSalePenaltyPct"]) if revealed else quote.saleProceeds
    npc = (
        NpcAuctionResult(base, 0, getLotNpcInterest(lot)) if revealed
        else simulateNpcBidding(lot, base, auctionHouseLevel, reputation, rng)
    )
    proceeds = npc.finalProceeds
    reputation_delta = 0.0
    funds_delta = 0.0
    scandal: str | None = None
    if undisclosed:
        reputation_delta = -AUCTION_INSPECTION_BALANCE["undisclosedScandalReputation"]
        funds_delta = -round(proceeds * AUCTION_INSPECTION_BALANCE["undisclosedScandalFundsPct"])
        scandal = f"Покупатель обнаружил подделку в лоте «{lot.productName}». Репутация {reputation_delta}, компенсация {format_money(abs(funds_delta))}."

    sale = _sale_from_lot(
        lot, soldWeek=max(1, math.floor(week)), saleProceeds=proceeds,
        auctioneerBonusPercent=quote.auctioneerBonusPercent,
        winningNpcBidder=npc.winningNpcBidder, npcWinningBid=npc.npcWinningBid,
        saleChannel="auction", revealedCounterfeit=revealed,
    )
    new_state = replace(
        state,
        pendingLots=[i for i in state.pendingLots if i.id != lotId],
        pendingSaleConsents=[r for r in state.pendingSaleConsents if r.lotId != lotId],
        inspections=[e for e in state.inspections if e.lotId != lotId],
        recentSales=([sale, *state.recentSales])[:AUCTION_SALES_HISTORY_LIMIT],
    )
    return AuctionSaleResult(new_state, sale, reputation_delta, funds_delta, scandal)


sellGoodsLot = sellAuctionLot


def sellCounterfeitsBulk(state: AuctionHouseState, week: int) -> tuple[AuctionHouseState, float, int]:
    import math
    counterfeits = [lot for lot in state.pendingLots if (lot.authenticity or "genuine") == "counterfeit"]
    if len(counterfeits) < AUCTION_INSPECTION_BALANCE["junkyardUnlockCount"]:
        return state, 0.0, 0
    sold_week = max(1, math.floor(week))
    sales = [
        _sale_from_lot(
            lot, soldWeek=sold_week,
            saleProceeds=round(max(0, lot.appraisedValue) * AUCTION_INSPECTION_BALANCE["junkyardBulkRate"]),
            auctioneerBonusPercent=0, saleChannel="junkyard",
            revealedCounterfeit=lot.revealedAuthenticity is True,
        )
        for lot in counterfeits
    ]
    proceeds = sum(s.saleProceeds for s in sales)
    removed = {lot.id for lot in counterfeits}
    new_state = replace(
        state,
        pendingLots=[lot for lot in state.pendingLots if lot.id not in removed],
        pendingSaleConsents=[r for r in state.pendingSaleConsents if r.lotId not in removed],
        inspections=[e for e in state.inspections if e.lotId not in removed],
        recentSales=([*sales, *state.recentSales])[:AUCTION_SALES_HISTORY_LIMIT],
    )
    return new_state, proceeds, len(sales)


def requestCharacterSaleConsent(state: AuctionHouseState, lotId: str, week: int, administratorName: str = AUCTION_HOUSE_ADMINISTRATOR) -> AuctionHouseState:  # noqa: N802
    import math
    lot = next((i for i in state.pendingLots if i.id == lotId), None)
    if lot is None or not _is_character(lot):
        return state
    if any(r.lotId == lotId for r in state.pendingSaleConsents):
        return state
    request = SaleConsentRequest(
        lotId=lot.id, lotName=lot.productName, characterId=lot.characterId or "",
        isSlave=lot.isSlave, category=lot.category, appraisedValue=lot.appraisedValue,
        requestedWeek=max(1, math.floor(week)), administratorName=administratorName,
    )
    return replace(
        state,
        pendingSaleConsents=([request, *state.pendingSaleConsents])[:AUCTION_SALE_CONSENT_LIMIT],
    )


def cancelCharacterSaleConsent(state: AuctionHouseState, lotId: str) -> AuctionHouseState:  # noqa: N802
    if not any(r.lotId == lotId for r in state.pendingSaleConsents):
        return state
    return replace(state, pendingSaleConsents=[r for r in state.pendingSaleConsents if r.lotId != lotId])


def hasPendingSaleConsent(state: AuctionHouseState, lotId: str) -> bool:  # noqa: N802
    return any(r.lotId == lotId for r in state.pendingSaleConsents)