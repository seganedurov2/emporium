"""Parity tests for ``emporium_core.save_state`` — port of
``src/saveState.ts`` → ``migrateCampaignState``."""
from __future__ import annotations

import pytest

from emporium_core import save_state as ss


def test_rejects_non_object_payload() -> None:
    with pytest.raises(ValueError):
        ss.migrateCampaignState("nope")
    with pytest.raises(ValueError):
        ss.migrateCampaignState(None)
    with pytest.raises(ValueError):
        ss.migrateCampaignState([])


def test_current_version_stamp() -> None:
    state = ss.migrateCampaignState({"week": 3})
    assert state["version"] == ss.CURRENT_SAVE_VERSION == 5


def test_empty_payload_gives_fresh_campaign() -> None:
    state = ss.migrateCampaignState({})
    assert state["week"] == 1 and state["funds"] == 0
    assert state["campaignName"] == "Новая кампания"
    assert state["roster"] == [] and state["employees"] == []
    assert state["hospital"] == {"patients": []}
    assert state["auxiliaryBuildings"]


def test_renamed_campaign_name() -> None:
    state = ss.migrateCampaignState({"campaignName": "Emporium"})
    assert state["campaignName"] == "Emporium"
    # empty name -> default
    assert ss.migrateCampaignState({"campaignName": ""})["campaignName"] == "Новая кампания"
    assert ss.migrateCampaignState({"campaignName": None})["campaignName"] == "Новая кампания"


def test_employee_normalization() -> None:
    state = ss.migrateCampaignState(
        {
            "employees": [
                {"id": "e1", "name": "Охранник", "skill": 999, "loyalty": -5, "morale": "x"},
                {"id": "bad"},  # no name -> dropped
                "not an object",
            ]
        }
    )
    assert len(state["employees"]) == 1
    employee = state["employees"][0]
    assert employee["skill"] == 100
    assert employee["loyalty"] == 0
    assert employee["morale"] == 50
    assert employee["status"] == "active"
    assert employee["assignedVenue"] == "unassigned"


def test_hiring_slots_floor() -> None:
    # no field -> baseline
    assert ss.migrateCampaignState({})["hiringSlots"] == ss._MIN_HIRING_SLOTS
    # explicit value kept
    assert ss.migrateCampaignState({"hiringSlots": 9})["hiringSlots"] == 9
    # roster that outgrew slots stays loadable
    state = ss.migrateCampaignState(
        {"hiringSlots": 1, "employees": [{"id": "e1", "name": "A"}, {"id": "e2", "name": "B"}, {"id": "e3", "name": "C"}]}
    )
    assert state["hiringSlots"] == 3


def test_market_pool_drops_purchase_week() -> None:
    state = ss.migrateCampaignState(
        {
            "marketPool": [
                {"id": "c1", "name": "A", "acquiredWeek": 5},
                {"id": "c2", "name": "B", "exactHealth": "NaN"},
            ]
        }
    )
    assert len(state["marketPool"]) == 2
    assert all("acquiredWeek" not in candidate for candidate in state["marketPool"])
    assert state["marketPool"][1]["exactHealth"] == 100  # NaN -> default


def test_building_assignment_filtered_to_existing_employees() -> None:
    state = ss.migrateCampaignState(
        {
            "employees": [{"id": "e1", "name": "A"}],
            "auxiliaryBuildings": [
                {
                    "id": "guard_post",
                    "level": 2,
                    "assignedEmployeeIds": ["e1", "ghost", 42],
                    "upgradeWeeksRemaining": 3,
                    "upgradeTargetLevel": 99,
                }
            ],
        }
    )
    building = next(b for b in state["auxiliaryBuildings"] if b["id"] == "guard_post")
    assert building["assignedEmployeeIds"] == ["e1"]
    assert building["upgradeWeeksRemaining"] == 3
    assert building["upgradeTargetLevel"] <= 5  # capped at maxLevel


def test_missing_buildings_filled_from_defaults() -> None:
    state = ss.migrateCampaignState({"auxiliaryBuildings": [{"id": "guard_post", "level": 1}]})
    ids = [b["id"] for b in state["auxiliaryBuildings"]]
    assert "guard_post" in ids
    assert len(ids) > 1


def test_hospital_patients_filtered_to_roster() -> None:
    state = ss.migrateCampaignState(
        {
            "roster": [{"id": "r1", "name": "A"}],
            "hospital": {"patients": [{"characterId": "r1", "weeksRemaining": 1}, {"characterId": "ghost"}]},
        }
    )
    assert [p["characterId"] for p in state["hospital"]["patients"]] == ["r1"]


def test_loan_dropped_when_principal_zero() -> None:
    assert ss.migrateCampaignState({"activeLoan": {"principal": 0}})["activeLoan"] is None
    assert ss.migrateCampaignState({})["activeLoan"] is None
    ok = ss.migrateCampaignState({"activeLoan": {"principal": 1000, "interestRate": 0.1}})["activeLoan"]
    assert ok["principal"] == 1000 and ok["weeksRemaining"] >= 1


def test_market_demand_and_standing_dropped_unknown_keys() -> None:
    state = ss.migrateCampaignState(
        {"marketDemand": {"north_america": 50, "": 10, 42: 5, "broken": "x"}, "regionalStanding": {"north_america": 3}}
    )
    assert state["marketDemand"] == {"north_america": 50, "broken": 0}
    assert state["regionalStanding"] == {"north_america": 3}


def test_market_request_rejected_without_quantity() -> None:
    assert ss.migrateCampaignState({"marketRequest": {"quantity": 0}})["marketRequest"] is None
    ok = ss.migrateCampaignState({"marketRequest": {"quantity": 5, "pricePerHead": 100}})["marketRequest"]
    assert ok["quantity"] == 5


def test_weekly_reports_fallback_to_last() -> None:
    state = ss.migrateCampaignState({"lastWeeklyReport": {"week": 4, "netIncome": 100}})
    assert len(state["weeklyReports"]) == 1
    assert state["weeklyReports"][0]["week"] == 4
    assert state["lastWeeklyReport"]["week"] == 4


def test_campaign_script_normalized() -> None:
    state = ss.migrateCampaignState({"week": 40, "campaignScript": {"actId": "founding", "enteredWeek": 5}})
    assert state["campaignScript"]["actId"] == "expansion"
    assert state["campaignScript"]["enteredWeek"] == 31
    # no stored script -> fresh for the week
    state2 = ss.migrateCampaignState({"week": 10})
    assert state2["campaignScript"]["actId"] == "founding"


def test_event_history_and_cooldowns() -> None:
    state = ss.migrateCampaignState(
        {
            "eventHistory": [{"id": "e1", "week": 2}, "junk"],
            "eventCooldowns": {"raid": 3, 42: 1},
        }
    )
    assert state["eventHistory"] == [{"id": "e1", "week": 2}]
    assert state["eventCooldowns"] == {"raid": 3}


def test_read_campaign_from_storage_text() -> None:
    import json

    assert ss.readCampaignFromStorageText(None) is None
    assert ss.readCampaignFromStorageText("") is None
    assert ss.readCampaignFromStorageText("{broken") is None
    state = ss.readCampaignFromStorageText(json.dumps({"week": 7, "funds": 500}))
    assert state is not None and state["week"] == 7


def test_caravan_and_capture_normalization() -> None:
    state = ss.migrateCampaignState(
        {
            "caravans": [{"id": "c1", "name": "K", "status": "lost", "investment": -5}],
            "captureOperations": [{"id": "op1", "codename": "X", "captureChance": "nan"}],
        }
    )
    assert state["caravans"][0]["investment"] == 0
    assert state["captureOperations"][0]["captureChance"] == 0
