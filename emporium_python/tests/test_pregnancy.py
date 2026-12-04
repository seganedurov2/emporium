"""Tests for pregnancy engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import pregnancy as p
from emporium_core.engines.hospital import COMPANY_PROPERTY_AGE_DAYS, DAYS_PER_WEEK, GESTATION_DAYS
from emporium_core.game_types import Character, Dependent, PleasureStats, PregnancyState


def _slave(**kw: object) -> Character:
    base = Character(
        id="c1", name="Тест", age=20, gender="women",
        region="01_north_america", regionName="СА", exactHealth=95,
        healthLevel="Pristine", exactExhaustion=15, exhaustionLevel="Rested",
        skinCondition="Clear", assignedVenue="pleasure_house", managerialRole="none",
        skill=40, loyalty=70, submission=50, price=1000, role="x",
        isSlave=True, pleasureStats=PleasureStats(vaginalCount=0),
    )
    for k, v in kw.items():
        setattr(base, k, v)
    return base


def test_conception_on_new_contact() -> None:
    prev = _slave(pleasureStats=PleasureStats(vaginalCount=0))
    cur = _slave(pleasureStats=PleasureStats(vaginalCount=1))
    res = p.advancePregnancyWeek([prev], [cur], [], 1, random=lambda: 0.0)
    assert res.roster[0].pregnancy is not None
    assert res.roster[0].pregnancy.status == "pregnant"
    assert res.roster[0].pregnancy.daysPregnant == DAYS_PER_WEEK
    assert any("забеременела" in line for line in res.logs)


def test_no_conception_without_new_contact() -> None:
    cur = _slave(pleasureStats=PleasureStats(vaginalCount=2))
    res = p.advancePregnancyWeek([cur], [cur], [], 1, random=lambda: 0.0)
    assert res.roster[0].pregnancy is None


def test_pregnancy_advances_then_waits_for_ward() -> None:
    c = _slave(pregnancy=PregnancyState(status="pregnant", daysPregnant=GESTATION_DAYS - DAYS_PER_WEEK))
    res = p.advancePregnancyWeek([], [c], [], 2, random=lambda: 0.0)
    assert res.roster[0].pregnancy is not None
    assert res.roster[0].pregnancy.daysPregnant == GESTATION_DAYS
    assert any("ждёт палату" in line for line in res.logs)


def test_hospitalized_left_untouched() -> None:
    c = _slave(pregnancy=PregnancyState(status="hospitalized", daysPregnant=50))
    res = p.advancePregnancyWeek([], [c], [], 3, random=lambda: 0.0)
    assert res.roster[0] is c
    assert res.logs == []


def test_dependent_graduates_at_age() -> None:
    dep = Dependent(
        id="d1", name="Ребёнок", gender="female", regionId="01_north_america",
        ageDays=COMPANY_PROPERTY_AGE_DAYS - DAYS_PER_WEEK,
        guardianName="Мать", guardianCharacterId="c1",
    )
    res = p.advancePregnancyWeek([], [], [dep], 10, random=lambda: 0.5)
    assert res.dependents == []
    assert len(res.roster) == 1
    adult = res.roster[0]
    assert adult.id == "adult_d1"
    assert adult.gender == "women"
    assert adult.isSlave is True
    assert adult.slaveOrigin == "birth:c1"
    assert adult.acquiredWeek == 10
    assert adult.assignedVenue == "trade"


def test_dependent_ages_in_place() -> None:
    dep = Dependent(
        id="d1", name="Ребёнок", gender="male", regionId="01_north_america",
        ageDays=0, guardianName="Отец", guardianCharacterId="c9",
    )
    res = p.advancePregnancyWeek([], [], [dep], 1, random=lambda: 0.5)
    assert len(res.dependents) == 1
    assert res.dependents[0].ageDays == DAYS_PER_WEEK
    assert res.roster == []