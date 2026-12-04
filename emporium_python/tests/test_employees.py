"""Parity port of src/employeesEngine.test.ts."""

from __future__ import annotations

import math

from emporium_core.engines.buildings import BUILDING_DEFINITIONS
from emporium_core.engines.employees import (
    BASE_EMPLOYEE_SLOTS,
    EMPLOYEE_SPECIALTIES,
    EMPLOYEE_SPECIALTY_IDS,
    EXPERIENCE_PER_SKILL_POINT,
    HIRING_SLOT_BASE_COST,
    HIRING_SLOT_COST_GROWTH,
    HIRING_SLOT_UPKEEP,
    advance_employees_week,
    create_employee_candidates,
    ensure_employee_candidates_for_vacancies,
    fits_specialty,
    get_employee_wages,
    get_vacant_specialties,
    hiring_slot_upkeep,
    make_hired_employee,
    mid_specialty_wage,
    next_hiring_slot_cost,
    quote_hiring_slot,
    refresh_employee_candidates,
    required_gender_for_specialty,
    specialization_weekly_effects,
    specialty_definition_of,
    specialty_wage_range,
)
from emporium_core.types import (
    AuxiliaryBuildingState,
    BuildingWeeklyEffects,
    Employee,
    EmployeeCandidate,
    EmployeeGender,
    EmployeeSpecialty,
)


def _candidate(specialty: EmployeeSpecialty = "teacher", gender: EmployeeGender = "women", cid: str | None = None) -> EmployeeCandidate:
    return EmployeeCandidate(
        id=cid or f"emp_{specialty}",
        name=f"Сотрудник {specialty}",
        specialty=specialty,
        gender=gender,
        skill=50,
        experience=0,
        morale=80,
        weekly_wage=1000,
    )


def test_specialties_record_and_ids_match() -> None:
    assert sorted(EMPLOYEE_SPECIALTIES.keys()) == sorted(EMPLOYEE_SPECIALTY_IDS)


def test_definition_lookup_identity() -> None:
    for sid in EMPLOYEE_SPECIALTY_IDS:
        assert specialty_definition_of(sid) is EMPLOYEE_SPECIALTIES[sid]


def test_wage_range_and_midpoint() -> None:
    for sid in EMPLOYEE_SPECIALTY_IDS:
        low, high = specialty_wage_range(sid)
        mid = mid_specialty_wage(sid)
        assert low <= mid <= high
        assert mid % 50 == 0


def test_gender_locks() -> None:
    assert fits_specialty("mistress", "women") is True
    assert fits_specialty("mistress", "men") is False
    assert fits_specialty("master", "men") is True
    assert fits_specialty("master", "women") is False
    assert fits_specialty("teacher", None) is True
    assert fits_specialty("nurse", "men") is True


def test_required_gender() -> None:
    assert required_gender_for_specialty("mistress") == "women"
    assert required_gender_for_specialty("master") == "men"
    assert required_gender_for_specialty("janitor") is None


def test_hiring_slots_free_first_block() -> None:
    assert next_hiring_slot_cost(BASE_EMPLOYEE_SLOTS) == HIRING_SLOT_BASE_COST
    assert hiring_slot_upkeep(BASE_EMPLOYEE_SLOTS) == 0


def test_hiring_slot_affordability() -> None:
    cost = next_hiring_slot_cost(BASE_EMPLOYEE_SLOTS)
    affordable = quote_hiring_slot(BASE_EMPLOYEE_SLOTS, cost)
    assert affordable.affordable is True
    assert affordable.slots_after == BASE_EMPLOYEE_SLOTS + 1
    assert affordable.upkeep == HIRING_SLOT_UPKEEP
    assert quote_hiring_slot(BASE_EMPLOYEE_SLOTS, cost - 1).affordable is False


def test_hiring_slot_growth() -> None:
    first = next_hiring_slot_cost(BASE_EMPLOYEE_SLOTS)
    second = next_hiring_slot_cost(BASE_EMPLOYEE_SLOTS + 1)
    assert second == math.floor(first * (1 + HIRING_SLOT_COST_GROWTH) + 0.5)
    assert hiring_slot_upkeep(BASE_EMPLOYEE_SLOTS + 2) == 2 * HIRING_SLOT_UPKEEP


def test_candidates_valid_fields() -> None:
    candidates = create_employee_candidates(5)
    assert len(candidates) == 5
    for c in candidates:
        assert c.id.startswith("emp_")
        assert 35 <= c.skill <= 100
        assert 70 <= c.morale <= 90
        assert c.weekly_wage > 0


def test_priority_specialties_front() -> None:
    candidates = create_employee_candidates(5, ["mistress"])
    assert candidates[0].specialty == "mistress"


def test_gender_locked_rolls_required_sex() -> None:
    candidates = create_employee_candidates(10, ["mistress"] * 10)
    for c in candidates:
        assert c.gender == "women"


def test_refresh_fills_empty_slots() -> None:
    seed = create_employee_candidates(3)
    refreshed = refresh_employee_candidates(seed, 1)
    assert len(refreshed) == 5
    assert refreshed[:3] == seed


def test_refresh_full_pool_unchanged() -> None:
    full = create_employee_candidates(5)
    refreshed = refresh_employee_candidates(full, 1)
    assert refreshed is full


def test_ensure_vacancy_in_full_pool() -> None:
    full = create_employee_candidates(5)
    result = ensure_employee_candidates_for_vacancies(full, ["mistress"], 1)
    assert any(c.specialty == "mistress" for c in result)


def test_reroll_changes_pool() -> None:
    batch = create_employee_candidates(5)
    rerolled = create_employee_candidates(5)
    assert len(rerolled) == 5
    assert rerolled != batch


def test_make_hired_employee() -> None:
    candidate = create_employee_candidates(1, ["teacher"])[0]
    employee = make_hired_employee(candidate, 5)
    assert employee.status == "active"
    assert employee.assigned_building_id is None
    assert employee.hired_week == 5
    assert employee.id == candidate.id


def test_wages_active_only() -> None:
    candidate = create_employee_candidates(1, ["teacher"])[0]
    active = make_hired_employee(candidate, 1)
    on_leave = Employee(
        id="emp_leave",
        name=active.name,
        specialty=active.specialty,
        gender=active.gender,
        skill=active.skill,
        experience=active.experience,
        morale=active.morale,
        weekly_wage=1000,
        status="leave",
    )
    assert get_employee_wages([active, on_leave]) == active.weekly_wage


def test_advance_week_trains_and_pays() -> None:
    candidate = create_employee_candidates(1, ["teacher"])[0]
    employee = make_hired_employee(candidate, 1)
    employee.assigned_building_id = "school"
    employee.experience = 99

    result = advance_employees_week([employee], BuildingWeeklyEffects(employee_training_bonus=1, employee_morale_bonus=0))
    assert result.wages_paid == employee.weekly_wage
    assert result.employees[0].skill == employee.skill + 1
    assert result.employees[0].experience == 2
    assert result.employees[0].morale == employee.morale + 1
    assert len(result.logs) == 1


def test_advance_ignores_leave() -> None:
    candidate = create_employee_candidates(1, ["teacher"])[0]
    employee = make_hired_employee(candidate, 1)
    employee.status = "leave"
    employee.assigned_building_id = None

    result = advance_employees_week([employee], BuildingWeeklyEffects(employee_training_bonus=5, employee_morale_bonus=5))
    assert result.wages_paid == 0
    assert result.employees[0] is employee


def test_vacant_empty_for_no_buildings() -> None:
    assert get_vacant_specialties() == []


def test_vacant_required_posts() -> None:
    buildings = [
        AuxiliaryBuildingState(id=d.id, level=1, assigned_employee_ids=[]) for d in BUILDING_DEFINITIONS
    ]
    vacant = get_vacant_specialties(buildings, [], [], 0)
    required_total = sum(d.required_employees for d in BUILDING_DEFINITIONS)
    assert len(vacant) >= required_total
    assert "auctioneer" in vacant
    assert "mistress" in vacant
    assert "master" in vacant


def test_constants() -> None:
    assert BASE_EMPLOYEE_SLOTS == 12
    assert EXPERIENCE_PER_SKILL_POINT == 100
    assert len(EMPLOYEE_SPECIALTY_IDS) == len(EMPLOYEE_SPECIALTIES)


def test_specialization_all_finite() -> None:
    for sid in EMPLOYEE_SPECIALTY_IDS:
        e = specialization_weekly_effects(sid)
        assert math.isfinite(e.venue_revenue_bonus_percent)
        assert math.isfinite(e.quality_bonus_percent)
        assert math.isfinite(e.speed_bonus_percent)
        assert math.isfinite(e.risk_reduction_bonus_percent)


def test_specialization_roles() -> None:
    assert specialization_weekly_effects("auctioneer").venue_revenue_bonus_percent > 0
    assert specialization_weekly_effects("financier").venue_revenue_bonus_percent > 0
    assert specialization_weekly_effects("guard").risk_reduction_bonus_percent > 0
    assert specialization_weekly_effects("lawyer").risk_reduction_bonus_percent > 0
    assert specialization_weekly_effects("teacher").speed_bonus_percent > 0
    assert specialization_weekly_effects("clinician").quality_bonus_percent > 0


def test_specialization_unknown_zero() -> None:
    e = specialization_weekly_effects("no_such_role")  # type: ignore[arg-type]
    assert (
        e.venue_revenue_bonus_percent,
        e.quality_bonus_percent,
        e.speed_bonus_percent,
        e.risk_reduction_bonus_percent,
    ) == (0, 0, 0, 0)


def test_quote_edge() -> None:
    cost = next_hiring_slot_cost(BASE_EMPLOYEE_SLOTS)
    assert quote_hiring_slot(BASE_EMPLOYEE_SLOTS, cost).affordable is True
    assert quote_hiring_slot(BASE_EMPLOYEE_SLOTS, cost - 1).affordable is False
    assert quote_hiring_slot(BASE_EMPLOYEE_SLOTS, cost).slots_after == BASE_EMPLOYEE_SLOTS + 1
    assert quote_hiring_slot(BASE_EMPLOYEE_SLOTS, cost).upkeep == HIRING_SLOT_UPKEEP