"""Tests for auction house engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import auction_house as ah
from emporium_core.expansion_types import AuxiliaryBuildingState, Employee
from emporium_core.game_types import Caravan, Character


def _caravan() -> Caravan:
    return Caravan(
        id="car1", name="Караван", originRegion="03_western_europe",
        destRegion="Западная Европа и Скандинавия", leaderName="Вождь",
        investment=1000.0, potentialProfit=20000.0, weeksTotal=3, weeksRemaining=1,
        status="traveling",
    )


def _emp(**kw: object) -> Employee:
    base = dict(
        id="e1", name="Аукционист", specialty="auctioneer", gender="men",
        skill=50, experience=0, morale=70, weeklyWage=100.0,
        status="active", assignedBuildingId="auction_house", hiredWeek=0,
    )
    base.update(kw)
    return Employee(**base)  # type: ignore[arg-type]


def test_empty_state() -> None:
    s = ah.createEmptyAuctionHouse()
    assert s.pendingLots == []
    assert s.inspectWeek == 1


def test_create_goods_lot() -> None:
    lot = ah.createGoodsLot(_caravan(), 5, random=lambda: 0.5)
    assert lot.id == "goods_car1_5"
    assert lot.authenticity == "genuine"
    assert lot.arrivalWeek == 5


def test_create_character_lot() -> None:
    c = Character(id="c1", name="Раб", isSlave=True, price=5000.0, gender="women")
    lot = ah.createCharacterLot(c)
    assert lot.category == "Раб"
    assert lot.characterId == "c1"
    assert ah._is_character(lot) is True


def test_quote_with_auctioneer() -> None:
    lot = ah.createGoodsLot(_caravan(), 1, random=lambda: 0.5)
    q0 = ah.quoteAuctionLot(lot, None, 0)
    assert q0.auctioneerBonusPercent == 0
    q1 = ah.quoteAuctionLot(lot, _emp(), 10)
    assert q1.auctioneerBonusPercent == 10
    assert q1.saleProceeds == round(q1.appraisedValue * 1.10)


def test_valuation_mismatch() -> None:
    assert ah.valuationMismatch(100.4, 100.0) is False
    assert ah.valuationMismatch(101.0, 100.0) is True


def test_npc_bidding() -> None:
    lot = ah.createGoodsLot(_caravan(), 1, random=lambda: 0.5)
    res = ah.simulateNpcBidding(lot, 10000, 2, 50, random=lambda: 0.0)
    assert res.npcBidCount >= 0
    assert res.finalProceeds >= 10000


def test_sell_lot_removes_and_records() -> None:
    state = ah.createEmptyAuctionHouse()
    lot = ah.createGoodsLot(_caravan(), 1, random=lambda: 0.5)
    state.pendingLots = [lot]
    res = ah.sellAuctionLot(state, lot.id, 3, None, 0, 1, 0, random=lambda: 0.5)
    assert res.sale is not None
    assert state.pendingLots[0].id == lot.id  # original untouched
    assert res.state.pendingLots == []
    assert len(res.state.recentSales) == 1


def test_progression_lot_fixed_price() -> None:
    state = ah.createEmptyAuctionHouse()
    lot = ah.createProgressionLot(_caravan(), 2, "bdsm_services", random=lambda: 0.5)
    state.pendingLots = [lot]
    assert ah.countProgressionItems(state) == 1
    new_state, sale = ah.sellProgressionLot(state, lot.id, 4)
    assert sale is not None
    assert sale.saleChannel == "auction"
    assert new_state.pendingLots == []


def test_consent_flow() -> None:
    state = ah.createEmptyAuctionHouse()
    c = Character(id="c1", name="Персона", isSlave=False, price=1000.0)
    lot = ah.createCharacterLot(c)
    state.pendingLots = [lot]
    state = ah.requestCharacterSaleConsent(state, lot.id, 5)
    assert ah.hasPendingSaleConsent(state, lot.id) is True
    state = ah.cancelCharacterSaleConsent(state, lot.id)
    assert ah.hasPendingSaleConsent(state, lot.id) is False


def test_staff_lookup() -> None:
    b = AuxiliaryBuildingState(id="auction_house", level=2, assignedEmployeeIds=["e1"])
    staff = ah.getAuctionHouseStaff([b], [_emp()])
    assert staff.buildingLevel == 2
    assert staff.auctioneer is not None


def test_counterfeit_bulk() -> None:
    state = ah.createEmptyAuctionHouse()
    lots = [ah.createGoodsLot(_caravan(), 1, random=lambda: 0.0) for _ in range(3)]
    for lot in lots:
        lot.authenticity = "counterfeit"
    state.pendingLots = lots
    new_state, proceeds, count = ah.sellCounterfeitsBulk(state, 5)
    assert count == 3
    assert proceeds > 0
    assert new_state.pendingLots == []