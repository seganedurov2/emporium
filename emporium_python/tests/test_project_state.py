"""Regression tests for the save -> engine bridge.

`emporium_core.project.state` turns a migrated save (plain JSON dicts) into the
dataclass tree the engines read. These tests pin the parts the weekly tick depends
on, so a change in `save_state` surfaces here instead of as a maze of
`AttributeError`s during a week.
"""
from __future__ import annotations

import copy

import pytest

from emporium_core.game_types import Character, WeeklyFinanceReport
from emporium_core.project.state import (
    character_from_dict,
    employee_from_dict,
    hydrate_characters,
    migrate_to_state,
)


def _raw_character(**over: object) -> dict:
    base = {
        "id": "char_1",
        "name": "Лисица",
        "regionId": "01_north_america",
        "acquiredWeek": 2,
        "exactHealth": 88.5,
        "exactExhaustion": 12.0,
        "assignedVenue": "roster",
        "pleasureStats": {"vaginalCount": 3, "analCount": 1, "totalEarnings": 4200},
        "pregnancy": {"status": "hospitalized", "daysPregnant": 40, "fatherId": None, "dueWeek": 9},
    }
    base.update(over)
    return base


def test_character_from_dict_builds_the_dataclass() -> None:
    character = character_from_dict(_raw_character())
    assert isinstance(character, Character)
    assert character.id == "char_1"
    assert character.exactHealth == pytest.approx(88.5)
    assert character.assignedVenue == "roster"


def test_character_nested_records_keep_every_saved_key() -> None:
    character = character_from_dict(_raw_character())
    stats = character.pleasureStats
    # PleasureStats is a single-field slots model: a record with extra keys (the
    # save also carries totalEarnings) must not lose them.
    if isinstance(stats, dict):
        assert stats["totalEarnings"] == 4200
    else:
        assert stats.totalEarnings == 4200
    pregnancy = character.pregnancy
    if isinstance(pregnancy, dict):
        assert pregnancy["status"] == "hospitalized"
    else:
        assert pregnancy.status == "hospitalized"


def test_character_unknown_keys_are_dropped() -> None:
    character = character_from_dict(_raw_character(fromWebClient=True, legacyFlag="x"))
    assert not hasattr(character, "fromWebClient")


def test_character_rejects_non_mappings() -> None:
    with pytest.raises(TypeError):
        character_from_dict("Лисица")


def test_employee_accepts_camel_case_fields() -> None:
    employee = employee_from_dict(
        {"id": "emp_1", "name": "Наставник", "specialty": "teacher", "weeklyWage": 900}
    )
    # A slots dataclass without defaults cannot be rebuilt from a partial record;
    # the raw dict is then the safe value, and the handler must not drop the record.
    if isinstance(employee, dict):
        assert employee["name"] == "Наставник"
    else:
        assert employee.name == "Наставник"
        assert employee.weekly_wage == 900


def test_hydrate_keeps_unrelated_state_untouched() -> None:
    state = {"week": 4, "funds": 1000.0, "roster": [_raw_character()], "log": ["до", "после"]}
    hydrated = hydrate_characters(state)
    assert hydrated["week"] == 4
    assert hydrated["log"] == ["до", "после"]
    assert isinstance(hydrated["roster"][0], Character)
    # The caller's dict must not be mutated.
    assert isinstance(state["roster"][0], dict)


def test_hydrate_skips_broken_entries_instead_of_raising() -> None:
    state = {"roster": [_raw_character(), "oops", None]}
    hydrated = hydrate_characters(state)
    assert len(hydrated["roster"]) == 1


def test_migrate_to_state_round_trips_a_minimal_save() -> None:
    raw = {"campaignName": "Проверка", "week": 3, "funds": 5000.0, "roster": [_raw_character()]}
    state = migrate_to_state(copy.deepcopy(raw))
    assert state["week"] == 3
    assert state["funds"] == 5000.0
    assert isinstance(state["roster"][0], Character)


def test_weekly_report_can_be_read_as_attributes() -> None:
    """The administrator reads `report.revenue.venue`, the save keeps plain numbers."""
    from emporium_core.project.week import _fill_weekly_report

    report = WeeklyFinanceReport(
        week=5,
        revenue={"venue": 1200.0},
        expenses={"wages": 300.0},
        netIncome=900.0,
        treasuryAfter=5900.0,
    )
    filled = _fill_weekly_report(report)
    assert filled.revenue.venue == 1200.0
    assert filled.expenses.wages == 300.0
    # Categories the report does not have read as zero, like the web build.
    assert filled.expenses.salon == 0.0
    assert filled.netIncome == 900.0
