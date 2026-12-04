"""Bankruptcy procedure engine — port of ``src/bankruptcyEngine.ts``.

A filed case answers who initiated it (debtor or authorized bodies) and which
way out was chosen — through court + lawyers (financial recovery, external
management, settlement) or only through the bank/board (out-of-court
restructuring).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from emporium_core._js import js_round
from emporium_core.currency import format_money

BankruptcyInitiator = str
BankruptcyPath = str
BankruptcyProcedure = str
BankruptcyCaseStatus = str


@dataclass(slots=True)
class BankruptcyCase:
    id: str
    initiator: BankruptcyInitiator
    path: BankruptcyPath
    procedure: BankruptcyProcedure
    filedWeek: int
    weeksElapsed: int
    totalWeeks: int
    status: BankruptcyCaseStatus
    outcomeNote: str | None


@dataclass(frozen=True, slots=True)
class BankruptcyProcedureDefinition:
    id: BankruptcyProcedure
    title: str
    shortDescription: str
    durationWeeks: int
    weeklyFee: int
    loanMoratorium: bool
    debtHaircut: float
    reputationPenalty: int
    receivershipDuring: bool


COURT_PROCEDURES: list[BankruptcyProcedureDefinition] = [
    BankruptcyProcedureDefinition(
        "financial_recovery", "Финансовое оздоровление",
        "Суд утверждает план оздоровления: платежи по займам замораживаются, управление остаётся у должника.",
        8, 800, True, 0.4, 0, False,
    ),
    BankruptcyProcedureDefinition(
        "external_management", "Внешнее управление",
        "Внешний управляющий контролирует доходы и расходы синдиката на весь срок процедуры.",
        12, 1200, False, 0.25, 5, True,
    ),
    BankruptcyProcedureDefinition(
        "settlement_agreement", "Мировое соглашение",
        "Суд утверждает сделку с кредиторами: половина долга списывается, репутация страдает.",
        4, 600, True, 0.5, 10, False,
    ),
]

BANK_BOARD_PROCEDURE = BankruptcyProcedureDefinition(
    "settlement_agreement", "Внесудебное мировое соглашение",
    "Реструктуризация напрямую через банк и совет директоров — без суда и без юристов.",
    6, 400, True, 0.35, 0, False,
)

INITIATOR_LABELS: dict[str, str] = {
    "debtor": "Сам должник",
    "authorized_bodies": "Уполномоченные органы",
}

PATH_LABELS: dict[str, str] = {
    "court": "Через суд и юристов",
    "bank_board": "Только через банк или совет директоров",
}


def get_procedure_definition(path: BankruptcyPath, procedure: BankruptcyProcedure) -> BankruptcyProcedureDefinition:
    if path == "bank_board":
        return BANK_BOARD_PROCEDURE
    return next((d for d in COURT_PROCEDURES if d.id == procedure), COURT_PROCEDURES[0])


_case_counter = 0


def file_bankruptcy_case(
    initiator: BankruptcyInitiator,
    path: BankruptcyPath,
    procedure: BankruptcyProcedure,
    week: int,
) -> BankruptcyCase:
    global _case_counter
    definition = get_procedure_definition(path, procedure)
    _case_counter += 1
    return BankruptcyCase(
        id=f"bankruptcy_{week}_{_case_counter}",
        initiator=initiator,
        path=path,
        procedure=procedure,
        filedWeek=week,
        weeksElapsed=0,
        totalWeeks=definition.durationWeeks,
        status="active",
        outcomeNote=None,
    )


@dataclass(slots=True)
class BankruptcyWeekResult:
    updatedCase: BankruptcyCase
    resolved: bool
    logs: list[str]
    weeklyFee: int
    loanMoratorium: bool
    receivershipDuring: bool
    debtHaircut: float
    reputationPenalty: int


def _resolution_note(bankruptcy_case: BankruptcyCase, definition: BankruptcyProcedureDefinition) -> str:
    haircut = js_round(definition.debtHaircut * 100)
    if bankruptcy_case.procedure == "financial_recovery":
        return (
            f"План финансового оздоровления выполнен: долг реструктурирован (-{haircut}%), "
            f"синдикат выходит из банкротства под контролем должника."
        )
    if bankruptcy_case.procedure == "external_management":
        return f"Внешнее управление завершено: долг сокращён на {haircut}%, управление возвращено совету директоров."
    if bankruptcy_case.path == "bank_board":
        return f"Внесудебное соглашение с банком и советом директоров закрыто: {haircut}% долга реструктурировано."
    return f"Мировое соглашение утверждено судом: {haircut}% долга списано, синдикат выходит из банкротства."


def advance_bankruptcy_week(bankruptcy_case: BankruptcyCase) -> BankruptcyWeekResult:
    definition = get_procedure_definition(bankruptcy_case.path, bankruptcy_case.procedure)
    weeks_elapsed = bankruptcy_case.weeksElapsed + 1
    resolved = weeks_elapsed >= bankruptcy_case.totalWeeks
    logs: list[str] = []

    if resolved:
        logs.append(
            f"ПРОЦЕДУРА БАНКРОТСТВА ЗАВЕРШЕНА: «{definition.title}» "
            f"({PATH_LABELS[bankruptcy_case.path]}). {_resolution_note(bankruptcy_case, definition)}"
        )
    else:
        effects: list[str] = []
        if definition.loanMoratorium:
            effects.append("мораторий на платежи по займам")
        if definition.receivershipDuring:
            effects.append("внешнее управление доходами")
        effects.append(f"сборы {format_money(definition.weeklyFee)}/нед.")
        logs.append(
            f"ПРОЦЕДУРА БАНКРОТСТВА: «{definition.title}» — неделя {weeks_elapsed}/"
            f"{bankruptcy_case.totalWeeks} ({', '.join(effects)})."
        )

    updated = replace(
        bankruptcy_case,
        weeksElapsed=weeks_elapsed,
        status="resolved" if resolved else "active",
        outcomeNote=_resolution_note(bankruptcy_case, definition) if resolved else None,
    )
    return BankruptcyWeekResult(
        updatedCase=updated,
        resolved=resolved,
        logs=logs,
        weeklyFee=definition.weeklyFee,
        loanMoratorium=definition.loanMoratorium,
        receivershipDuring=definition.receivershipDuring,
        debtHaircut=definition.debtHaircut if resolved else 0,
        reputationPenalty=definition.reputationPenalty if resolved else 0,
    )