"""Type definitions construct and behave as the TS interfaces do."""

from __future__ import annotations

from emporium_core.types import (
    AuxiliaryBuildingState,
    BuildingLevelEffect,
    Employee,
    EmployeeCandidate,
    EscortContribution,
    ExpansionEventEffect,
    FundsEffect,
)


def test_employee_candidate_defaults() -> None:
    c = EmployeeCandidate(
        id="e1",
        name="Ada",
        specialty="teacher",
        gender="women",
        skill=50,
        experience=10,
        morale=80,
        weekly_wage=100.0,
    )
    assert c.image is None
    assert c.model3d is None


def test_employee_extends_candidate() -> None:
    e = Employee(
        id="e1",
        name="Ada",
        specialty="teacher",
        gender="women",
        skill=50,
        experience=10,
        morale=80,
        weekly_wage=100.0,
        status="active",
        assigned_building_id="school",
        hired_week=3,
    )
    assert e.contract_end_week is None
    assert e.good_weeks_streak is None
    assert e.assigned_building_id == "school"


def test_auxiliary_building_state() -> None:
    b = AuxiliaryBuildingState(id="clinic", level=2, assigned_employee_ids=["e1", None])
    assert b.upgrade_weeks_remaining is None
    assert b.assigned_employee_ids == ["e1", None]


def test_effect_discriminated_union() -> None:
    funds = FundsEffect(type="funds", delta=100.0)
    level = BuildingLevelEffect(type="buildingLevel", building_id="school", delta=1)
    effects: list[ExpansionEventEffect] = [funds, level]
    assert effects[0].type == "funds"
    assert effects[1].type == "buildingLevel"
    assert isinstance(level.building_id, str)


def test_escort_contribution() -> None:
    e = EscortContribution(name="Guard", skill=70, loyalty=60)
    assert e.loyalty == 60