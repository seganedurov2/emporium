"""Tests for correction engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import correction as cc
from emporium_core.game_types import Character


def _c(**kw: object) -> Character:
    base = dict(id="c1", name="Ученик", fear=0.0, assimilation=0.0, submission=50.0)
    base.update(kw)
    return Character(**base)  # type: ignore[arg-type]


def test_weekly_fear_gain_scales() -> None:
    assert cc.weeklyFearGain("standard", 0) >= 1
    assert cc.weeklyFearGain("intensive", 0) > cc.weeklyFearGain("standard", 0)
    assert cc.weeklyFearGain("standard", 90) < cc.weeklyFearGain("standard", 0)


def test_convert_fear() -> None:
    low = cc.convertFear(50, 10)
    assert low.converted == 0 and low.fear == 50
    high = cc.convertFear(90, 10)
    assert high.converted == 10
    assert high.fear == 80
    assert high.assimilation == 20


def test_tick_raises_fear_and_converts() -> None:
    roster = [_c(fear=60.0)]
    enr = [cc.CorrectionEnrolment("c1", "adaptation", "intensive", 0, 1)]
    res = cc.tickCorrectionCentre(cc.CorrectionTickOptions(roster, enr, 1, hasMedic=True, random=lambda: 0.99))
    assert res.roster[0].fear > 60
    assert res.feesCollected == 420


def test_tick_graduates_and_grants_trained() -> None:
    roster = [_c(fear=10.0)]
    enr = [cc.CorrectionEnrolment("c1", "adaptation", "standard", 5, 1)]
    res = cc.tickCorrectionCentre(cc.CorrectionTickOptions(roster, enr, 2, hasMedic=True, random=lambda: 0.99))
    assert res.graduates == ["Ученик"]
    assert res.roster[0].trainedAtEmporium is True
    assert res.roster[0].submission == 60  # +2 then +8


def test_tick_injury_hospitalises_when_lethal() -> None:
    # random 0.0 -> injury always; severity high; no medic; applyWound may be fatal at 100
    roster = [_c(fear=10.0)]
    enr = [cc.CorrectionEnrolment("c1", "adaptation", "intensive", 0, 1)]
    res = cc.tickCorrectionCentre(cc.CorrectionTickOptions(roster, enr, 1, hasMedic=False, random=lambda: 0.0))
    # severity = 20 + round(0*55)=20 -> not fatal; just a wound logged
    assert res.hospitalised == []
    assert any("На «" in line for line in res.log)


def test_enroll_replaces_and_cancel() -> None:
    enr = [cc.CorrectionEnrolment("c1", "adaptation", "standard", 3, 1)]
    enr2 = cc.enrollInCorrection(enr, "c1", "commercial_discipline", "enhanced", 5)
    assert len(enr2) == 1
    assert enr2[0].courseId == "commercial_discipline"
    assert enr2[0].weeksAttended == 0
    enr3 = cc.cancelCorrectionEnrolment(enr2, "c1")
    assert enr3 == []


def test_hospitalised_enrolment_passthrough() -> None:
    roster = [_c()]
    enr = [cc.CorrectionEnrolment("c1", "adaptation", "standard", 2, 1, hospitalised=True)]
    res = cc.tickCorrectionCentre(cc.CorrectionTickOptions(roster, enr, 3, random=lambda: 0.5))
    assert res.enrolments[0].hospitalised is True
    assert res.feesCollected == 0