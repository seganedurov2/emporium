"""Tests for psychologist engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import psychologist as ps
from emporium_core.engines.hospital import HospitalStaffEffects, HospitalState
from emporium_core.engines.rest_zone import RestZoneState
from emporium_core.expansion_types import Employee
from emporium_core.game_types import Character


def _emp(**kw: object) -> Employee:
    base = dict(
        id="e1", name="Психолог", specialty="psychologist", gender="women",
        skill=50, experience=0, morale=70, weeklyWage=100.0,
        status="active", assignedBuildingId="hospital", hiredWeek=0,
    )
    base.update(kw)
    return Employee(**base)  # type: ignore[arg-type]


def _char(**kw: object) -> Character:
    base = dict(
        id="c1", name="Тест", age=20, gender="women",
        region="01_north_america", regionName="СА", exactHealth=95.0,
        healthLevel="Pristine", exactExhaustion=15.0, exhaustionLevel="Rested",
        skinCondition="Clear", assignedVenue="trade", managerialRole="none",
        skill=40, loyalty=70.0, submission=50.0, price=1000.0, role="Operative",
    )
    base.update(kw)
    return Character(**base)  # type: ignore[arg-type]


def test_thresholds_scale_with_skill() -> None:
    low = ps.psychologistThresholds(0)
    high = ps.psychologistThresholds(100)
    assert high.fireLoyalty < low.fireLoyalty
    assert high.wardHealth > low.wardHealth
    assert high.restExhaustion < low.restExhaustion


def test_assess_routes() -> None:
    th = ps.psychologistThresholds(0)
    fire = ps.assessPsychologistCase(_char(loyalty=10.0, exactHealth=10.0), th)
    assert fire is not None and fire.route == "fire"
    ward = ps.assessPsychologistCase(_char(exactHealth=40.0, exactExhaustion=10.0, loyalty=80.0), th)
    assert ward is not None and ward.route == "ward"
    rest = ps.assessPsychologistCase(_char(exactHealth=90.0, exactExhaustion=70.0, loyalty=80.0), th)
    assert rest is not None and rest.route == "rest"
    none = ps.assessPsychologistCase(_char(), th)
    assert none is None


def test_hospital_psychologists_filter() -> None:
    emps = [
        _emp(),
        _emp(id="e2", specialty="nurse"),
        _emp(id="e3", assignedBuildingId="school"),
        _emp(id="e4", status="leave"),
    ]
    result = ps.hospitalPsychologists(emps)
    assert len(result) == 1
    assert result[0].name == "Психолог"
    assert ps.weeklyCaseCapacity(result) == 1


def test_advance_empty_psychologists_passthrough() -> None:
    roster = [_char()]
    hosp = HospitalState()
    rz = RestZoneState()
    res = ps.advancePsychologistWeek(ps.PsychologistWeekOptions(
        week=1, roster=roster, hospital=hosp, restZone=rz,
        psychologists=[], staff=HospitalStaffEffects(0, 0, 0, 0),
    ))
    assert res.roster is roster
    assert res.logs == []
    assert res.fired == []


def test_advance_fires_spent_case() -> None:
    spent = _char(id="c9", name="Пропащий", loyalty=10.0, exactHealth=10.0)
    res = ps.advancePsychologistWeek(ps.PsychologistWeekOptions(
        week=3, roster=[spent], hospital=HospitalState(), restZone=RestZoneState(),
        psychologists=[ps.Psychologist("Психолог", 50, 70)],
        staff=HospitalStaffEffects(0, 0, 0, 0),
    ))
    assert res.fired == ["Пропащий"]
    assert res.roster == []
    assert any("снимает" in line for line in res.logs)
    assert res.hospital.ledger[0].tone == "staffing"