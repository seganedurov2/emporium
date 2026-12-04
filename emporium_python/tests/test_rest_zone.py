"""Parity port of src/restZoneEngine.test.ts."""

from __future__ import annotations

from emporium_core.engines.rest_zone import (
    REST_ATTENDANT_SUBMISSION,
    REST_PROGRAM,
    REST_SEAT_BASE_COST,
    REST_SEAT_UPKEEP,
    REST_ZONE_BASE_SEATS,
    REST_ZONE_TIERS,
    RestAttendant,
    RestZoneAvailability,
    active_attendants,
    admit_to_rest,
    advance_rest_zone_week,
    attendant_submission_gain,
    create_rest_zone_state,
    find_placement,
    free_rest_slots,
    is_attendant,
    next_rest_seat_cost,
    normalize_rest_zone,
    quote_rest_seat,
    recommended_attendant_count,
    rest_eligibility,
    rest_program_cost,
    rest_zone_capacity,
    rest_zone_name,
    rest_zone_weekly_upkeep,
    resting_character_ids,
)
from emporium_core.game_types import Character, PregnancyState


def _character(**overrides: object) -> Character:
    base = {
        "id": "char_1", "name": "Тестовый", "gender": "women", "age": 25,
        "exactHealth": 60, "exactExhaustion": 80, "loyalty": 50, "region": "region_1",
        "assignedVenue": "trade", "exhaustionLevel": "Exhausted", "healthLevel": "Fair",
        "skinCondition": "Clear", "submission": 50,
    }
    base.update(overrides)
    return Character(**base)  # type: ignore[arg-type]


CHAR = _character()
ATT = RestAttendant(id="att_1", name="Надзиратель", skill=60)
_AVAIL = RestZoneAvailability()


def test_create_state() -> None:
    s = create_rest_zone_state()
    assert s.seats == REST_ZONE_BASE_SEATS
    assert s.attendantIds == []
    assert s.placements == []
    assert s.totalWeeksHosted == 0
    assert s.totalSpent == 0


def test_rest_program() -> None:
    assert REST_PROGRAM.weeks == 4
    assert REST_PROGRAM.weekly_cost == 1800
    assert REST_PROGRAM.exhaustion_recovery == 22
    assert REST_PROGRAM.health_recovery == 9
    assert REST_PROGRAM.loyalty_recovery == 2
    assert REST_PROGRAM.submission_recovery == 1
    assert REST_PROGRAM.skin_recovery is True
    assert rest_program_cost() == REST_PROGRAM.weeks * REST_PROGRAM.weekly_cost


def test_capacity() -> None:
    s = create_rest_zone_state()
    assert rest_zone_capacity(s) == 3
    s.seats = 12
    assert rest_zone_capacity(s) == 12


def test_next_seat_cost() -> None:
    s = create_rest_zone_state()
    assert next_rest_seat_cost(s) == REST_SEAT_BASE_COST
    s.seats = 4
    n = next_rest_seat_cost(s)
    assert n > REST_SEAT_BASE_COST
    s.seats = 5
    assert next_rest_seat_cost(s) > n


def test_upkeep() -> None:
    s = create_rest_zone_state()
    assert rest_zone_weekly_upkeep(s) == REST_ZONE_BASE_SEATS * REST_SEAT_UPKEEP
    s.seats = 10
    assert rest_zone_weekly_upkeep(s) == 10 * REST_SEAT_UPKEEP


def test_quote() -> None:
    s = create_rest_zone_state()
    assert quote_rest_seat(s, 100000).affordable is True
    assert quote_rest_seat(s, 100000).seats_after == s.seats + 1
    assert quote_rest_seat(s, 0).affordable is False


def test_recommended_attendants() -> None:
    assert recommended_attendant_count(0) == 1
    assert recommended_attendant_count(3) == 1
    assert recommended_attendant_count(4) == 1
    assert recommended_attendant_count(5) == 2
    assert recommended_attendant_count(12) == 3


def test_active_attendants() -> None:
    s = create_rest_zone_state()
    s.attendantIds = ["att_1", "att_gone"]
    active = active_attendants(s, [ATT])
    assert len(active) == 1
    assert active[0].id == "att_1"


def test_is_attendant() -> None:
    s = create_rest_zone_state()
    s.attendantIds = ["att_1"]
    assert is_attendant(s, "att_1") is True
    assert is_attendant(s, "att_2") is False


def test_attendant_submission_gain() -> None:
    assert attendant_submission_gain([]) == 0
    assert attendant_submission_gain([RestAttendant("att_1", "x", 60)]) == REST_ATTENDANT_SUBMISSION + 60 // 50
    two = attendant_submission_gain([RestAttendant("att_1", "x", 60), RestAttendant("att_2", "y", 30)])
    assert two == 2 * REST_ATTENDANT_SUBMISSION + 60 // 50 + 30 // 50


def test_eligibility() -> None:
    assert rest_eligibility(CHAR, create_rest_zone_state(), RestZoneAvailability(hospitalPatientIds=["char_1"])).eligible is False
    assert "больнице" in rest_eligibility(CHAR, create_rest_zone_state(), RestZoneAvailability(hospitalPatientIds=["char_1"])).reason
    assert "поле" in rest_eligibility(CHAR, create_rest_zone_state(), RestZoneAvailability(busyCharacterIds=["char_1"])).reason

    s = create_rest_zone_state()
    s.placements.append(admit_to_rest(CHAR, 1))
    assert "уже на отдыхе" in rest_eligibility(CHAR, s, _AVAIL).reason

    preg = _character(pregnancy=PregnancyState(status="hospitalized", daysPregnant=100, hospitalWeeksRemaining=1))
    assert "родовом" in rest_eligibility(preg, create_rest_zone_state(), _AVAIL).reason

    stable = _character(exhaustionLevel="Rested", exactExhaustion=10, healthLevel="Good", skinCondition="Flawless")
    assert "хорошо" in rest_eligibility(stable, create_rest_zone_state(), _AVAIL).reason

    full = create_rest_zone_state()
    full.placements = [admit_to_rest(_character(id=f"c{i}"), 1) for i in range(3)]
    assert "нет свободных мест" in rest_eligibility(CHAR, full, _AVAIL).reason

    ok = rest_eligibility(CHAR, create_rest_zone_state(), _AVAIL)
    assert ok.eligible is True and ok.reason == ""


def test_admit_and_placement_helpers() -> None:
    p = admit_to_rest(CHAR, 5)
    assert p.characterId == "char_1"
    assert p.characterName == "Тестовый"
    assert p.programName == REST_PROGRAM.name
    assert p.weeksTotal == REST_PROGRAM.weeks
    assert p.weeksRemaining == REST_PROGRAM.weeks
    assert p.admittedWeek == 5
    assert p.returnVenue == "trade"

    s = create_rest_zone_state()
    assert free_rest_slots(s) == 3
    assert resting_character_ids(s) == []
    assert find_placement(s, "char_1") is None
    s.placements.append(p)
    assert free_rest_slots(s) == 2
    assert "char_1" in resting_character_ids(s)
    assert find_placement(s, "char_1") is p


def test_advance_recovers() -> None:
    s = create_rest_zone_state()
    s.placements = [admit_to_rest(CHAR, 1)]
    result = advance_rest_zone_week(s, [CHAR], [], _AVAIL, 1)
    rested = result.roster[0]
    assert rested.exactExhaustion == max(0, CHAR.exactExhaustion - REST_PROGRAM.exhaustion_recovery)
    assert rested.exactHealth == min(100, CHAR.exactHealth + REST_PROGRAM.health_recovery)
    assert result.state.placements[0].weeksRemaining == 3
    assert result.state.totalWeeksHosted == 1


def test_advance_discharges() -> None:
    s = create_rest_zone_state()
    p = admit_to_rest(CHAR, 1)
    p.weeksRemaining = 1
    s.placements = [p]
    result = advance_rest_zone_week(s, [CHAR], [], _AVAIL, 2)
    assert "Тестовый" in result.discharged
    assert result.state.placements == []


def test_auto_admit() -> None:
    s = create_rest_zone_state()
    result = advance_rest_zone_week(s, [CHAR], [ATT], _AVAIL, 1)
    assert len(result.state.placements) > 0
    assert any("ЗОНА ОТДЫХА" in log for log in result.logs)


def test_no_auto_admit_without_attendants() -> None:
    s = create_rest_zone_state()
    result = advance_rest_zone_week(s, [CHAR], [], _AVAIL, 1)
    assert result.state.placements == []


def test_skin_improves_on_finish() -> None:
    s = create_rest_zone_state()
    p = admit_to_rest(CHAR, 1)
    p.weeksRemaining = 1
    s.placements = [p]
    char = _character(skinCondition="Irritated")
    result = advance_rest_zone_week(s, [char], [], _AVAIL, 1)
    assert result.roster[0].skinCondition == "Blemished"


def test_normalize() -> None:
    assert normalize_rest_zone(None, []) == create_rest_zone_state()
    assert normalize_rest_zone("bad", []) == create_rest_zone_state()
    assert normalize_rest_zone({"level": 3}, [], []).seats == REST_ZONE_TIERS[2].seats
    assert normalize_rest_zone({"seats": 0}, [], []).seats == REST_ZONE_BASE_SEATS
    st = normalize_rest_zone({"seats": 2, "placements": [admit_to_rest(CHAR, 1), admit_to_rest(CHAR, 1)]}, [CHAR], [])
    assert len(st.placements) <= st.seats
    assert all(p.programName == REST_PROGRAM.name for p in st.placements)


def test_names() -> None:
    assert rest_zone_name(3) == REST_ZONE_TIERS[0].name
    assert rest_zone_name(5) == REST_ZONE_TIERS[1].name
    assert rest_zone_name(12) == REST_ZONE_TIERS[3].name
    assert REST_ZONE_TIERS[3].name in rest_zone_name(13)
    assert " I" in rest_zone_name(13)
    assert " II" in rest_zone_name(14)