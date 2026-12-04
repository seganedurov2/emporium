"""Venue administrators — port of ``src/administratorEngine.ts``.

Each venue's NPC manager issues weekly requests (hire / upgrade / expansion) that
respect the last weekly finance report: no spending while the syndicate runs at a
loss. Pure: builds a fresh request set from a context snapshot.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, cast

from emporium_core.currency import format_money
from emporium_core.engines.beauty_salon import SALON_LEVELS, BeautySalonState
from emporium_core.engines.buildings import get_building_action_cost, get_building_definition
from emporium_core.engines.employees import specialty_definition_of
from emporium_core.engines.pleasure_house import PLEASURE_HOUSE_UPGRADE_IDS, PLEASURE_HOUSE_UPGRADES
from emporium_core.engines.rest_zone import (
    REST_SEAT_UPKEEP,
    RestZoneState,
    nextRestSeatCost,
    recommendedAttendantCount,
)
from emporium_core.engines.strip_club import STRIP_CLUB_UPGRADE_IDS, STRIP_CLUB_UPGRADES
from emporium_core.expansion_types import Employee
from emporium_core.finance_types import WeeklyFinanceReport
from emporium_core.game_types import Character
from emporium_core.types import AuxiliaryBuildingState

VenueId = str
RequestVenueId = str
VenueRequestType = str
VenueRequestPriority = str

VENUE_BASE_CAPACITY = 100
VENUE_SEAT_BASE_COST = 5000
VENUE_SEAT_COST_GROWTH = 0.15
VENUE_SEAT_UPKEEP = 60


@dataclass(slots=True)
class VenueAdministratorRequest:
    requestId: str  # noqa: N815
    type: VenueRequestType
    description: str
    cost: float
    benefit: str
    priority: VenueRequestPriority
    target: str | None = None


@dataclass(frozen=True, slots=True)
class VenueAdministratorProfile:
    venue: RequestVenueId
    role: str
    name: str
    workplace: str
    workplaceRoles: list[str]  # noqa: N815
    blurb: str


VENUE_ADMINISTRATORS: dict[str, VenueAdministratorProfile] = {
    "rest_zone": VenueAdministratorProfile("rest_zone", "Администратор зоны отдыха", "Ада Вельская", "Зона отдыха", ["Смотритель зоны отдыха"], "Нанимает смотрителей и расширяет места восстановления, следя за расходами синдиката."),
    "pleasure_house": VenueAdministratorProfile("pleasure_house", "Администратор дома удовольствия", "Мариса Калье", "Дом удовольствия", ["Работница дома удовольствия"], "Продаёт клиентам больше мест и услуг, скупая вместимость только когда доходы это позволяют."),
    "strip_club": VenueAdministratorProfile("strip_club", "Администратор стрип-клуба", "Роксана Дюваль", "Стрип-клуб", ["Танцовщица", "Работник стрип-клуба"], "Ведёт зал и кассу клуба; в клубе работают только пленницы или работники клуба."),
    "beauty_salon": VenueAdministratorProfile("beauty_salon", "Администратор салона красоты", "Оливия Стрэнг", "Салон красоты", ["Мастер салона"], "Закупает рабочие места и расходники, сверяясь с выручкой и зарплатным фондом."),
    "auction_house": VenueAdministratorProfile("auction_house", "Администратор аукционного дома", "Тимур Астори", "Аукционный дом", ["Аукционист", "Оценщик товаров"], "Выставляет лоты и нанимает аукционистов с оценщиками, считая каждый рубль дохода."),
    "bdsm_room": VenueAdministratorProfile("bdsm_room", "Администратор БДСМ-комнаты", "Госпожа Вера", "БДСМ-комната", ["Уборщик", "Уборщица (госпожа)"], "Рабочее место — БДСМ-комната: уборщик или уборщица (госпожа) держат порядок и покорность."),
}

VENUE_ORDER: list[str] = ["pleasure_house", "strip_club", "beauty_salon", "auction_house", "bdsm_room"]
VENUE_LABELS: dict[str, str] = {
    "pleasure_house": "Дом удовольствия", "strip_club": "Стрип-клуб",
    "beauty_salon": "Салон красоты", "auction_house": "Аукционный дом",
    "bdsm_room": "БДСМ-комната",
}


def nextVenueSeatCost(capacity: int) -> int:  # noqa: N802
    extra = max(0, capacity - VENUE_BASE_CAPACITY)
    return round(VENUE_SEAT_BASE_COST * (1 + VENUE_SEAT_COST_GROWTH) ** extra)


def venueSeatUpkeep(capacity: int) -> int:  # noqa: N802
    return max(0, capacity - VENUE_BASE_CAPACITY) * VENUE_SEAT_UPKEEP


@dataclass(slots=True)
class VenueSeatQuote:
    cost: int
    affordable: bool
    seatsAfter: int  # noqa: N815
    upkeep: int


def quoteVenueSeat(capacity: int, funds: float) -> VenueSeatQuote:  # noqa: N802
    cost = nextVenueSeatCost(capacity)
    return VenueSeatQuote(cost, funds >= cost, capacity + 1, venueSeatUpkeep(capacity + 1))


@dataclass(slots=True)
class VenueFinanceSnapshot:
    weeklyIncome: float  # noqa: N815
    weeklyExpenses: float  # noqa: N815
    netIncome: float  # noqa: N815
    healthy: bool


def venueFinanceSnapshot(report: WeeklyFinanceReport | None) -> VenueFinanceSnapshot:  # noqa: N802
    if report is None:
        return VenueFinanceSnapshot(0, 0, 0, True)
    weekly_income = report.revenue.venue + report.revenue.salon
    exp = report.expenses
    weekly_expenses = (
        exp.wages + exp.hospital + exp.restZone + exp.staffSlots
        + (exp.loanPayment or 0) + (exp.city or 0)
    )
    return VenueFinanceSnapshot(weekly_income, weekly_expenses, report.netIncome, report.netIncome >= 0)


def _request_priority(cost: float, funds: float, finance: VenueFinanceSnapshot) -> VenueRequestPriority:
    if funds < cost:
        return "Low"
    if not finance.healthy:
        return "Low"
    if finance.netIncome >= cost * 0.2:
        return "High"
    return "Medium"


@dataclass(slots=True)
class VenueRequestContext:
    week: int
    funds: float
    venueCapacity: dict[str, int]  # noqa: N815
    lastWeeklyReport: WeeklyFinanceReport | None  # noqa: N815
    pleasureHouseUpgrades: dict[str, int]  # noqa: N815
    stripClubUpgrades: dict[str, int]  # noqa: N815
    beautySalon: BeautySalonState  # noqa: N815
    employees: list[Employee]
    auxiliaryBuildings: list[AuxiliaryBuildingState]  # noqa: N815
    roster: list[Character]
    restZone: RestZoneState  # noqa: N815


def venueLabel(venue: RequestVenueId) -> str:  # noqa: N802
    if venue == "rest_zone":
        return "Зона отдыха"
    return VENUE_LABELS.get(venue, venue)


@dataclass(slots=True)
class UpgradeCandidate:
    target: str
    cost: float
    benefit: str
    name: str


def _next_pleasure_house_upgrade(upgrades: dict[str, int]) -> UpgradeCandidate | None:
    for track_id in PLEASURE_HOUSE_UPGRADE_IDS:
        upgrade = PLEASURE_HOUSE_UPGRADES[track_id]
        level = upgrades.get(track_id, 0)
        if level < upgrade.max_level:
            return UpgradeCandidate(track_id, upgrade.costs[level + 1], upgrade.effect_descriptions[level + 1], upgrade.name)
    return None


def _next_strip_club_upgrade(upgrades: dict[str, int]) -> UpgradeCandidate | None:
    for track_id in STRIP_CLUB_UPGRADE_IDS:
        upgrade = STRIP_CLUB_UPGRADES[track_id]
        level = upgrades.get(track_id, 0)
        if level < upgrade.max_level:
            return UpgradeCandidate(track_id, upgrade.costs[level + 1], upgrade.effect_descriptions[level + 1], upgrade.name)
    return None


def _next_salon_upgrade(salon: BeautySalonState) -> UpgradeCandidate | None:
    level_info = next((lv for lv in SALON_LEVELS if lv.level == salon.level + 1), None)
    if level_info is None:
        return None
    return UpgradeCandidate(
        "salon_level", level_info.upgrade_cost,
        f"«{level_info.name}»: {level_info.workstations} рабочих места, расходники {level_info.supply_capacity}.",
        "Уровень салона",
    )


def _seat_expansion_request(venue: str, context: VenueRequestContext, finance: VenueFinanceSnapshot) -> VenueAdministratorRequest:
    capacity = context.venueCapacity.get(venue, VENUE_BASE_CAPACITY)
    quote = quoteVenueSeat(capacity, context.funds)
    return VenueAdministratorRequest(
        f"{venue}_seat_{context.week}", "expansion",
        f"Купить ещё одно место для «{VENUE_LABELS[venue]}» (сейчас {capacity}, будет {quote.seatsAfter}). Содержание нового места — {format_money(quote.upkeep)}/нед.",
        quote.cost, "+1 место: больше работников на площадке и выше потенциальная выручка.",
        _request_priority(quote.cost, context.funds, finance), "seat",
    )


def _seat_venue_request(venue: str, context: VenueRequestContext, finance: VenueFinanceSnapshot) -> VenueAdministratorRequest:
    if venue == "pleasure_house":
        upgrade = _next_pleasure_house_upgrade(context.pleasureHouseUpgrades)
    elif venue == "strip_club":
        upgrade = _next_strip_club_upgrade(context.stripClubUpgrades)
    else:
        upgrade = _next_salon_upgrade(context.beautySalon)

    if venue == "pleasure_house":
        all_fresh = all((context.pleasureHouseUpgrades.get(i, 0)) == 0 for i in PLEASURE_HOUSE_UPGRADE_IDS)
    elif venue == "strip_club":
        all_fresh = all((context.stripClubUpgrades.get(i, 0)) == 0 for i in STRIP_CLUB_UPGRADE_IDS)
    else:
        all_fresh = context.beautySalon.level <= 1
    upgrade_turn = (context.week + VENUE_ORDER.index(venue)) % 3 == 0

    if upgrade and finance.healthy and (all_fresh or upgrade_turn):
        return VenueAdministratorRequest(
            f"{venue}_upgrade_{context.week}", "upgrade",
            f"Улучшить «{VENUE_LABELS[venue]}»: {upgrade.name}.",
            upgrade.cost, upgrade.benefit,
            _request_priority(upgrade.cost, context.funds, finance), upgrade.target,
        )
    return _seat_expansion_request(venue, context, finance)


def _missing_building_specialties(building: AuxiliaryBuildingState, employees: list[Employee]) -> list[str]:
    definition = get_building_definition(cast(Any, building.id))
    accepted = [*definition.compatible_specialties, *(definition.optional_specialties or [])]
    missing: list[str] = []
    for specialty in accepted:
        posted = any(
            (emp := next((item for item in employees if item.id == emp_id), None)) is not None
            and emp.status == "active" and emp.specialty == specialty
            for emp_id in building.assigned_employee_ids
        )
        if not posted and specialty not in missing:
            missing.append(specialty)
    return missing


def _building_venue_request(venue: str, context: VenueRequestContext, finance: VenueFinanceSnapshot) -> VenueAdministratorRequest:
    building = next((b for b in context.auxiliaryBuildings if b.id == venue), None)
    definition = get_building_definition(cast(Any, venue))

    if building is None or building.level <= 0:
        cost = get_building_action_cost(building or AuxiliaryBuildingState(id=cast(Any, venue), level=0, assigned_employee_ids=[]))
        cost_val = cost or 0
        return VenueAdministratorRequest(
            f"{venue}_build_{context.week}", "upgrade",
            f"Построить «{definition.name}»: {definition.short_description}",
            cost_val, definition.effect_descriptions[1] if len(definition.effect_descriptions) > 1 else "Открывает новый пост синдиката.",
            _request_priority(cost_val, context.funds, finance), "construct",
        )

    missing = _missing_building_specialties(building, context.employees)
    if missing:
        specialty = missing[0]
        specialty_def = specialty_definition_of(cast(Any, specialty))
        wage = specialty_def.wage_range[0]
        benefit = f"Здание заработает в полную силу: {definition.effect_descriptions[building.level] if building.level < len(definition.effect_descriptions) else ''}".strip()
        return VenueAdministratorRequest(
            f"{venue}_hire_{specialty}_{context.week}", "hire",
            f"Нанять {specialty_def.role.lower()} для «{definition.name}» (пост свободен, зарплата от {format_money(wage)}/нед.).",
            0, benefit, "High" if finance.healthy else "Low", specialty,
        )

    action_cost = get_building_action_cost(building)
    if action_cost is not None:
        return VenueAdministratorRequest(
            f"{venue}_upgrade_{context.week}", "upgrade",
            f"Улучшить «{definition.name}» до уровня {building.level + 1}.",
            action_cost,
            definition.effect_descriptions[building.level + 1] if building.level + 1 < len(definition.effect_descriptions) else "Больше эффекта от здания.",
            _request_priority(action_cost, context.funds, finance), "building_level",
        )
    return _seat_expansion_request(venue, context, finance)


def _rest_zone_request(context: VenueRequestContext, finance: VenueFinanceSnapshot) -> VenueAdministratorRequest:
    recommended = recommendedAttendantCount(context.restZone.seats)
    posted = len(context.restZone.attendantIds)
    if posted < recommended:
        return VenueAdministratorRequest(
            f"rest_zone_hire_attendant_{context.week}", "hire",
            f"Нанять смотрителя зоны отдыха (постов занято {posted} из рекомендуемых {recommended}).",
            0, "Смотритель сам отправляет уставших оперативников на программу восстановления и повышает покорность отдыхающих.",
            "High" if finance.healthy else "Low", "attendant",
        )
    cost = nextRestSeatCost(context.restZone)
    return VenueAdministratorRequest(
        f"rest_zone_seat_{context.week}", "expansion",
        f"Купить ещё одно место в зоне отдыха (сейчас {context.restZone.seats}, будет {context.restZone.seats + 1}). Содержание {format_money(REST_SEAT_UPKEEP)}/нед. за место.",
        cost, "+1 место восстановления для оперативников синдиката.",
        _request_priority(cost, context.funds, finance), "seat",
    )


def generateVenueRequests(context: VenueRequestContext) -> dict[str, VenueAdministratorRequest | None]:  # noqa: N802
    finance = venueFinanceSnapshot(context.lastWeeklyReport)
    return {
        "rest_zone": _rest_zone_request(context, finance),
        "pleasure_house": _seat_venue_request("pleasure_house", context, finance),
        "strip_club": _seat_venue_request("strip_club", context, finance),
        "beauty_salon": _seat_venue_request("beauty_salon", context, finance),
        "auction_house": _building_venue_request("auction_house", context, finance),
        "bdsm_room": _building_venue_request("bdsm_room", context, finance),
    }


def canWorkInStripClub(character: Character) -> bool:  # noqa: N802
    return character.isSlave or character.gender == "women"


def stripClubAssignmentError(character: Character) -> str | None:  # noqa: N802
    if canWorkInStripClub(character):
        return None
    return "В стрип-клубе работают только пленницы или работницы клуба."


BDSM_WORKPLACE_ROLES = ["Уборщик", "Уборщица (госпожа)", "Госпожа", "Мастер"]


def bdsmSpecialtyForRole(role: str) -> str | None:  # noqa: N802
    if role in ("Уборщик",):
        return "janitor"
    if role in ("Уборщица (госпожа)", "Госпожа"):
        return "mistress"
    if role in ("Мастер",):
        return "master"
    return None