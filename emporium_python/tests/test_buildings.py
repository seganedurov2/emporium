"""Parity port of src/buildingsEngine.test.ts."""

from __future__ import annotations

from dataclasses import fields

from emporium_core.engines.buildings import (
    BUILDING_DEFINITIONS,
    advance_building_upgrades,
    calculate_building_weekly_effects,
    check_post_compatibility,
    get_building_action_cost,
    get_building_status,
    start_building_upgrade,
)
from emporium_core.engines.employees import make_hired_employee, specialization_weekly_effects
from emporium_core.types import AuxiliaryBuildingState, Employee, EmployeeCandidate, EmployeeSpecialty


def school_state(**overrides: object) -> AuxiliaryBuildingState:
    base = {"id": "school", "level": 0, "assigned_employee_ids": []}
    base.update(overrides)
    return AuxiliaryBuildingState(**base)  # type: ignore[arg-type]


def hire(specialty: EmployeeSpecialty, gender: str = "women", emp_id: str | None = None) -> Employee:
    candidate = EmployeeCandidate(
        id=emp_id or f"emp_{specialty}",
        name=f"Сотрудник {specialty}",
        specialty=specialty,
        gender=gender,  # type: ignore[arg-type]
        skill=50,
        experience=0,
        morale=80,
        weekly_wage=1000,
    )
    return make_hired_employee(candidate, 1)


def test_starts_construction() -> None:
    result = start_building_upgrade([school_state()], "school")
    assert result is not None
    assert result.started is True
    assert result.completed is False
    assert result.cost == 18000
    assert result.weeks == 2
    assert result.target_level == 1
    assert result.buildings[0].level == 0
    assert result.buildings[0].upgrade_weeks_remaining == 2
    assert result.buildings[0].upgrade_target_level == 1


def test_charges_next_level() -> None:
    result = start_building_upgrade([school_state(level=1)], "school")
    assert result is not None
    assert result.cost == 12000
    assert result.weeks == 2
    assert result.target_level == 2


def test_refuses_max_and_upgrading() -> None:
    assert start_building_upgrade([school_state(level=3)], "school") is None
    assert start_building_upgrade([school_state(level=0, upgrade_weeks_remaining=2, upgrade_target_level=1)], "school") is None


def test_action_cost() -> None:
    assert get_building_action_cost(school_state()) == 18000
    assert get_building_action_cost(school_state(level=1)) == 12000
    assert get_building_action_cost(school_state(level=3)) is None


def test_countdown_without_completing() -> None:
    buildings = [school_state(level=0, upgrade_weeks_remaining=3, upgrade_target_level=1)]
    first = advance_building_upgrades(buildings)
    assert first.completed_ids == []
    assert first.buildings[0].upgrade_weeks_remaining == 2
    second = advance_building_upgrades(first.buildings)
    assert second.buildings[0].upgrade_weeks_remaining == 1


def test_completes_and_clears() -> None:
    buildings = [school_state(level=0, upgrade_weeks_remaining=1, upgrade_target_level=1)]
    result = advance_building_upgrades(buildings)
    assert result.completed_ids == ["school"]
    assert result.buildings[0].level == 1
    assert result.buildings[0].upgrade_weeks_remaining == 0
    assert result.buildings[0].upgrade_target_level is None


def test_clamps_to_max_level() -> None:
    result = advance_building_upgrades([school_state(level=2, upgrade_weeks_remaining=1, upgrade_target_level=99)])
    assert result.buildings[0].level == 3


def test_leaves_untouched() -> None:
    result = advance_building_upgrades([school_state(level=1)])
    assert result.buildings == [school_state(level=1)]
    assert result.completed_ids == []


def test_status_unbuilt_unstaffed_operating() -> None:
    assert get_building_status(school_state(), []) == "unbuilt"
    teacher = hire("teacher")
    assert get_building_status(school_state(level=1, assigned_employee_ids=[]), [teacher]) == "unstaffed"
    teacher.assigned_building_id = "school"
    assert get_building_status(school_state(level=1, assigned_employee_ids=[teacher.id]), [teacher]) == "operating"


def test_weekly_effects_finite_zeros() -> None:
    effects = calculate_building_weekly_effects([], [])
    assert effects.buildings_upkeep == 0
    assert effects.venue_revenue_bonus_percent == 0
    assert effects.quality_bonus_percent == 0
    assert effects.speed_bonus_percent == 0
    assert effects.risk_reduction_bonus_percent == 0
    assert effects.escort_crew == []
    assert effects.operational_building_ids == []


def test_weekly_effects_no_nan() -> None:
    for definition in BUILDING_DEFINITIONS:
        for level in range(0, definition.max_level + 1):
            building = AuxiliaryBuildingState(id=definition.id, level=level, assigned_employee_ids=[])
            effects = calculate_building_weekly_effects([building], [])
            for f in fields(effects):
                value = getattr(effects, f.name)
                if isinstance(value, (int, float)):
                    assert value == value  # not NaN


def test_weekly_effects_sum() -> None:
    teacher = hire("teacher")
    teacher.assigned_building_id = "school"
    effects = calculate_building_weekly_effects(
        [school_state(level=2, assigned_employee_ids=[teacher.id])],
        [teacher],
    )
    assert effects.operational_building_ids == ["school"]
    assert effects.employee_training_bonus == 5
    assert effects.speed_bonus_percent == 15
    assert effects.buildings_upkeep == 200


def test_ignores_unbuilt() -> None:
    effects = calculate_building_weekly_effects([school_state(level=0)], [])
    assert effects.operational_building_ids == []
    assert effects.buildings_upkeep == 0


def test_specialization_values() -> None:
    assert specialization_weekly_effects("auctioneer").venue_revenue_bonus_percent == 7
    assert specialization_weekly_effects("clinician").quality_bonus_percent == 8
    assert specialization_weekly_effects("teacher").speed_bonus_percent == 5
    assert specialization_weekly_effects("escort").risk_reduction_bonus_percent == 6


def test_specialization_unknown_zero() -> None:
    e = specialization_weekly_effects("no_such_role")  # type: ignore[arg-type]
    assert (
        e.venue_revenue_bonus_percent,
        e.quality_bonus_percent,
        e.speed_bonus_percent,
        e.risk_reduction_bonus_percent,
    ) == (0, 0, 0, 0)


def test_post_compatibility() -> None:
    assert check_post_compatibility(hire("teacher"), school_state(), 0).compatible is True

    wrong = check_post_compatibility(hire("guard"), school_state(), 0)
    assert wrong.compatible is False
    assert wrong.reason is not None and "Преподавание" in wrong.reason

    bdsm = AuxiliaryBuildingState(id="bdsm_room", level=1, assigned_employee_ids=[])
    assert check_post_compatibility(hire("mistress", "women"), bdsm, 0).compatible is True
    assert check_post_compatibility(hire("master", "men"), bdsm, 0).compatible is True
    assert check_post_compatibility(hire("mistress", "men"), bdsm, 0).compatible is False
    assert check_post_compatibility(hire("master", "women"), bdsm, 0).compatible is False