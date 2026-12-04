"""Parity tests for hospital engine — mirror of src/hospitalEngine.test.ts."""

from __future__ import annotations

import math

from emporium_core.engines import hospital as h
from emporium_core.game_types import Character, PregnancyState

_STAFF = h.HospitalStaffEffects(nurses=0, midwives=0, nurseBonus=0, midwifeBonus=0)


def _mother(**over: object) -> Character:
    base = dict(
        id="mother_1", name="Мать Тереза", gender="women", age=28,
        exactHealth=70, exactExhaustion=40, loyalty=50, region="region_1",
        assignedVenue="unassigned",
        pregnancy=PregnancyState("pregnant", 100, 0),
    )
    base.update(over)
    return Character(**base)  # type: ignore[arg-type]


def test_create_state_defaults() -> None:
    state = h.createHospitalState()
    assert state.wardCounts == {"ward_standard": 0, "ward_comfort": 0, "ward_surgical": 0, "ward_icu": 0}
    assert state.equipment == {"eq_sterile": 0, "eq_analgesia": 0, "eq_infant": 0, "eq_emergency": 0}
    assert state.patients == []
    assert state.ledger == []


def test_constants() -> None:
    assert h.GESTATION_DAYS == 140
    assert h.DAYS_PER_WEEK == 7
    assert h.TREATMENT_HEALTH_THRESHOLD == 40
    assert h.CRITICAL_TREATMENT_HEALTH == 15
    assert h.TREATMENT_TARGET_HEALTH == 85
    assert h.TREATMENT_MAX_WEEKS == 4
    assert h.PREGNANCY_RISK_ADMIT == 0.45
    assert h.COMPANY_PROPERTY_AGE_DAYS == 16 * 365


def test_ward_count_clamps() -> None:
    state = h.createHospitalState()
    state.wardCounts["ward_standard"] = -5
    state.equipment["eq_sterile"] = math.nan  # type: ignore[assignment]
    assert h.wardCount(state, "ward_standard") == 0
    assert h.equipmentStock(state.equipment, "eq_sterile") == 0


def test_total_beds_and_upkeep() -> None:
    state = h.createHospitalState()
    state.wardCounts["ward_standard"] = 2
    state.wardCounts["ward_icu"] = 1
    assert h.totalBeds(state) == 2 * 2 + 1 * 1
    state2 = h.createHospitalState()
    state2.wardCounts["ward_standard"] = 1
    assert h.weeklyUpkeep(state2) == 500


def test_quote_wards() -> None:
    cheap = h.quoteWards("ward_standard", 1, 20000, 1)
    assert cheap.affordable is True and cheap.locked is False
    rich = h.quoteWards("ward_icu", 1, 1000000, 1)
    assert rich.locked is True and "уровень больницы 3" in rich.lockReason
    unknown = h.quoteWards("nope", 1, 1000, 1)
    assert unknown.locked is True and unknown.affordable is False


def test_quote_equipment() -> None:
    item = next(i for i in h.HOSPITAL_EQUIPMENT if i.id == "eq_sterile")
    quote = h.quoteEquipment("eq_sterile", 3, 100000)
    assert quote.unitCost == item.cost
    assert quote.total == item.cost * 3
    assert quote.affordable is True
    assert h.quoteEquipment("eq_sterile", 3, 0).affordable is False


def test_interception() -> None:
    safe = h.rollInterception(10000, lambda: 0.9)
    assert safe.intercepted is False and safe.loss == 0
    hit = h.rollInterception(10000, lambda: 0.01)
    assert hit.intercepted is True and hit.loss == round(10000 * 0.35)


def test_needs_treatment() -> None:
    assert h.needsHospitalTreatment(Character(exactHealth=40)) is True
    assert h.needsHospitalTreatment(Character(exactHealth=41)) is False
    assert h.needsHospitalTreatment(Character(exactHealth=15)) is True
    assert h.needsHospitalTreatment(Character()) is False


def test_weekly_treatment_gain() -> None:
    ward = next(w for w in h.HOSPITAL_WARDS if w.id == "ward_icu")
    base = h.weeklyTreatmentGain(ward, _STAFF)
    boosted = h.weeklyTreatmentGain(ward, h.HospitalStaffEffects(0, 0, 20, 0))
    assert boosted > base
    assert h.weeklyTreatmentGain(None, _STAFF) == 8


def test_treatment_weeks() -> None:
    assert h.treatmentWeeks(84, 10) == 1
    assert h.treatmentWeeks(50, 10) == 4
    assert h.treatmentWeeks(10, 100) == 1
    assert h.treatmentWeeks(10, 1) == h.TREATMENT_MAX_WEEKS


def test_assess_treatment() -> None:
    healthy = h.assessTreatment({"eq_sterile": 1, "eq_analgesia": 1, "eq_infant": 1}, "ward_standard", _STAFF, 40, False)
    short = h.assessTreatment({}, "ward_standard", _STAFF, 40, False)
    assert len(short.missingItems) > len(healthy.missingItems)
    assert short.weeklyGain < healthy.weeklyGain
    assert short.weeks >= healthy.weeks


def test_assess_treatment_critical() -> None:
    critical = h.assessTreatment({}, "ward_icu", _STAFF, 10, True)
    assert "eq_emergency" in [i.id for i in critical.missingItems]


def test_book_treatment_no_bed() -> None:
    assert h.bookTreatmentStay(h.createHospitalState(), _mother(), _STAFF, 1) is None


def test_book_treatment_books() -> None:
    state = h.createHospitalState()
    state.wardCounts["ward_standard"] = 1
    booking = h.bookTreatmentStay(state, _mother(), _STAFF, 3)
    assert booking is not None
    assert booking.patient.admission == "treatment"
    assert booking.patient.weeksRemaining > 0
    assert (booking.patient.weeklyGain or 0) > 0


def test_complication_chance() -> None:
    healthy = _mother(exactHealth=90)
    unhealthy = _mother(exactHealth=20)
    roll = lambda: 0.3  # noqa: E731
    assert h.complicationChance(healthy, True, roll) is False
    assert h.complicationChance(unhealthy, True, roll) is True


def test_assess_delivery() -> None:
    stocked = h.assessDelivery({"eq_sterile": 1, "eq_analgesia": 1, "eq_infant": 1}, "ward_standard", False, _STAFF)
    bare = h.assessDelivery({}, "ward_standard", False, _STAFF)
    assert len(bare.missingItems) > len(stocked.missingItems)
    assert bare.equipmentPenalty >= stocked.equipmentPenalty
    assert bare.successChance <= stocked.successChance


def test_consume_equipment() -> None:
    stock = {"eq_sterile": 1, "eq_analgesia": 1, "eq_infant": 1, "eq_emergency": 0}
    assessment = h.assessDelivery(stock, "ward_standard", False, _STAFF)
    after = h.consumeEquipment(stock, assessment)
    assert after["eq_sterile"] == 0
    assert after["eq_emergency"] == 0
    after_c = h.consumeCareEquipment(stock, True)
    assert after_c["eq_emergency"] == 0


def test_assess_pregnancy_risk() -> None:
    risky = h.assessPregnancyRisk(_mother(exactHealth=10, exactExhaustion=90, age=40, pregnancy=PregnancyState("pregnant", 100, 0)), {})
    assert 0 < risky.score <= 1
    assert len(risky.reasons) > 0
    safe = h.assessPregnancyRisk(
        _mother(exactHealth=90, exactExhaustion=10, age=20, pregnancy=PregnancyState("pregnant", 10, 0)),
        {"eq_analgesia": 1, "eq_infant": 1},
    )
    assert safe.score < risky.score


def test_needs_observation() -> None:
    assert h.needsPregnancyObservation(Character(), {}) is False
    assert h.needsPregnancyObservation(Character(pregnancy=PregnancyState("pregnant", h.GESTATION_DAYS, 0)), {}) is False


def test_assess_observation() -> None:
    high = h.assessObservation({}, "ward_standard", _STAFF, h.PregnancyRisk(1.0, []))
    low = h.assessObservation({"eq_analgesia": 1, "eq_infant": 1}, "ward_icu", h.HospitalStaffEffects(5, 5, 50, 50), h.PregnancyRisk(0.0, []))
    assert high.survivalChance >= 15
    assert low.survivalChance <= 95
    assert high.weeks >= 1
    assert low.weeks <= 3


def test_recovery_weeks() -> None:
    base = h.recoveryWeeks(_STAFF, h.HOSPITAL_WARDS[0])
    boosted = h.recoveryWeeks(h.HospitalStaffEffects(0, 0, 0, 50), h.HOSPITAL_WARDS[3])
    assert base == 1
    assert boosted == 4


def test_advance_week_admits_term_mother() -> None:
    state = h.createHospitalState()
    state.wardCounts["ward_standard"] = 1
    mother = _mother(pregnancy=PregnancyState("pregnant", h.GESTATION_DAYS, 0))
    result = h.advanceHospitalWeek([mother], [], state, h.HospitalTickOptions(week=5, staff=_STAFF, hospitalLevel=1, random=lambda: 0.5))
    assert len(result.hospital.patients) == 1
    assert result.hospital.patients[0].admission == "birth"
    assert result.roster[0].pregnancy is not None and result.roster[0].pregnancy.status == "hospitalized"
    assert result.upkeep == 500