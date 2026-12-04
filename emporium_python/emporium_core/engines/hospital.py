"""Hospital engine — port of ``src/hospitalEngine.ts``.

The syndicate's maternity ward: pregnancy, delivery, treatment stays,
observation of risky pregnancies, consumables, wards and upkeep. Pure: the week
tick returns a new roster/dependents/state and never mutates its inputs.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from random import random as _default_random
from typing import Literal

from emporium_core._js import to_base36
from emporium_core.engines.buildings import health_from_exact
from emporium_core.game_types import Character, Dependent, PregnancyState
from emporium_core.names import FIRST_NAMES, LAST_NAMES

RandomFn = Callable[[], float]

GESTATION_DAYS = 140
DAYS_PER_WEEK = 7
CONCEPTION_CHANCE_PER_ACTIVE_WEEK = 0.05
COMPANY_PROPERTY_AGE_DAYS = 16 * 365
TREATMENT_HEALTH_THRESHOLD = 40
CRITICAL_TREATMENT_HEALTH = 15
TREATMENT_TARGET_HEALTH = 85
TREATMENT_MAX_WEEKS = 4
PREGNANCY_RISK_HEALTH = 45
PREGNANCY_RISK_EXHAUSTION = 75
PREGNANCY_RISK_ADMIT = 0.45
PREGNANCY_RISK_AGE = 38
OBSERVATION_MAX_WEEKS = 3

HospitalWardId = str
HospitalEquipmentId = str
EquipmentTiming = str
HospitalAdmission = str
HospitalLedgerTone = str

PURCHASE_INTERCEPTION_CHANCE = 0.08
INTERCEPTION_LOSS_FRACTION = 0.35
INTERCEPTION_REPUTATION_PENALTY = 2

_MAX_SAFE_INTEGER = 2**53 - 1


@dataclass(frozen=True, slots=True)
class HospitalWardDefinition:
    id: HospitalWardId
    name: str
    beds: int
    quality: int
    cost: int
    weeklyUpkeep: int
    requiredHospitalLevel: int
    description: str


@dataclass(frozen=True, slots=True)
class HospitalEquipmentDefinition:
    id: HospitalEquipmentId
    name: str
    cost: int
    missingPenalty: int
    perDelivery: int
    timing: EquipmentTiming
    description: str


HOSPITAL_WARDS: list[HospitalWardDefinition] = [
    HospitalWardDefinition("ward_standard", "Родильная палата", 2, 1, 10000, 500, 1, "Два места, базовый уход. Основа роддома."),
    HospitalWardDefinition("ward_comfort", "Приватная палата", 1, 2, 22000, 1200, 1, "Одно место, отдельная койка, заметно лучше уход."),
    HospitalWardDefinition("ward_surgical", "Операционная палата", 1, 3, 45000, 2400, 2, "Единственное место, где можно принять осложнённые роды."),
    HospitalWardDefinition("ward_icu", "Реанимационная палата", 1, 4, 75000, 4200, 3, "Тяжёлая медицина. Лучший исход при любых родах."),
]

HOSPITAL_EQUIPMENT: list[HospitalEquipmentDefinition] = [
    HospitalEquipmentDefinition("eq_sterile", "Стерильный хирургический набор", 1200, 15, 1, "always", "Расходуется на каждый приём. Без него работают «как получится»."),
    HospitalEquipmentDefinition("eq_analgesia", "Анестезия и обезболивание", 2000, 8, 1, "always", "Обезболивание рожениц, снижает нагрузку на ослабленных."),
    HospitalEquipmentDefinition("eq_infant", "Набор ухода за новорождённым", 1500, 12, 1, "always", "Стерильные пелёнки и уход за младенцем."),
    HospitalEquipmentDefinition("eq_emergency", "Реанимационный набор", 6000, 20, 1, "complication", "Тратится только при осложнениях. Крайне желателен."),
]


@dataclass(slots=True)
class HospitalPatient:
    characterId: str
    characterName: str
    wardId: HospitalWardId
    complicated: bool
    weeksRemaining: int
    delivered: bool
    admittedWeek: int
    admission: HospitalAdmission | None = None
    weeklyGain: int | None = None
    missingItemIds: list[HospitalEquipmentId] | None = None
    survivalChance: int | None = None
    riskScore: float | None = None


def is_treatment_stay(patient: HospitalPatient) -> bool:
    return patient.admission == "treatment"


def is_observation_stay(patient: HospitalPatient) -> bool:
    return patient.admission == "observation"


@dataclass(slots=True)
class HospitalLedgerEntry:
    week: int
    message: str
    tone: HospitalLedgerTone


@dataclass(slots=True)
class HospitalState:
    wardCounts: dict[str, int] = field(default_factory=dict)
    equipment: dict[str, int] = field(default_factory=dict)
    patients: list[HospitalPatient] = field(default_factory=list)
    ledger: list[HospitalLedgerEntry] = field(default_factory=list)


def createLedgerEntry(week: int, message: str, tone: HospitalLedgerTone) -> HospitalLedgerEntry:  # noqa: N802
    return HospitalLedgerEntry(week, message, tone)


@dataclass(slots=True)
class HospitalStaffEffects:
    nurses: int
    midwives: int
    nurseBonus: int
    midwifeBonus: int
    escortNames: list[str] | None = None


@dataclass(slots=True)
class HospitalTickOptions:
    week: int
    staff: HospitalStaffEffects
    hospitalLevel: int
    onNotify: Callable[[str], None] | None = None
    random: RandomFn | None = None
    restingCharacterIds: Iterable[str] | None = None


@dataclass(slots=True)
class HospitalTickResult:
    roster: list[Character]
    dependents: list[Dependent]
    hospital: HospitalState
    upkeep: int
    logs: list[str]


def createHospitalState() -> HospitalState:  # noqa: N802
    return HospitalState(
        wardCounts={"ward_standard": 0, "ward_comfort": 0, "ward_surgical": 0, "ward_icu": 0},
        equipment={"eq_sterile": 0, "eq_analgesia": 0, "eq_infant": 0, "eq_emergency": 0},
        patients=[],
        ledger=[],
    )


def getWardDefinition(id: str) -> HospitalWardDefinition | None:  # noqa: N802
    return next((w for w in HOSPITAL_WARDS if w.id == id), None)


def getEquipmentDefinition(id: str) -> HospitalEquipmentDefinition | None:  # noqa: N802
    return next((e for e in HOSPITAL_EQUIPMENT if e.id == id), None)


def _ward_name(id: str) -> str:
    ward = getWardDefinition(id)
    return ward.name if ward else "палата"


def _equip_name(id: str) -> str:
    item = getEquipmentDefinition(id)
    return item.name if item else id


def wardCount(state: HospitalState, id: HospitalWardId) -> int:  # noqa: N802
    return max(0, math.floor(_num(state.wardCounts.get(id))))


def equipmentStock(stock: dict[str, int], id: HospitalEquipmentId) -> int:  # noqa: N802
    return max(0, math.floor(_num(stock.get(id))))


def totalBeds(state: HospitalState) -> int:  # noqa: N802
    return sum(w.beds * wardCount(state, w.id) for w in HOSPITAL_WARDS)


def bedsInUse(state: HospitalState) -> int:  # noqa: N802
    return len(state.patients)


def bedsInWard(state: HospitalState, id: HospitalWardId) -> int:  # noqa: N802
    return sum(1 for p in state.patients if p.wardId == id)


def weeklyUpkeep(state: HospitalState) -> int:  # noqa: N802
    return sum(w.weeklyUpkeep * wardCount(state, w.id) for w in HOSPITAL_WARDS)


def _num(value: object) -> float:
    try:
        parsed = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0
    return parsed if math.isfinite(parsed) else 0.0


@dataclass(slots=True)
class PurchaseQuote:
    unitCost: int
    total: int
    affordable: bool
    locked: bool
    lockReason: str


def quoteWards(id: HospitalWardId, quantity: int, funds: float, hospitalLevel: int) -> PurchaseQuote:  # noqa: N802
    ward = getWardDefinition(id)
    if ward is None:
        return PurchaseQuote(0, 0, False, True, "Неизвестная палата")
    total = ward.cost * max(1, quantity)
    locked = hospitalLevel < ward.requiredHospitalLevel
    return PurchaseQuote(
        ward.cost, total, funds >= total, locked,
        f"Нужен уровень больницы {ward.requiredHospitalLevel}" if locked else "",
    )


def quoteEquipment(id: HospitalEquipmentId, quantity: int, funds: float) -> PurchaseQuote:  # noqa: N802
    item = getEquipmentDefinition(id)
    if item is None:
        return PurchaseQuote(0, 0, False, False, "")
    total = item.cost * max(1, quantity)
    return PurchaseQuote(item.cost, total, funds >= total, False, "")


@dataclass(slots=True)
class InterceptionResult:
    intercepted: bool
    loss: int


def rollInterception(spend: float, random: RandomFn = _default_random) -> InterceptionResult:  # noqa: N802
    if random() >= PURCHASE_INTERCEPTION_CHANCE:
        return InterceptionResult(False, 0)
    return InterceptionResult(True, round(spend * INTERCEPTION_LOSS_FRACTION))


def _create_newborn(mother: Character, week: int, random: RandomFn) -> Dependent:
    gender: Literal["female", "male"] = "female" if random() < 0.5 else "male"
    first_names = FIRST_NAMES["women"] if gender == "female" else FIRST_NAMES["men"]
    first_name = first_names[math.floor(random() * len(first_names))]
    family_name = (mother.name.strip().split()[-1] if mother.name.strip().split() else "") or LAST_NAMES[math.floor(random() * len(LAST_NAMES))]
    return Dependent(
        id=f"dependent_{to_base36(math.floor(random() * _MAX_SAFE_INTEGER))}",
        name=f"{first_name} {family_name}",
        gender=gender,
        regionId=mother.region,
        ageDays=0,
        guardianName=mother.name,
        guardianCharacterId=mother.id,
    )


def assignFreeWard(state: HospitalState, complicated: bool) -> HospitalWardId | None:  # noqa: N802
    preference = (
        ["ward_icu", "ward_surgical", "ward_comfort", "ward_standard"]
        if complicated
        else ["ward_comfort", "ward_surgical", "ward_icu", "ward_standard"]
    )
    for id_ in preference:
        ward = getWardDefinition(id_)
        capacity = wardCount(state, id_) * (ward.beds if ward else 0)
        used = sum(1 for p in state.patients if p.wardId == id_)
        if capacity > used:
            return id_
    return None


def complicationChance(mother: Character, analgesiaInStock: bool, random: RandomFn = _default_random) -> bool:  # noqa: N802
    health = max(0, min(100, mother.exactHealth if mother.exactHealth is not None else 70))
    frailty = (100 - health) / 100
    pain_relief = 0 if analgesiaInStock else 0.05
    return random() < min(0.6, 0.12 + frailty * 0.25 + pain_relief)


@dataclass(slots=True)
class CareAssessment:
    ward: HospitalWardDefinition | None
    quality: int
    missingItems: list[HospitalEquipmentDefinition]
    equipmentPenalty: int
    complications: bool
    successChance: int


def assessDelivery(stock: dict[str, int], wardId: HospitalWardId, complicated: bool, staff: HospitalStaffEffects) -> CareAssessment:  # noqa: N802
    ward = getWardDefinition(wardId)
    quality = ward.quality if ward else 0
    missing_items = [
        item for item in HOSPITAL_EQUIPMENT
        if (item.timing == "always" or complicated) and equipmentStock(stock, item.id) < item.perDelivery
    ]
    equipment_penalty = min(55, sum(item.missingPenalty for item in missing_items))
    care_score = quality * 8 + staff.nurseBonus + staff.midwifeBonus
    difficulty = 12 + (25 if complicated else 0)
    success_chance = max(5, min(95, round(72 + care_score - difficulty - equipment_penalty)))
    return CareAssessment(ward, quality, missing_items, equipment_penalty, complicated, success_chance)


def consumeEquipment(stock: dict[str, int], assessment: CareAssessment) -> dict[str, int]:  # noqa: N802
    return consumeCareEquipment(stock, assessment.complications)


def consumeCareEquipment(stock: dict[str, int], complications: bool) -> dict[str, int]:  # noqa: N802
    next_stock = dict(stock)
    for item in HOSPITAL_EQUIPMENT:
        required = item.timing == "always" or complications
        if not required:
            continue
        next_stock[item.id] = max(0, equipmentStock(stock, item.id) - item.perDelivery)
    return next_stock


def needsHospitalTreatment(character: Character) -> bool:  # noqa: N802
    health = max(0, min(100, character.exactHealth if character.exactHealth is not None else 100))
    return health <= TREATMENT_HEALTH_THRESHOLD


def weeklyTreatmentGain(ward: HospitalWardDefinition | None, staff: HospitalStaffEffects) -> int:  # noqa: N802
    return max(4, 8 + (ward.quality if ward else 0) * 4 + staff.nurseBonus // 2)


def treatmentWeeks(health: float, weeklyGain: int) -> int:  # noqa: N802
    deficiency = TREATMENT_TARGET_HEALTH - max(0, min(100, health))
    weeks = math.ceil(deficiency / max(1, weeklyGain))
    return max(1, min(TREATMENT_MAX_WEEKS, weeks))


@dataclass(slots=True)
class TreatmentAssessment:
    ward: HospitalWardDefinition | None
    missingItems: list[HospitalEquipmentDefinition]
    weeklyGain: int
    weeks: int


def assessTreatment(stock: dict[str, int], wardId: HospitalWardId, staff: HospitalStaffEffects, health: float, critical: bool) -> TreatmentAssessment:  # noqa: N802
    ward = getWardDefinition(wardId)
    missing_items = [
        item for item in HOSPITAL_EQUIPMENT
        if (item.timing == "always" or critical) and equipmentStock(stock, item.id) < item.perDelivery
    ]
    shortage = sum(item.missingPenalty for item in missing_items)
    weekly_gain = max(2, weeklyTreatmentGain(ward, staff) - shortage)
    return TreatmentAssessment(ward, missing_items, weekly_gain, treatmentWeeks(health, weekly_gain))


@dataclass(slots=True)
class PregnancyRisk:
    score: float
    reasons: list[str]


def assessPregnancyRisk(mother: Character, stock: dict[str, int]) -> PregnancyRisk:  # noqa: N802
    health = max(0, min(100, mother.exactHealth if mother.exactHealth is not None else 70))
    exhaustion = max(0, min(100, mother.exactExhaustion if mother.exactExhaustion is not None else 40))
    days_pregnant = max(0, min(GESTATION_DAYS, mother.pregnancy.daysPregnant if mother.pregnancy else 0))
    reasons: list[str] = []
    score = (days_pregnant / GESTATION_DAYS) * 0.35
    if health <= PREGNANCY_RISK_HEALTH:
        score += ((PREGNANCY_RISK_HEALTH - health) / PREGNANCY_RISK_HEALTH) * 0.45
        reasons.append(f"здоровье {health} из 100")
    if exhaustion >= PREGNANCY_RISK_EXHAUSTION:
        score += ((exhaustion - PREGNANCY_RISK_EXHAUSTION) / (100 - PREGNANCY_RISK_EXHAUSTION)) * 0.3
        reasons.append(f"усталость {exhaustion} из 100")
    if (mother.age or 0) >= PREGNANCY_RISK_AGE:
        score += 0.15
        reasons.append(f"возраст {mother.age}")
    if equipmentStock(stock, "eq_analgesia") <= 0:
        score += 0.12
        reasons.append("нет обезболивания на складе")
    if equipmentStock(stock, "eq_infant") <= 0:
        score += 0.1
        reasons.append("нет набора ухода за новорождённым")
    return PregnancyRisk(max(0, min(1, score)), reasons)


def needsPregnancyObservation(mother: Character, stock: dict[str, int]) -> bool:  # noqa: N802
    if not mother.pregnancy or mother.pregnancy.status != "pregnant":
        return False
    if mother.pregnancy.daysPregnant >= GESTATION_DAYS:
        return False
    return assessPregnancyRisk(mother, stock).score >= PREGNANCY_RISK_ADMIT


@dataclass(slots=True)
class ObservationAssessment:
    ward: HospitalWardDefinition | None
    missingItems: list[HospitalEquipmentDefinition]
    weeklyGain: int
    weeks: int
    survivalChance: int


def assessObservation(stock: dict[str, int], wardId: HospitalWardId, staff: HospitalStaffEffects, risk: PregnancyRisk) -> ObservationAssessment:  # noqa: N802
    ward = getWardDefinition(wardId)
    missing_items = [
        item for item in HOSPITAL_EQUIPMENT
        if (item.timing == "always" or item.id == "eq_infant") and equipmentStock(stock, item.id) < item.perDelivery
    ]
    shortage = min(40, sum(item.missingPenalty for item in missing_items))
    quality = ward.quality if ward else 0
    care_score = quality * 8 + staff.nurseBonus + staff.midwifeBonus
    survival = max(15, min(95, round(94 - risk.score * 55 + care_score - shortage)))
    weekly_gain = max(3, 6 + quality * 3 + staff.nurseBonus // 2)
    weeks = max(1, min(OBSERVATION_MAX_WEEKS, 1 + math.ceil(risk.score * 2)))
    return ObservationAssessment(ward, missing_items, weekly_gain, weeks, survival)


def pickEscort(staff: HospitalStaffEffects, random: RandomFn = _default_random) -> str | None:  # noqa: N802
    pool = [name for name in (staff.escortNames or []) if name and name.strip()]
    if not pool:
        return None
    index = math.floor(random() * len(pool))
    return pool[index] if index < len(pool) else pool[0]


def _escort_clause(staff: HospitalStaffEffects, random: RandomFn) -> str:
    name = pickEscort(staff, random)
    return f"сопровождает сотрудник {name}" if name else "сопровождает дежурный сотрудник"


def recoveryWeeks(staff: HospitalStaffEffects, ward: HospitalWardDefinition | None) -> int:  # noqa: N802
    quality = ward.quality if ward else 0
    return max(1, min(4, 1 + staff.midwifeBonus // 10 + max(0, quality - 2)))


@dataclass(slots=True)
class TreatmentBooking:
    patient: HospitalPatient
    wardName: str


def bookTreatmentStay(state: HospitalState, character: Character, staff: HospitalStaffEffects, week: int) -> TreatmentBooking | None:  # noqa: N802
    health = max(0, min(100, character.exactHealth if character.exactHealth is not None else 100))
    critical = health <= CRITICAL_TREATMENT_HEALTH
    ward_id = assignFreeWard(state, critical)
    if ward_id is None:
        return None
    assessment = assessTreatment(state.equipment, ward_id, staff, health, critical)
    patient = HospitalPatient(
        characterId=character.id,
        characterName=character.name,
        wardId=ward_id,
        complicated=critical,
        weeksRemaining=assessment.weeks,
        delivered=False,
        admittedWeek=week,
        admission="treatment",
        weeklyGain=assessment.weeklyGain,
        missingItemIds=[item.id for item in assessment.missingItems],
    )
    return TreatmentBooking(patient, assessment.ward.name if assessment.ward else "палата")


def advanceHospitalWeek(  # noqa: N802
    roster: list[Character],
    dependents: list[Dependent],
    state: HospitalState,
    options: HospitalTickOptions,
) -> HospitalTickResult:
    random = options.random or _default_random
    resting_ids = set(options.restingCharacterIds or [])
    logs: list[str] = []
    ledger: list[HospitalLedgerEntry] = []
    still_admitted: list[HospitalPatient] = []
    newborns: list[Dependent] = []
    by_id = {c.id: c for c in roster}
    stock = dict(state.equipment)
    rewritten: dict[str, Character] = {}
    has_medical_staff = (options.staff.nurses or 0) > 0 or (options.staff.midwives or 0) > 0

    for patient in state.patients:
        occupant = by_id.get(patient.characterId)
        if occupant is None:
            continue

        if is_treatment_stay(patient):
            base = rewritten.get(occupant.id) or occupant
            gain = max(2, math.floor(patient.weeklyGain or 6))
            healed = replace(base, exactHealth=min(100, base.exactHealth + gain))
            healed.healthLevel = health_from_exact(healed.exactHealth)
            rewritten[occupant.id] = healed
            if patient.weeksRemaining > 1:
                still_admitted.append(replace(patient, weeksRemaining=patient.weeksRemaining - 1))
                continue
            ward_name = _ward_name(patient.wardId)
            shortfall = _shortfall(patient.missingItemIds)
            outcome = "выздоровела" if healed.exactHealth >= 60 and occupant.gender == "women" else ("выздоровел" if healed.exactHealth >= 60 else "выписан(а) в тяжёлом состоянии")
            message = f"{patient.characterName} {outcome} после лечения в палате «{ward_name}» (здоровье {healed.exactHealth} из 100).{shortfall}"
            logs.append(message)
            ledger.append(HospitalLedgerEntry(options.week, message, "discharge"))
            continue

        if is_observation_stay(patient):
            base = rewritten.get(occupant.id) or occupant
            gain = max(3, math.floor(patient.weeklyGain or 6))
            watched = replace(base, exactHealth=min(100, base.exactHealth + gain), exactExhaustion=max(0, base.exactExhaustion - 20))
            watched.healthLevel = health_from_exact(watched.exactHealth)
            rewritten[occupant.id] = watched
            if patient.weeksRemaining > 1:
                still_admitted.append(replace(patient, weeksRemaining=patient.weeksRemaining - 1))
                continue
            ward_name = _ward_name(patient.wardId)
            shortfall = _shortfall(patient.missingItemIds)
            clean = replace(watched, pregnancy=None)
            survival = max(0, min(100, patient.survivalChance or 60))
            if random() * 100 < survival:
                preg = watched.pregnancy if watched.pregnancy is not None else PregnancyState("pregnant", GESTATION_DAYS, 0)
                new_preg = PregnancyState("pregnant", max(0, min(GESTATION_DAYS, preg.daysPregnant)), 0)
                rewritten[occupant.id] = replace(clean, loyalty=min(100, clean.loyalty + 3), pregnancy=new_preg)
                message = f"Наблюдение в палате «{ward_name}»: {patient.characterName} выписана беременной, срок {round((watched.pregnancy.daysPregnant if watched.pregnancy else 0) / DAYS_PER_WEEK)} нед., угроза прошла (шанс {patient.survivalChance}%).{shortfall}"
                logs.append(message)
                ledger.append(HospitalLedgerEntry(options.week, message, "discharge"))
                continue
            new_health = max(10, clean.exactHealth - 20)
            rewritten[occupant.id] = replace(
                clean,
                exactHealth=new_health,
                healthLevel=health_from_exact(new_health),
                loyalty=max(10, clean.loyalty - 12),
                exactExhaustion=min(100, clean.exactExhaustion + 20),
            )
            loss = f"Наблюдение в палате «{ward_name}» пошло не так (шанс {patient.survivalChance}%): {patient.characterName} потеряла беременность на {round((watched.pregnancy.daysPregnant if watched.pregnancy else 0) / DAYS_PER_WEEK)} неделе.{shortfall}"
            logs.append(loss)
            ledger.append(HospitalLedgerEntry(options.week, loss, "loss"))
            continue

        mother = occupant
        if patient.delivered:
            if patient.weeksRemaining > 1:
                still_admitted.append(replace(patient, weeksRemaining=patient.weeksRemaining - 1))
            else:
                base = rewritten.get(mother.id) or mother
                discharged = replace(base, exactHealth=min(100, base.exactHealth + 8), healthLevel="Good", assignedTask=None)
                rewritten[mother.id] = discharged
                message = f"{patient.characterName} выписана из палаты «{_ward_name(patient.wardId)}»."
                logs.append(message)
                ledger.append(HospitalLedgerEntry(options.week, message, "discharge"))
            continue

        if patient.weeksRemaining > 1:
            still_admitted.append(replace(patient, weeksRemaining=patient.weeksRemaining - 1))
            continue

        assessment = assessDelivery(stock, patient.wardId, patient.complicated, options.staff)
        success = random() * 100 < assessment.successChance
        stock = consumeEquipment(stock, assessment)
        ward_name = assessment.ward.name if assessment.ward else "палата"
        if success:
            newborn = _create_newborn(mother, options.week, random)
            newborns.append(newborn)
            clean = replace(mother, pregnancy=None)
            rewritten[mother.id] = replace(
                clean,
                exactHealth=min(100, max(40, mother.exactHealth + 20 + options.staff.nurseBonus * 2)),
                healthLevel="Good",
                loyalty=min(100, mother.loyalty + 5),
                exactExhaustion=max(0, mother.exactExhaustion - 20),
            )
            message = f"Роды в палате «{ward_name}»: {mother.name} родила {'девочку' if newborn.gender == 'female' else 'мальчика'} {newborn.name}. Исход был {assessment.successChance}% ({'осложнённые роды' if patient.complicated else 'нормальные роды'})."
            logs.append(message)
            ledger.append(HospitalLedgerEntry(options.week, message, "birth"))
            still_admitted.append(replace(patient, delivered=True, weeksRemaining=recoveryWeeks(options.staff, assessment.ward)))
            continue
        child_lost = random() < 0.6
        clean = replace(mother, pregnancy=None)
        rewritten[mother.id] = replace(
            clean,
            exactHealth=max(15, mother.exactHealth - 25) if child_lost else 30,
            healthLevel="Fair" if child_lost else "Critical",
            loyalty=max(10, mother.loyalty - 10),
            exactExhaustion=min(100, mother.exactExhaustion + 25),
        )
        shortfall = f" Не хватило оснащения: {', '.join(item.name for item in assessment.missingItems)}." if assessment.missingItems else ""
        message = f"Роды в палате «{ward_name}» пошли не так (шанс исхода {assessment.successChance}%): " + (f"{mother.name} потеряла ребёнка." if child_lost else f"{mother.name} выжила, но её состояние критическое.") + shortfall
        logs.append(message)
        ledger.append(HospitalLedgerEntry(options.week, message, "loss"))

    bed_state = replace(state, patients=still_admitted)
    admitted: set[str] = {p.characterId for p in still_admitted}

    next_roster: list[Character] = []
    for character in roster:
        updated = rewritten.get(character.id)
        if updated is not None:
            next_roster.append(updated)
            continue
        pregnancy = character.pregnancy
        if pregnancy is not None and pregnancy.status == "hospitalized":
            if character.id in admitted:
                next_roster.append(character)
            else:
                next_roster.append(replace(character, pregnancy=PregnancyState("pregnant", GESTATION_DAYS, 0)))
            continue
        if pregnancy is None or pregnancy.status != "pregnant" or pregnancy.daysPregnant < GESTATION_DAYS:
            next_roster.append(character)
            continue
        if character.id in admitted:
            next_roster.append(character)
            continue
        complicated = complicationChance(character, equipmentStock(stock, "eq_analgesia") > 0, random)
        ward_id = assignFreeWard(bed_state, complicated)
        if ward_id is None:
            message = f"{character.name} доносила до {GESTATION_DAYS} дней, но свободных палат нет — роженица ждёт места."
            logs.append(message)
            ledger.append(HospitalLedgerEntry(options.week, message, "shortage"))
            next_roster.append(replace(character, pregnancy=replace(pregnancy, daysPregnant=GESTATION_DAYS)))
            continue
        still_admitted.append(HospitalPatient(
            characterId=character.id, characterName=character.name, wardId=ward_id,
            complicated=complicated, weeksRemaining=1, delivered=False,
            admittedWeek=options.week, admission="birth",
        ))
        admitted.add(character.id)
        bed_state = replace(state, patients=still_admitted)
        ward_name = _ward_name(ward_id)
        escort = f"В палату «{ward_name}» больницы на роды забирают {character.name} — {_escort_clause(options.staff, random)}."
        logs.append(escort)
        ledger.append(HospitalLedgerEntry(options.week, escort, "admission"))
        notice = f"В палату «{ward_name}» больницы на роды забирают {character.name}{', осложнённые роды, нужна операционная' if complicated else ''}. {_escort_clause(options.staff, random)}."
        if options.onNotify:
            options.onNotify(notice)
        next_roster.append(replace(character, pregnancy=PregnancyState("hospitalized", GESTATION_DAYS, 1, wardId=ward_id)))

    risky_queue = [c for c in next_roster if c.id not in admitted and not c.assignedTask and c.id not in resting_ids and needsPregnancyObservation(c, stock)]
    if not has_medical_staff and risky_queue:
        logs.append(f"БОЛЬНИЦА: Нет дежурных медсестер или акушерок — наблюдение за беременными приостановлено. В очереди: {', '.join(c.name for c in risky_queue)}.")

    watched_roster: list[Character] = []
    for character in next_roster:
        if character.id in admitted or not needsPregnancyObservation(character, stock):
            watched_roster.append(character)
            continue
        if not has_medical_staff or character.assignedTask or character.id in resting_ids:
            watched_roster.append(character)
            continue
        risk = assessPregnancyRisk(character, stock)
        ward_id = assignFreeWard(bed_state, risk.score >= 0.6)
        if ward_id is None:
            message = f"{character.name} под наблюдением (риск {round(risk.score * 100)}%: {', '.join(risk.reasons) or 'поздний срок'}), но свободных палат нет — ждёт места."
            logs.append(message)
            ledger.append(HospitalLedgerEntry(options.week, message, "shortage"))
            watched_roster.append(character)
            continue
        obs = assessObservation(stock, ward_id, options.staff, risk)
        stock = consumeCareEquipment(stock, risk.score >= 0.6)
        still_admitted.append(HospitalPatient(
            characterId=character.id, characterName=character.name, wardId=ward_id,
            complicated=risk.score >= 0.6, weeksRemaining=obs.weeks, delivered=False,
            admittedWeek=options.week, admission="observation", weeklyGain=obs.weeklyGain,
            missingItemIds=[item.id for item in obs.missingItems],
            survivalChance=obs.survivalChance, riskScore=risk.score,
        ))
        admitted.add(character.id)
        bed_state = replace(state, patients=still_admitted)
        ward_name = obs.ward.name if obs.ward else "палата"
        detail = f" ({', '.join(risk.reasons)})" if risk.reasons else ""
        days = character.pregnancy.daysPregnant if character.pregnancy else 0
        escort = f"В палату «{ward_name}» на наблюдение забирают {character.name}, срок {round(days / DAYS_PER_WEEK)} нед., риск {round(risk.score * 100)}%{detail}, сохранение беременности {obs.survivalChance}% — {_escort_clause(options.staff, random)}."
        logs.append(escort)
        ledger.append(HospitalLedgerEntry(options.week, escort, "admission"))
        if options.onNotify:
            options.onNotify(escort)
        base_preg = character.pregnancy if character.pregnancy is not None else PregnancyState("pregnant", 0, 0)
        watched_roster.append(replace(character, pregnancy=replace(base_preg, hospitalWeeksRemaining=obs.weeks, wardId=ward_id, hospitalAdmission="observation")))

    candidates = [c for c in next_roster if c.id not in admitted and needsHospitalTreatment(c) and not c.assignedTask and c.id not in resting_ids]
    if not has_medical_staff and candidates:
        logs.append(f"БОЛЬНИЦА: Нет дежурных медсестер или акушерок — лечение персонала приостановлено. В очереди: {', '.join(c.name for c in candidates)}.")

    final_roster: list[Character] = []
    for character in watched_roster:
        if character.id in admitted or not needsHospitalTreatment(character):
            final_roster.append(character)
            continue
        if not has_medical_staff or character.assignedTask or character.id in resting_ids:
            final_roster.append(character)
            continue
        booking_state = replace(state, patients=still_admitted, equipment=stock)
        booking = bookTreatmentStay(booking_state, character, options.staff, options.week)
        if booking is None:
            message = f"{character.name} плохое здоровье ({character.exactHealth}), но свободных палат нет — ждёт места."
            logs.append(message)
            ledger.append(HospitalLedgerEntry(options.week, message, "shortage"))
            final_roster.append(character)
            continue
        stock = consumeCareEquipment(stock, booking.patient.complicated)
        still_admitted.append(booking.patient)
        admitted.add(character.id)
        message = f"В палату «{booking.wardName}» на лечение забирают {character.name} (здоровье {character.exactHealth}, {booking.patient.weeksRemaining} нед.) — {_escort_clause(options.staff, random)}."
        logs.append(message)
        ledger.append(HospitalLedgerEntry(options.week, message, "admission"))
        if options.onNotify:
            options.onNotify(message)
        final_roster.append(character)

    upkeep = weeklyUpkeep(state)
    return HospitalTickResult(
        roster=final_roster,
        dependents=[*dependents, *newborns],
        hospital=HospitalState(
            wardCounts=state.wardCounts,
            equipment=stock,
            patients=still_admitted,
            ledger=(ledger + state.ledger)[:12],
        ),
        upkeep=upkeep,
        logs=logs,
    )


def _shortfall(missing_item_ids: list[str] | None) -> str:
    if not missing_item_ids:
        return ""
    names = ", ".join(_equip_name(i) for i in missing_item_ids)
    return f" Не хватило оснащения: {names}."


def reconcilePatients(state: HospitalState, roster: list[Character]) -> HospitalState:  # noqa: N802
    known = {p.characterId for p in state.patients}
    orphans = [c for c in roster if c.pregnancy is not None and c.pregnancy.status == "hospitalized" and c.id not in known]
    if not orphans:
        return state
    patients = list(state.patients)
    for mother in orphans:
        bed_state = replace(state, patients=patients)
        ward_id = (mother.pregnancy.wardId if mother.pregnancy else None) or assignFreeWard(bed_state, False)
        if ward_id is None:
            continue
        patients.append(HospitalPatient(
            characterId=mother.id,
            characterName=mother.name,
            wardId=ward_id,
            complicated=False,
            weeksRemaining=(mother.pregnancy.hospitalWeeksRemaining if mother.pregnancy and mother.pregnancy.hospitalWeeksRemaining else 1),
            delivered=False,
            admittedWeek=0,
            admission="birth",
        ))
    return replace(state, patients=patients)