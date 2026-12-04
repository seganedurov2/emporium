"""Tests for bankruptcy engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import bankruptcy as bk


def test_get_procedure_definition() -> None:
    assert bk.get_procedure_definition("bank_board", "financial_recovery") is bk.BANK_BOARD_PROCEDURE
    court = bk.get_procedure_definition("court", "external_management")
    assert court.id == "external_management"
    assert bk.get_procedure_definition("court", "unknown") is bk.COURT_PROCEDURES[0]


def test_file_case_uses_definition_duration() -> None:
    case = bk.file_bankruptcy_case("debtor", "court", "financial_recovery", 10)
    assert case.totalWeeks == 8
    assert case.status == "active"
    assert case.weeksElapsed == 0
    assert case.id.startswith("bankruptcy_10_")


def test_advance_not_resolved_reports_effects() -> None:
    case = bk.file_bankruptcy_case("debtor", "court", "financial_recovery", 1)
    res = bk.advance_bankruptcy_week(case)
    assert res.resolved is False
    assert res.updatedCase.weeksElapsed == 1
    assert res.weeklyFee == 800
    assert res.loanMoratorium is True
    assert res.debtHaircut == 0
    assert res.reputationPenalty == 0
    assert res.updatedCase.outcomeNote is None
    assert "неделя 1/8" in res.logs[0]


def test_advance_resolves_applies_haircut_and_penalty() -> None:
    case = bk.file_bankruptcy_case("authorized_bodies", "court", "settlement_agreement", 1)
    for _ in range(case.totalWeeks):
        res = bk.advance_bankruptcy_week(case)
        case = res.updatedCase
    assert res.resolved is True
    assert case.status == "resolved"
    assert res.debtHaircut == 0.5
    assert res.reputationPenalty == 10
    assert case.outcomeNote is not None
    assert "ПРОЦЕДУРА БАНКРОТСТВА ЗАВЕРШЕНА" in res.logs[0]


def test_bank_board_path_overrides_procedure() -> None:
    case = bk.file_bankruptcy_case("debtor", "bank_board", "external_management", 5)
    assert case.totalWeeks == 6
    res = bk.advance_bankruptcy_week(case)
    assert res.weeklyFee == 400
    assert res.receivershipDuring is False