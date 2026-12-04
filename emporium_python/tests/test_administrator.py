"""Tests for the venue administrator engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import administrator as adm
from emporium_core.engines.beauty_salon import BeautySalonState
from emporium_core.engines.rest_zone import create_rest_zone_state
from emporium_core.expansion_types import Employee
from emporium_core.game_types import Character
from emporium_core.types import AuxiliaryBuildingState


def _emp(**kw: object) -> Employee:
    base = dict(
        id="e1", name="Сотрудник", specialty="attendant", gender="women",
        skill=50, experience=0, morale=70, weeklyWage=100.0,
        status="active", assignedBuildingId="", hiredWeek=0,
    )
    base.update(kw)
    return Employee(**base)  # type: ignore[arg-type]


def _ctx(**kw: object) -> adm.VenueRequestContext:
    base = dict(
        week=1, funds=100000.0,
        venueCapacity={v: adm.VENUE_BASE_CAPACITY for v in adm.VENUE_ORDER},
        lastWeeklyReport=None,
        pleasureHouseUpgrades={}, stripClubUpgrades={},
        beautySalon=BeautySalonState(level=1, manager_id="", manager_trait_id="", supplies=0, scheduled_treatments=[], total_revenue=0.0),
        employees=[], auxiliaryBuildings=[], roster=[], restZone=create_rest_zone_state(),
    )
    base.update(kw)
    return adm.VenueRequestContext(**base)  # type: ignore[arg-type]


def test_seat_cost_growth() -> None:
    assert adm.nextVenueSeatCost(adm.VENUE_BASE_CAPACITY) == adm.VENUE_SEAT_BASE_COST
    c1 = adm.nextVenueSeatCost(adm.VENUE_BASE_CAPACITY + 1)
    assert c1 == round(adm.VENUE_SEAT_BASE_COST * (1 + adm.VENUE_SEAT_COST_GROWTH))
    assert adm.venueSeatUpkeep(adm.VENUE_BASE_CAPACITY) == 0
    assert adm.venueSeatUpkeep(adm.VENUE_BASE_CAPACITY + 2) == 2 * adm.VENUE_SEAT_UPKEEP


def test_quote_venue_seat() -> None:
    q = adm.quoteVenueSeat(adm.VENUE_BASE_CAPACITY, 100000.0)
    assert q.affordable is True
    assert q.seatsAfter == adm.VENUE_BASE_CAPACITY + 1
    q2 = adm.quoteVenueSeat(adm.VENUE_BASE_CAPACITY, 0.0)
    assert q2.affordable is False


def test_finance_snapshot_none() -> None:
    snap = adm.venueFinanceSnapshot(None)
    assert snap.healthy is True
    assert snap.netIncome == 0


def test_generate_requests_shape() -> None:
    reqs = adm.generateVenueRequests(_ctx())
    assert set(reqs) == {"rest_zone", "pleasure_house", "strip_club", "beauty_salon", "auction_house", "bdsm_room"}
    assert reqs["rest_zone"] is not None
    assert reqs["auction_house"] is not None
    assert reqs["auction_house"].type == "upgrade"  # construct when no building


def test_rest_zone_hires_attendant_first() -> None:
    reqs = adm.generateVenueRequests(_ctx())
    rz = reqs["rest_zone"]
    assert rz is not None
    assert rz.type == "hire"
    assert rz.target == "attendant"


def test_auction_house_construct_request() -> None:
    req = adm.generateVenueRequests(_ctx())["auction_house"]
    assert req is not None
    assert req.target == "construct"


def test_strip_club_only_women_or_slaves() -> None:
    assert adm.canWorkInStripClub(Character(id="c1", name="Ж", gender="women")) is True
    assert adm.canWorkInStripClub(Character(id="c2", name="Рабыня", gender="women", isSlave=True)) is True
    assert adm.canWorkInStripClub(Character(id="c3", name="М", gender="men")) is False
    assert adm.stripClubAssignmentError(Character(id="c3", name="М", gender="men")) is not None
    assert adm.stripClubAssignmentError(Character(id="c1", name="Ж", gender="women")) is None


def test_bdsm_specialty_for_role() -> None:
    assert adm.bdsmSpecialtyForRole("Уборщик") == "janitor"
    assert adm.bdsmSpecialtyForRole("Уборщица (госпожа)") == "mistress"
    assert adm.bdsmSpecialtyForRole("Мастер") == "master"
    assert adm.bdsmSpecialtyForRole("Госпожа") == "mistress"
    assert adm.bdsmSpecialtyForRole("Нет") is None


def test_venue_label() -> None:
    assert adm.venueLabel("rest_zone") == "Зона отдыха"
    assert adm.venueLabel("pleasure_house") == "Дом удовольствия"


def test_hire_request_when_building_missing_specialty() -> None:
    b = AuxiliaryBuildingState(id="auction_house", level=1, assigned_employee_ids=[])
    reqs = adm.generateVenueRequests(_ctx(auxiliaryBuildings=[b], employees=[_emp(specialty="auctioneer")]))
    ah = reqs["auction_house"]
    assert ah is not None
    assert ah.type == "hire"