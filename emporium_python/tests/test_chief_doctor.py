"""Tests for chief doctor engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import chief_doctor as cd
from emporium_core.engines.employees import midSpecialtyWage
from emporium_core.engines.hospital import HospitalState
from emporium_core.finance_types import WeeklyExpenses, WeeklyFinanceReport, WeeklyRevenue


def _input(**kw: object) -> cd.ChiefDoctorInput:
    base = dict(
        week=5, funds=50000.0, hospital=HospitalState(), hospitalLevel=1,
        hospitalUpgradeCost=20000.0, hospitalUpgradeBenefit="лучше палаты",
        nurses=1, midwives=1, clinicians=0, psychologists=0, medicalWages=500.0,
        recommendedDoctors=2, recommendedNurses=2, recommendedPsychologists=1,
        psychologistCases=0, waitingForBed=0, waitingForObservation=0, waitingForTreatment=0,
        hiringSlots=12, employeeCount=12, weeklyReport=None,
    )
    base.update(kw)
    return cd.ChiefDoctorInput(**base)  # type: ignore[arg-type]


def test_no_report_verdict() -> None:
    rep = cd.buildChiefDoctorReport(_input())
    assert "Финансовый отчёт" in rep.assessment.verdict
    assert rep.assessment.runwayWeeks is None


def test_unbuilt_hospital_request() -> None:
    rep = cd.buildChiefDoctorReport(_input(hospitalLevel=0))
    ids = {r.id for r in rep.requests}
    assert "req_building" in ids
    assert any(p.id == "prop_build_hospital" for p in rep.proposals)


def test_deficit_runway() -> None:
    report = WeeklyFinanceReport(
        week=4,
        revenue=WeeklyRevenue(venue=1000, caravans=0, captureOps=0, contracts=0, salon=0),
        expenses=WeeklyExpenses(wages=3000, hospital=0, restZone=0, staffSlots=0, loanPayment=0),
        netIncome=-2000, treasuryAfter=1000,
    )
    rep = cd.buildChiefDoctorReport(_input(weeklyReport=report))
    assert rep.assessment.netIncome == -2000
    assert rep.assessment.runwayWeeks == 25  # 50000 / 2000
    assert any(r.id == "req_budget_deficit" for r in rep.requests)


def test_nurse_shortage_proposal() -> None:
    rep = cd.buildChiefDoctorReport(_input(nurses=0, recommendedNurses=2))
    prop = next(p for p in rep.proposals if p.id == "prop_hire_nurse")
    assert prop.specialty == "nurse"
    assert prop.weeklyCost == midSpecialtyWage("nurse")


def test_staff_full_slot_proposal() -> None:
    rep = cd.buildChiefDoctorReport(_input(employeeCount=12, hiringSlots=12))
    prop = next(p for p in rep.proposals if p.id == "prop_buy_slot")
    assert prop.kind == "buy_slot"


def test_equipment_and_ward_proposals() -> None:
    rep = cd.buildChiefDoctorReport(_input(hospitalLevel=2, hospitalUpgradeCost=None))
    assert any(p.kind == "buy_equipment" for p in rep.proposals)
    assert any(p.kind == "buy_ward" for p in rep.proposals)


def test_proposal_cap_and_sort() -> None:
    rep = cd.buildChiefDoctorReport(_input(hospitalLevel=3, hospitalUpgradeCost=None, waitingForBed=2))
    assert len(rep.proposals) <= 10
    ranks = [cd.PRIORITY_RANK[p.priority] for p in rep.proposals]
    assert ranks == sorted(ranks)


def test_labels() -> None:
    assert cd.requestKindLabel("staff") == "Персонал"
    assert cd.proposalKindLabel("hire") == "Найм"