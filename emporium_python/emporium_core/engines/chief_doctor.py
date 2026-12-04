"""Chief doctor engine — port of ``src/chiefDoctorEngine.ts``.

Runs the hospital as a business: reads the last weekly finance report, weighs ward
upkeep and medical payroll against revenue, then issues requests (the diagnosis)
and proposals (the treatment plan), each flagged affordable / budget-straining.
Pure: builds a report from a plain input snapshot.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from emporium_core.currency import format_money
from emporium_core.engines.employees import (
    HIRING_SLOT_UPKEEP,
    midSpecialtyWage,
    nextHiringSlotCost,
)
from emporium_core.engines.hospital import (
    HOSPITAL_EQUIPMENT,
    HOSPITAL_WARDS,
    HospitalState,
    equipmentStock,
    getEquipmentDefinition,
    getWardDefinition,
    wardCount,
    weeklyUpkeep,
)
from emporium_core.finance_types import WeeklyFinanceReport

MAX_WARD_PROPOSALS_PER_TYPE = 4
EQUIPMENT_RESERVE_DELIVERIES = 3
EQUIPMENT_TARGET_DELIVERIES = 4
PROPOSAL_CAP = 10

ChiefDoctorPriority = str
ChiefDoctorRequestKind = str
ChiefDoctorProposalKind = str

PRIORITY_RANK: dict[str, int] = {"critical": 0, "high": 1, "medium": 2, "low": 3}

PRIORITY_LABELS: dict[str, str] = {
    "critical": "Критично", "high": "Высокий", "medium": "Средний", "low": "Низкий",
}


@dataclass(slots=True)
class ChiefDoctorRequest:
    id: str
    kind: ChiefDoctorRequestKind
    priority: ChiefDoctorPriority
    title: str
    detail: str


@dataclass(slots=True)
class ChiefDoctorProposal:
    id: str
    kind: ChiefDoctorProposalKind
    priority: ChiefDoctorPriority
    title: str
    detail: str
    benefit: str
    cost: float
    weeklyCost: float  # noqa: N815
    affordable: bool
    blockReason: str  # noqa: N815
    strainsBudget: bool  # noqa: N815
    quantity: int | None = None
    specialty: str | None = None
    wardId: str | None = None  # noqa: N815
    equipmentId: str | None = None  # noqa: N815


@dataclass(slots=True)
class ChiefDoctorAssessment:
    income: float
    expenses: float
    netIncome: float  # noqa: N815
    hospitalExpenses: float  # noqa: N815
    funds: float
    runwayWeeks: int | None  # noqa: N815
    verdict: str


@dataclass(slots=True)
class ChiefDoctorReport:
    week: int
    assessment: ChiefDoctorAssessment
    requests: list[ChiefDoctorRequest]
    proposals: list[ChiefDoctorProposal]


@dataclass(slots=True)
class ChiefDoctorInput:
    week: int
    funds: float
    hospital: HospitalState
    hospitalLevel: int  # noqa: N815
    hospitalUpgradeCost: float | None  # noqa: N815
    hospitalUpgradeBenefit: str  # noqa: N815
    nurses: int
    midwives: int
    clinicians: int
    psychologists: int
    medicalWages: float  # noqa: N815
    recommendedDoctors: int  # noqa: N815
    recommendedNurses: int  # noqa: N815
    recommendedPsychologists: int  # noqa: N815
    psychologistCases: int  # noqa: N815
    waitingForBed: int  # noqa: N815
    waitingForObservation: int  # noqa: N815
    waitingForTreatment: int  # noqa: N815
    hiringSlots: int  # noqa: N815
    employeeCount: int  # noqa: N815
    weeklyReport: WeeklyFinanceReport | None  # noqa: N815


def _mid_wage(specialty: str) -> int:
    return midSpecialtyWage(specialty)


def _sort_by_priority(items: list[ChiefDoctorRequest]) -> list[ChiefDoctorRequest]:
    return sorted(items, key=lambda r: PRIORITY_RANK[r.priority])


def _sort_proposals(items: list[ChiefDoctorProposal]) -> list[ChiefDoctorProposal]:
    return sorted(items, key=lambda p: (PRIORITY_RANK[p.priority], 0 if p.affordable else 1))


def buildChiefDoctorReport(input: ChiefDoctorInput) -> ChiefDoctorReport:  # noqa: A002
    report = input.weeklyReport
    if report is not None:
        rev = report.revenue
        income = (
            rev.venue + rev.caravans + rev.captureOps + rev.contracts + rev.salon
            + (rev.city or 0)
        )
        exp = report.expenses
        expenses = (
            exp.wages + exp.hospital + exp.restZone + exp.staffSlots + exp.loanPayment
            + (exp.city or 0)
        )
    else:
        income = 0.0
        expenses = 0.0
    net_income = income - expenses
    hospital_expenses = weeklyUpkeep(input.hospital) + input.medicalWages
    runway_weeks = math.floor(input.funds / max(1, -net_income)) if net_income < 0 else None
    slot_available = input.employeeCount < input.hiringSlots
    has_financials = report is not None

    if report is None:
        verdict = "Финансовый отчёт ещё не составлен — первая неделя не завершена. Доходы и расходы неизвестны, решения принимаются по казне."
    elif input.hospitalLevel <= 0:
        verdict = "Больница не построена. Без здания нет ни палат, ни дежурных, ни ухода — постройка идёт первой в списке."
    elif net_income < 0:
        verdict = f"Больница работает в убыток: каждую неделю компания теряет {format_money(abs(net_income))}. При таком раскладе казны хватит на {runway_weeks} нед. — нанимать и закупать можно только самое необходимое."
    else:
        verdict = f"Доходы покрывают расходы с профицитом {format_money(net_income)} в неделю. Больница может расти: палаты, персонал и расходники закупаются без ущерба казне."

    requests: list[ChiefDoctorRequest] = []
    proposals: list[ChiefDoctorProposal] = []

    if net_income < 0:
        requests.append(ChiefDoctorRequest(
            "req_budget_deficit", "budget", "critical", "Дефицит бюджета",
            f"Расходы превышают доходы на {format_money(abs(net_income))} в неделю. Казны хватит на {runway_weeks} нед.",
        ))

    if input.hospitalLevel <= 0:
        requests.append(ChiefDoctorRequest(
            "req_building", "building", "critical", "Построить больницу",
            "Здание не построено: палат нет, роженицы и больные остаются без ухода.",
        ))
        if input.hospitalUpgradeCost is not None:
            cost = input.hospitalUpgradeCost
            proposals.append(ChiefDoctorProposal(
                "prop_build_hospital", "upgrade_hospital", "critical", "Построить больницу",
                f"Стоимость строительства {format_money(cost)}.", input.hospitalUpgradeBenefit,
                cost, 0, input.funds >= cost,
                "" if input.funds >= cost else "Не хватает средств на строительство", False,
            ))

    if input.hospitalLevel > 0 and input.nurses + input.midwives == 0:
        requests.append(ChiefDoctorRequest(
            "req_no_staff", "staff", "critical", "Нет медперсонала на дежурстве",
            "Без медсестёр и акушерок наблюдение за беременными и лечение персонала приостановлены.",
        ))

    if input.hospitalLevel > 0 and input.nurses < input.recommendedNurses:
        requests.append(ChiefDoctorRequest(
            "req_nurse_shortage", "staff", "critical" if input.nurses == 0 else "medium",
            f"Медсестёр меньше нормы ({input.nurses} из {input.recommendedNurses})",
            "По нагрузке пациентов нужно больше медсестёр — уход и лечение замедляются.",
        ))
        wage = _mid_wage("nurse")
        proposals.append(ChiefDoctorProposal(
            "prop_hire_nurse", "hire", "critical" if input.nurses == 0 else "high", "Нанять медсестру",
            f"Зарплата около {format_money(wage)}/нед.", "+уход на палатах, быстрее восстановление пациентов",
            0, wage, slot_available,
            "" if slot_available else "Штат заполнен — купите место в отделе кадров",
            has_financials and net_income < wage, specialty="nurse",
        ))

    if input.hospitalLevel > 0 and input.midwives < max(1, math.ceil(input.recommendedNurses / 2)):
        requests.append(ChiefDoctorRequest(
            "req_midwife_shortage", "staff", "high" if input.midwives == 0 else "medium",
            f"Акушерок меньше нормы ({input.midwives})",
            "Акушерки повышают исход родов и сокращают восстановление после них.",
        ))
        wage = _mid_wage("midwife")
        proposals.append(ChiefDoctorProposal(
            "prop_hire_midwife", "hire", "high" if input.midwives == 0 else "medium", "Нанять акушерку",
            f"Зарплата около {format_money(wage)}/нед.", "+исходы родов, короче восстановление",
            0, wage, slot_available,
            "" if slot_available else "Штат заполнен — купите место в отделе кадров",
            has_financials and net_income < wage, specialty="midwife",
        ))

    if input.hospitalLevel > 0 and input.clinicians < input.recommendedDoctors:
        requests.append(ChiefDoctorRequest(
            "req_doctor_shortage", "staff", "medium",
            f"Врачей меньше нормы ({input.clinicians} из {input.recommendedDoctors})",
            "Врачебный контроль нужен на каждые несколько пациентов.",
        ))
        wage = _mid_wage("clinician")
        proposals.append(ChiefDoctorProposal(
            "prop_hire_clinician", "hire", "medium", "Нанять врача",
            f"Зарплата около {format_money(wage)}/нед.", "врачебный контроль приёмов",
            0, wage, slot_available,
            "" if slot_available else "Штат заполнен — купите место в отделе кадров",
            has_financials and net_income < wage, specialty="clinician",
        ))

    if input.hospitalLevel > 0 and input.psychologists < input.recommendedPsychologists and input.psychologistCases > 0:
        requests.append(ChiefDoctorRequest(
            "req_psychologist_shortage", "staff", "medium",
            f"Психологических случаев больше, чем психологов ({input.psychologistCases} случаев)",
            "Выгорание и плохое здоровье остаются без разбора.",
        ))
        wage = _mid_wage("psychologist")
        proposals.append(ChiefDoctorProposal(
            "prop_hire_psychologist", "hire", "medium", "Нанять психолога",
            f"Зарплата около {format_money(wage)}/нед.",
            f"разбор до {max(1, math.ceil(input.psychologistCases / max(1, input.recommendedPsychologists)))} случаев в неделю",
            0, wage, slot_available,
            "" if slot_available else "Штат заполнен — купите место в отделе кадров",
            has_financials and net_income < wage, specialty="psychologist",
        ))

    if input.employeeCount >= input.hiringSlots:
        slot_cost = nextHiringSlotCost(input.hiringSlots)
        requests.append(ChiefDoctorRequest(
            "req_slots", "staff", "medium", "Штат заполнен",
            f"Все {input.hiringSlots} мест заняты — новые наймы невозможны без покупки места.",
        ))
        proposals.append(ChiefDoctorProposal(
            "prop_buy_slot", "buy_slot", "medium", "Открыть место в штате",
            f"Цена {format_money(slot_cost)}, содержание {format_money(HIRING_SLOT_UPKEEP)}/нед.",
            "снимает лимит на наймы", slot_cost, HIRING_SLOT_UPKEEP,
            input.funds >= slot_cost,
            "" if input.funds >= slot_cost else "Не хватает средств",
            has_financials and net_income < HIRING_SLOT_UPKEEP,
        ))

    if input.waitingForBed > 0:
        requests.append(ChiefDoctorRequest(
            "req_waiting_bed", "ward", "high", f"{input.waitingForBed} рожениц(ы) ждут палат",
            "Срок вышел, а свободных коек нет — каждая неделя ожидания рискованна.",
        ))
    if input.waitingForObservation > 0:
        requests.append(ChiefDoctorRequest(
            "req_waiting_observation", "ward", "high",
            f"{input.waitingForObservation} беременность под риском без наблюдения",
            "Медперсонал оценил случай как рискованный, но палаты заняты.",
        ))
    if input.waitingForTreatment > 0:
        requests.append(ChiefDoctorRequest(
            "req_waiting_treatment", "ward", "high",
            f"{input.waitingForTreatment} сотрудник(ов) ждут лечения",
            "Здоровье в опасной зоне, а свободных палат нет.",
        ))

    depleted = [
        item for item in HOSPITAL_EQUIPMENT
        if item.timing == "always" and equipmentStock(input.hospital.equipment, item.id) < item.perDelivery
    ]
    if input.hospitalLevel > 0 and depleted:
        requests.append(ChiefDoctorRequest(
            "req_equipment", "equipment", "high",
            f"Закончились расходники: {', '.join(item.name for item in depleted)}",
            "Следующий приём пройдёт без них — исходы будут хуже.",
        ))

    if input.hospitalLevel > 0:
        for item in HOSPITAL_EQUIPMENT:
            stock = equipmentStock(input.hospital.equipment, item.id)
            if stock >= item.perDelivery * EQUIPMENT_RESERVE_DELIVERIES:
                continue
            quantity = max(item.perDelivery * EQUIPMENT_TARGET_DELIVERIES - stock, 1)
            cost = item.cost * quantity
            proposals.append(ChiefDoctorProposal(
                f"prop_equipment_{item.id}", "buy_equipment",
                "high" if any(e.id == item.id for e in depleted) else "low",
                f"Закупить «{item.name}» ×{quantity}",
                f"На складе {stock}, расход {item.perDelivery} на приём.",
                (
                    f"резерв на {EQUIPMENT_TARGET_DELIVERIES} приёмов, исход +{item.missingPenalty} каждый"
                    if item.timing == "always"
                    else "нужен при осложнениях — страховка для тяжёлых родов"
                ),
                cost, 0, input.funds >= cost,
                "" if input.funds >= cost else "Не хватает средств", False,
                quantity=quantity, equipmentId=item.id,
            ))

    if input.hospitalLevel > 0:
        waiting = input.waitingForBed + input.waitingForObservation + input.waitingForTreatment
        for ward in HOSPITAL_WARDS:
            owned = wardCount(input.hospital, ward.id)
            if owned >= MAX_WARD_PROPOSALS_PER_TYPE:
                continue
            if input.hospitalLevel < ward.requiredHospitalLevel:
                continue
            proposals.append(ChiefDoctorProposal(
                f"prop_ward_{ward.id}", "buy_ward", "high" if waiting > 0 else "low",
                f"Купить «{ward.name}»",
                f"{ward.beds} койк(и), качество ухода {ward.quality}, содержание {format_money(ward.weeklyUpkeep)}/нед.",
                f"+{ward.beds} койки, уход качества {ward.quality}",
                ward.cost, ward.weeklyUpkeep, input.funds >= ward.cost,
                "" if input.funds >= ward.cost else "Не хватает средств",
                has_financials and net_income < ward.weeklyUpkeep,
                quantity=1, wardId=ward.id,
            ))

    if input.hospitalLevel > 0 and input.hospitalUpgradeCost is not None:
        cost = input.hospitalUpgradeCost
        requests.append(ChiefDoctorRequest(
            "req_level", "building", "low", f"Уровень больницы {input.hospitalLevel} из 3",
            "Повышение уровня открывает лучшие палаты и увеличивает бонусы ухода.",
        ))
        proposals.append(ChiefDoctorProposal(
            "prop_upgrade_hospital", "upgrade_hospital", "medium",
            f"Улучшить больницу до уровня {input.hospitalLevel + 1}",
            f"Стоимость {format_money(cost)}.", input.hospitalUpgradeBenefit,
            cost, 0, input.funds >= cost,
            "" if input.funds >= cost else "Не хватает средств", False,
        ))

    return ChiefDoctorReport(
        week=input.week,
        assessment=ChiefDoctorAssessment(
            income, expenses, net_income, hospital_expenses, input.funds, runway_weeks, verdict,
        ),
        requests=_sort_by_priority(requests),
        proposals=_sort_proposals(proposals)[:PROPOSAL_CAP],
    )


_REQUEST_KIND_LABELS = {
    "building": "Здание", "staff": "Персонал", "equipment": "Расходники",
    "ward": "Палаты", "budget": "Бюджет",
}
_PROPOSAL_KIND_LABELS = {
    "hire": "Найм", "buy_slot": "Штат", "buy_ward": "Палата",
    "buy_equipment": "Закупка", "upgrade_hospital": "Строительство",
}


def requestKindLabel(kind: ChiefDoctorRequestKind) -> str:  # noqa: N802
    return _REQUEST_KIND_LABELS.get(kind, kind)


def proposalKindLabel(kind: ChiefDoctorProposalKind) -> str:  # noqa: N802
    return _PROPOSAL_KIND_LABELS.get(kind, kind)


def proposalWardName(proposal: ChiefDoctorProposal) -> str | None:  # noqa: N802
    if not proposal.wardId:
        return None
    ward = getWardDefinition(proposal.wardId)
    return ward.name if ward else None


def proposalEquipmentName(proposal: ChiefDoctorProposal) -> str | None:  # noqa: N802
    if not proposal.equipmentId:
        return None
    item = getEquipmentDefinition(proposal.equipmentId)
    return item.name if item else None