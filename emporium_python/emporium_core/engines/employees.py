"""Employee hiring & management — port of ``src/employeesEngine.ts``."""

from __future__ import annotations

import math
import random as _random
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from emporium_core._js import js_round, js_trunc, to_base36
from emporium_core.asset_url import asset_url
from emporium_core.support.portrait import (
    DEFAULT_PORTRAIT_FOLDER,
    pick_portrait_file_number,
    pick_portrait_model_path,
)
from emporium_core.types import (
    AuxiliaryBuildingState,
    BuildingWeeklyEffects,
    Employee,
    EmployeeCandidate,
    EmployeeGender,
    EmployeeSpecialty,
)

if TYPE_CHECKING:
    from emporium_core.engines.buildings import BuildingDefinition

RandomFn = Callable[[], float]

BASE_EMPLOYEE_SLOTS = 12
HIRING_SLOT_BASE_COST = 6000
HIRING_SLOT_COST_GROWTH = 0.10
HIRING_SLOT_UPKEEP = 150

EMPLOYEE_CANDIDATE_CAP = 5
EXPERIENCE_PER_SKILL_POINT = 100

DEFAULT_CONTRACT_WEEKS = 12
CONTRACT_RENEWAL_MORALE = 60
CONTRACT_RENEWAL_WEEKS = 12


@dataclass(frozen=True, slots=True)
class EmployeeSpecialtyDefinition:
    id: EmployeeSpecialty
    label: str
    role: str
    wage_range: tuple[int, int]
    required_gender: EmployeeGender | None = None


EMPLOYEE_SPECIALTIES: dict[EmployeeSpecialty, EmployeeSpecialtyDefinition] = {
    "teacher": EmployeeSpecialtyDefinition("teacher", "Преподавание", "Преподаватель", (650, 1250)),
    "coach": EmployeeSpecialtyDefinition("coach", "Саморазвитие", "Коуч", (700, 1350)),
    "clinician": EmployeeSpecialtyDefinition("clinician", "Медицина", "Медицинский специалист", (850, 1600)),
    "nurse": EmployeeSpecialtyDefinition("nurse", "Медсестра", "Медсестра", (900, 1750)),
    "midwife": EmployeeSpecialtyDefinition("midwife", "Акушерство", "Акушерка", (1150, 2150)),
    "psychologist": EmployeeSpecialtyDefinition("psychologist", "Психология", "Психолог", (1000, 1900)),
    "escort": EmployeeSpecialtyDefinition("escort", "Сопровождение", "Сопровождающий каравана", (900, 1700)),
    "guard": EmployeeSpecialtyDefinition("guard", "Охрана", "Охранник", (750, 1450)),
    "secretary": EmployeeSpecialtyDefinition("secretary", "Секретариат", "Секретарь", (800, 1500)),
    "lawyer": EmployeeSpecialtyDefinition("lawyer", "Право", "Юрист", (1200, 2400)),
    "attendant": EmployeeSpecialtyDefinition("attendant", "Зона отдыха", "Смотритель зоны отдыха", (600, 1200)),
    "mistress": EmployeeSpecialtyDefinition("mistress", "Госпожа", "Госпожа (БДСМ-комната)", (1100, 2200), "women"),
    "master": EmployeeSpecialtyDefinition("master", "Мастер", "Мастер (БДСМ-комната)", (1100, 2200), "men"),
    "janitor": EmployeeSpecialtyDefinition("janitor", "Уборка", "Уборщик (БДСМ-комната)", (500, 950)),
    "auctioneer": EmployeeSpecialtyDefinition("auctioneer", "Аукционный дом", "Аукционист", (1000, 2000)),
    "appraiser": EmployeeSpecialtyDefinition("appraiser", "Оценка товаров", "Оценщик товаров", (900, 1800)),
    "dj": EmployeeSpecialtyDefinition("dj", "Диджей", "Диджей (стрип-клуб)", (850, 1650)),
    "administrator": EmployeeSpecialtyDefinition("administrator", "Администрирование", "Администратор (стрип-клуб)", (950, 1850)),
    "financier": EmployeeSpecialtyDefinition("financier", "Финансы", "Финансист рынка", (1100, 2100)),
    "trainer": EmployeeSpecialtyDefinition("trainer", "Тренер арены", "Тренер (Тренировочные площадки)", (1200, 2300)),
}

EMPLOYEE_SPECIALTY_IDS: list[EmployeeSpecialty] = list(EMPLOYEE_SPECIALTIES.keys())


@dataclass(frozen=True, slots=True)
class SpecializationWeeklyEffects:
    venue_revenue_bonus_percent: float = 0
    quality_bonus_percent: float = 0
    speed_bonus_percent: float = 0
    risk_reduction_bonus_percent: float = 0


_SPEC_EFFECTS_RAW: dict[EmployeeSpecialty, SpecializationWeeklyEffects] = {
    "teacher": SpecializationWeeklyEffects(speed_bonus_percent=5),
    "coach": SpecializationWeeklyEffects(quality_bonus_percent=4),
    "clinician": SpecializationWeeklyEffects(quality_bonus_percent=8),
    "nurse": SpecializationWeeklyEffects(quality_bonus_percent=5),
    "midwife": SpecializationWeeklyEffects(quality_bonus_percent=5),
    "psychologist": SpecializationWeeklyEffects(risk_reduction_bonus_percent=4),
    "escort": SpecializationWeeklyEffects(risk_reduction_bonus_percent=6),
    "guard": SpecializationWeeklyEffects(risk_reduction_bonus_percent=4),
    "secretary": SpecializationWeeklyEffects(speed_bonus_percent=6),
    "lawyer": SpecializationWeeklyEffects(risk_reduction_bonus_percent=7),
    "attendant": SpecializationWeeklyEffects(quality_bonus_percent=3),
    "mistress": SpecializationWeeklyEffects(risk_reduction_bonus_percent=8),
    "master": SpecializationWeeklyEffects(risk_reduction_bonus_percent=8),
    "janitor": SpecializationWeeklyEffects(quality_bonus_percent=2),
    "auctioneer": SpecializationWeeklyEffects(venue_revenue_bonus_percent=7),
    "appraiser": SpecializationWeeklyEffects(venue_revenue_bonus_percent=5),
    "dj": SpecializationWeeklyEffects(venue_revenue_bonus_percent=6),
    "administrator": SpecializationWeeklyEffects(venue_revenue_bonus_percent=5, quality_bonus_percent=3),
    "financier": SpecializationWeeklyEffects(venue_revenue_bonus_percent=9),
    "trainer": SpecializationWeeklyEffects(quality_bonus_percent=5, risk_reduction_bonus_percent=5, speed_bonus_percent=3),
}

_FEMALE_FIRST_NAMES = ["Мария", "София", "Анна", "Ирина", "Елена", "Ольга", "Дарья", "Ксения", "Вера", "Полина"]
_MALE_FIRST_NAMES = ["Алексей", "Даниил", "Михаил", "Тимур", "Давид", "Игорь", "Пётр", "Артём", "Роман", "Никита"]
_LAST_NAMES = ["Орлов", "Волков", "Морозова", "Соколова", "Власов", "Ким", "Новак", "Ковалёв", "Сантос", "Феррейра"]


def _create_id(random: RandomFn = _random.random) -> str:
    return f"emp_{to_base36(math.floor(random() * 1e15))}"


def next_hiring_slot_cost(hiring_slots: int) -> int:
    extra_slots = max(0, hiring_slots - BASE_EMPLOYEE_SLOTS)
    return js_round(HIRING_SLOT_BASE_COST * math.pow(1 + HIRING_SLOT_COST_GROWTH, extra_slots))


def hiring_slot_upkeep(hiring_slots: int) -> int:
    return max(0, hiring_slots - BASE_EMPLOYEE_SLOTS) * HIRING_SLOT_UPKEEP


@dataclass(frozen=True, slots=True)
class HiringSlotQuote:
    cost: int
    affordable: bool
    slots_after: int
    upkeep: int


def quote_hiring_slot(hiring_slots: int, funds: float) -> HiringSlotQuote:
    cost = next_hiring_slot_cost(hiring_slots)
    return HiringSlotQuote(
        cost=cost,
        affordable=funds >= cost,
        slots_after=hiring_slots + 1,
        upkeep=HIRING_SLOT_UPKEEP,
    )


def specialty_definition_of(specialty: EmployeeSpecialty) -> EmployeeSpecialtyDefinition:
    return EMPLOYEE_SPECIALTIES[specialty]


def required_gender_for_specialty(specialty: EmployeeSpecialty) -> EmployeeGender | None:
    return EMPLOYEE_SPECIALTIES[specialty].required_gender


def fits_specialty(specialty: EmployeeSpecialty, gender: EmployeeGender | None) -> bool:
    required = required_gender_for_specialty(specialty)
    if not required:
        return True
    return gender == required


def specialty_wage_range(specialty: EmployeeSpecialty) -> tuple[int, int]:
    return EMPLOYEE_SPECIALTIES[specialty].wage_range


def specialization_weekly_effects(specialty: EmployeeSpecialty) -> SpecializationWeeklyEffects:
    return _SPEC_EFFECTS_RAW.get(specialty, SpecializationWeeklyEffects())


def mid_specialty_wage(specialty: EmployeeSpecialty) -> int:
    low, high = EMPLOYEE_SPECIALTIES[specialty].wage_range
    return js_round(((low + high) / 2) / 50) * 50


def get_vacant_specialties(
    buildings: list[AuxiliaryBuildingState] | None = None,
    employees: list[Employee] | None = None,
    rest_zone_attendant_ids: list[str] | None = None,
    recommended_attendants: int = 0,
) -> list[EmployeeSpecialty]:
    from emporium_core.engines import buildings as _buildings

    buildings = buildings or []
    employees = employees or []
    rest_zone_attendant_ids = rest_zone_attendant_ids or []

    vacant: list[EmployeeSpecialty] = []
    for definition in _buildings.BUILDING_DEFINITIONS:
        building = next((item for item in buildings if item.id == definition.id), None)
        if not building or building.level <= 0:
            continue
        assigned_ids = set(building.assigned_employee_ids)

        def posted(
            specialty: EmployeeSpecialty,
            _definition: BuildingDefinition = definition,
            _assigned: set[str | None] = assigned_ids,
        ) -> bool:
            return any(
                employee.status == "active"
                and employee.id in _assigned
                and employee.assigned_building_id == _definition.id
                and employee.specialty == specialty
                for employee in employees
            )

        accepted = definition.compatible_specialties
        missing = definition.required_employees
        for specialty in accepted:
            if missing <= 0:
                break
            if posted(specialty):
                continue
            vacant.append(specialty)
            missing -= 1
        index = 0
        while missing > 0:
            specialty = accepted[index % len(accepted)]
            if posted(specialty) or vacant.count(specialty) > 0:
                index += 1
                if index > len(accepted) * definition.required_employees:
                    break
                continue
            vacant.append(specialty)
            missing -= 1
            index += 1
        for specialty in definition.optional_specialties or []:
            if not posted(specialty):
                vacant.append(specialty)

    missing_attendants = max(0, recommended_attendants - len(rest_zone_attendant_ids))
    for _ in range(missing_attendants):
        vacant.append("attendant")

    return [
        *[s for s in vacant if s == "auctioneer"],
        *[s for s in vacant if s == "appraiser"],
        *[s for s in vacant if s != "auctioneer" and s != "appraiser"],
    ]


def get_attendant_candidates(employees: list[Employee], posted_ids: list[str]) -> list[Employee]:
    return [
        employee
        for employee in employees
        if employee.status == "active"
        and employee.specialty == "attendant"
        and employee.id not in posted_ids
    ]


def create_employee_candidates(
    count: int = EMPLOYEE_CANDIDATE_CAP,
    priority_specialties: list[EmployeeSpecialty] | None = None,
    rotation_offset: int = 0,
    random: RandomFn = _random.random,
) -> list[EmployeeCandidate]:
    priority_specialties = priority_specialties or []
    total = len(EMPLOYEE_SPECIALTY_IDS)
    offset = ((rotation_offset % total) + total) % total
    rotation = EMPLOYEE_SPECIALTY_IDS[offset:] + EMPLOYEE_SPECIALTY_IDS[:offset]
    sequence = [*priority_specialties, *rotation]

    result: list[EmployeeCandidate] = []
    for index in range(max(0, count)):
        specialty = sequence[index % len(sequence)]
        definition = specialty_definition_of(specialty)
        if definition.required_gender is not None:
            gender: EmployeeGender = definition.required_gender
        else:
            gender = "women" if random() < 0.5 else "men"
        skill = math.floor(random() * 36) + 35
        wage_span = definition.wage_range[1] - definition.wage_range[0]
        weekly_wage = js_round((definition.wage_range[0] + (skill - 35) / 65 * wage_span) / 50) * 50
        first_names = _FEMALE_FIRST_NAMES if gender == "women" else _MALE_FIRST_NAMES
        folder_name = DEFAULT_PORTRAIT_FOLDER
        file_num = f"{pick_portrait_file_number(folder_name, gender):03d}"
        gender_code = "w" if gender == "women" else "m"
        image = asset_url(f"/portraits/{folder_name}/{gender}/{_portrait_region(3, gender_code)}_{file_num}.webp")
        model_path = pick_portrait_model_path(folder_name, "03", gender)
        model3d = asset_url(model_path) if model_path else None
        result.append(
            EmployeeCandidate(
                id=_create_id(random),
                name=f"{first_names[math.floor(random() * len(first_names))]} {_LAST_NAMES[math.floor(random() * len(_LAST_NAMES))]}",
                specialty=specialty,
                gender=gender,
                skill=skill,
                experience=math.floor(random() * 60),
                morale=math.floor(random() * 21) + 70,
                weekly_wage=weekly_wage,
                image=image,
                model3d=model3d,
            )
        )
    return result


def _portrait_region(region_code: int, gender_code: str) -> str:
    # TS builds the file name as `portrait03${genderCode}_NNN`; region code is "03".
    return f"portrait{region_code:02d}{gender_code}"


def refresh_employee_candidates(
    candidates: list[EmployeeCandidate],
    week: int,
    cap: int = EMPLOYEE_CANDIDATE_CAP,
    priority_specialties: list[EmployeeSpecialty] | None = None,
    random: RandomFn = _random.random,
) -> list[EmployeeCandidate]:
    missing = max(0, cap - len(candidates))
    if not missing:
        return candidates
    return [
        *candidates,
        *create_employee_candidates(missing, priority_specialties or [], abs(js_trunc(week)), random),
    ]


def ensure_employee_candidates_for_vacancies(
    candidates: list[EmployeeCandidate],
    priority_specialties: list[EmployeeSpecialty],
    week: int,
    cap: int = EMPLOYEE_CANDIDATE_CAP,
    random: RandomFn = _random.random,
) -> list[EmployeeCandidate]:
    auction_priorities = [s for s in priority_specialties if s in ("auctioneer", "appraiser")]
    other_priorities = [s for s in priority_specialties if s not in ("auctioneer", "appraiser")]
    priorities = list(dict.fromkeys([*auction_priorities, *other_priorities])).copy()[:cap]
    next_pool = candidates[:cap]
    seed = abs(js_trunc(week))
    for priority_index, specialty in enumerate(priorities):
        if any(candidate.specialty == specialty for candidate in next_pool):
            continue
        candidate = create_employee_candidates(1, [specialty], seed, random)[0]
        seed += 1
        replace_index = -1
        lowest_priority: float = priority_index
        for index in range(len(next_pool)):
            candidate_priority = priorities.index(next_pool[index].specialty) if next_pool[index].specialty in priorities else -1
            rank = float("inf") if candidate_priority < 0 else candidate_priority
            if rank > lowest_priority:
                lowest_priority = rank
                replace_index = index
        if replace_index >= 0:
            next_pool[replace_index] = candidate
        elif len(next_pool) < cap:
            next_pool.append(candidate)
    return next_pool


def reroll_employee_candidates(
    cap: int = EMPLOYEE_CANDIDATE_CAP,
    priority_specialties: list[EmployeeSpecialty] | None = None,
    rotation_offset: int = 0,
) -> list[EmployeeCandidate]:
    return create_employee_candidates(cap, priority_specialties or [], rotation_offset)


def make_hired_employee(candidate: EmployeeCandidate, week: int) -> Employee:
    return Employee(
        id=candidate.id,
        name=candidate.name,
        specialty=candidate.specialty,
        gender=candidate.gender,
        skill=candidate.skill,
        experience=candidate.experience,
        morale=candidate.morale,
        weekly_wage=candidate.weekly_wage,
        image=candidate.image,
        model3d=candidate.model3d,
        status="active",
        assigned_building_id=None,
        hired_week=week,
        contract_end_week=week + DEFAULT_CONTRACT_WEEKS,
        good_weeks_streak=0,
    )


def contracts_expiring_this_week(employees: list[Employee], week: int) -> list[Employee]:
    return [
        employee
        for employee in employees
        if employee.status == "active"
        and isinstance(employee.contract_end_week, int)
        and employee.contract_end_week <= week
    ]


@dataclass(frozen=True, slots=True)
class ContractResolution:
    employee: Employee
    expired: bool
    log: str | None


def resolve_employee_contract(employee: Employee, week: int) -> ContractResolution:
    if not isinstance(employee.contract_end_week, int) or employee.contract_end_week > week:
        return ContractResolution(employee=employee, expired=False, log=None)

    if employee.morale >= CONTRACT_RENEWAL_MORALE:
        return ContractResolution(
            employee=replace(employee, contract_end_week=week + CONTRACT_RENEWAL_WEEKS),
            expired=False,
            log=f"{employee.name} продлил(а) контракт на {CONTRACT_RENEWAL_WEEKS} недель (мораль {employee.morale}).",
        )

    return ContractResolution(
        employee=employee,
        expired=True,
        log=f"{employee.name} не продлил(а) контракт — низкая мораль ({employee.morale}).",
    )


def get_employee_wages(employees: list[Employee]) -> float:
    return sum(employee.weekly_wage for employee in employees if employee.status == "active")


@dataclass(slots=True)
class EmployeeWeekResult:
    employees: list[Employee]
    wages_paid: float
    logs: list[str]
    expired_employee_ids: list[str]
    renewed_contracts: int
    expired_contracts: int


def advance_employees_week(
    employees: list[Employee],
    effects: BuildingWeeklyEffects,
    week: int = 0,
) -> EmployeeWeekResult:
    wages_paid = 0.0
    logs: list[str] = []
    expired_employee_ids: list[str] = []
    renewed_contracts = 0
    expired_contracts = 0

    advanced: list[Employee] = []
    for employee in employees:
        if employee.status != "active":
            advanced.append(employee)
            continue
        wages_paid += employee.weekly_wage

        assigned_bonus = 2 if employee.assigned_building_id else 0
        gained_experience = assigned_bonus + effects.employee_training_bonus
        experience = int(employee.experience + gained_experience)
        skill = employee.skill
        skill_increased = False
        while experience >= EXPERIENCE_PER_SKILL_POINT and skill < 100:
            experience -= EXPERIENCE_PER_SKILL_POINT
            skill += 1
            skill_increased = True
        if skill >= 100:
            experience = 0
        if skill_increased:
            logs.append(f"{employee.name} improved {employee.specialty} skill to {skill}.")

        morale_delta = (1 if employee.assigned_building_id else -1) + effects.employee_morale_bonus
        morale = int(max(0, min(100, employee.morale + morale_delta)))
        good_weeks_streak = (
            min(100, (employee.good_weeks_streak or 0) + 1)
            if morale >= CONTRACT_RENEWAL_MORALE
            else 0
        )
        advanced.append(replace(employee, experience=experience, skill=skill, morale=morale, good_weeks_streak=good_weeks_streak))

    updated: list[Employee] = []
    for employee in advanced:
        if employee.status != "active":
            updated.append(employee)
            continue
        resolution = resolve_employee_contract(employee, week)
        if resolution.log:
            logs.append(resolution.log)
        if resolution.expired:
            expired_contracts += 1
            expired_employee_ids.append(employee.id)
            continue
        if resolution.employee.contract_end_week != employee.contract_end_week:
            renewed_contracts += 1
        updated.append(resolution.employee)

    return EmployeeWeekResult(
        employees=updated,
        wages_paid=wages_paid,
        logs=logs,
        expired_employee_ids=expired_employee_ids,
        renewed_contracts=renewed_contracts,
        expired_contracts=expired_contracts,
    )


def nextHiringSlotCost(hiringSlots: int) -> int:  # noqa: N802
    extra_slots = max(0, hiringSlots - BASE_EMPLOYEE_SLOTS)
    return round(HIRING_SLOT_BASE_COST * (1 + HIRING_SLOT_COST_GROWTH) ** extra_slots)


def midSpecialtyWage(specialty: str) -> int:  # noqa: N802
    from typing import Any, cast
    wage_range = EMPLOYEE_SPECIALTIES[cast(Any, specialty)].wage_range
    low, high = wage_range
    return round(((low + high) / 2) / 50) * 50