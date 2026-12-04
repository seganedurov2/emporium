"""Hospital psychologist — port of ``src/psychologistEngine.ts``.

Each posted psychologist reviews the worst cases on the floor and routes each one:
fire (spent for good), ward (book a hospital bed) or rest (zone programme). Pure
over the roster/hospital/rest-zone state, with an optional notify callback.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace

from emporium_core.engines.hospital import (
    HospitalStaffEffects,
    HospitalState,
    bookTreatmentStay,
    createLedgerEntry,
)
from emporium_core.engines.rest_zone import (
    RestZoneState,
    admit_to_rest,
    free_rest_slots,
)
from emporium_core.expansion_types import Employee
from emporium_core.game_types import Character

PSYCHOLOGIST_CASES_PER_WEEK = 1
PSYCHOLOGIST_FIRE_LOYALTY = 20
PSYCHOLOGIST_FIRE_HEALTH = 15
PSYCHOLOGIST_FIRE_EXHAUSTION = 10
PSYCHOLOGIST_WARD_HEALTH = 55
PSYCHOLOGIST_REST_EXHAUSTION = 60
PSYCHOLOGIST_SKILL_STEP = 25

PsychologistRoute = str
NotifyFn = Callable[[str], None]


@dataclass(frozen=True, slots=True)
class Psychologist:
    name: str
    skill: int
    morale: int


def hospitalPsychologists(employees: list[Employee]) -> list[Psychologist]:  # noqa: N802
    return [
        Psychologist(e.name, e.skill, e.morale)
        for e in employees
        if e.status == "active" and e.specialty == "psychologist" and e.assignedBuildingId == "hospital"
    ]


def weeklyCaseCapacity(psychologists: list[Psychologist]) -> int:  # noqa: N802
    return len(psychologists) * PSYCHOLOGIST_CASES_PER_WEEK


@dataclass(frozen=True, slots=True)
class PsychologistThresholds:
    fireLoyalty: int  # noqa: N815
    fireHealth: int  # noqa: N815
    fireExhaustion: int  # noqa: N815
    wardHealth: int  # noqa: N815
    restExhaustion: int  # noqa: N815


def psychologistThresholds(skill: float) -> PsychologistThresholds:  # noqa: N802
    steps = math.floor(max(0, min(100, skill)) / PSYCHOLOGIST_SKILL_STEP)
    return PsychologistThresholds(
        fireLoyalty=max(5, PSYCHOLOGIST_FIRE_LOYALTY - steps * 2),
        fireHealth=min(25, PSYCHOLOGIST_FIRE_HEALTH + steps * 2),
        fireExhaustion=max(2, PSYCHOLOGIST_FIRE_EXHAUSTION + steps * 3),
        wardHealth=min(90, PSYCHOLOGIST_WARD_HEALTH + steps * 5),
        restExhaustion=max(35, PSYCHOLOGIST_REST_EXHAUSTION - steps * 5),
    )


@dataclass(slots=True)
class PsychologistVerdict:
    characterId: str  # noqa: N815
    characterName: str  # noqa: N815
    route: PsychologistRoute
    reasons: list[str]


def _clamp(value: float) -> float:
    return max(0, min(100, value))


def _num(value: float | None, default: float) -> float:
    return default if value is None else value


def caseSeverity(character: Character, thresholds: PsychologistThresholds) -> float:  # noqa: N802
    health = _clamp(_num(character.exactHealth, 100))
    exhaustion = _clamp(_num(character.exactExhaustion, 0))
    loyalty = _clamp(_num(character.loyalty, 100))
    ruined = health <= thresholds.fireHealth or exhaustion >= 100 - thresholds.fireExhaustion
    misery = max(100 - health, exhaustion)
    return (400 if ruined else 0) + max(0, thresholds.fireLoyalty - loyalty) * 2 + misery


def assessPsychologistCase(  # noqa: N802
    character: Character, thresholds: PsychologistThresholds,
) -> PsychologistVerdict | None:
    health = _clamp(_num(character.exactHealth, 100))
    exhaustion = _clamp(_num(character.exactExhaustion, 0))
    loyalty = _clamp(_num(character.loyalty, 100))
    reasons: list[str] = []

    ruined = health <= thresholds.fireHealth or exhaustion >= 100 - thresholds.fireExhaustion
    if loyalty <= thresholds.fireLoyalty and ruined:
        reasons.append(f"лояльность {loyalty} из 100")
        reasons.append(f"здоровье {health} из 100" if health <= thresholds.fireHealth else f"выгорание {exhaustion} из 100")
        return PsychologistVerdict(character.id, character.name, "fire", reasons)

    if health <= thresholds.wardHealth:
        reasons.append(f"здоровье {health} из 100")
        return PsychologistVerdict(character.id, character.name, "ward", reasons)

    if exhaustion >= thresholds.restExhaustion:
        reasons.append(f"усталость {exhaustion} из 100")
        return PsychologistVerdict(character.id, character.name, "rest", reasons)

    return None


@dataclass(slots=True)
class PsychologistWeekOptions:
    week: int
    roster: list[Character]
    hospital: HospitalState
    restZone: RestZoneState  # noqa: N815
    psychologists: list[Psychologist]
    staff: HospitalStaffEffects
    busyCharacterIds: Iterable[str] | None = None  # noqa: N815
    onNotify: NotifyFn | None = None  # noqa: N815


@dataclass(slots=True)
class PsychologistWeekResult:
    roster: list[Character]
    hospital: HospitalState
    restZone: RestZoneState  # noqa: N815
    logs: list[str] = field(default_factory=list)
    fired: list[str] = field(default_factory=list)


def advancePsychologistWeek(options: PsychologistWeekOptions) -> PsychologistWeekResult:  # noqa: N802
    logs: list[str] = []
    fired: list[str] = []
    if not options.psychologists:
        return PsychologistWeekResult(options.roster, options.hospital, options.restZone, logs, fired)

    busy = set(options.busyCharacterIds or [])
    resting = {p.characterId for p in options.restZone.placements}
    in_ward = {p.characterId for p in options.hospital.patients}

    on_duty = sorted(options.psychologists, key=lambda p: -p.skill)
    capacity = weeklyCaseCapacity(on_duty)
    thresholds = psychologistThresholds(on_duty[0].skill) if on_duty else psychologistThresholds(0)
    order = sorted(
        (
            c for c in options.roster
            if c.id not in busy
            and c.id not in resting
            and c.id not in in_ward
            and not (c.pregnancy is not None and c.pregnancy.status == "hospitalized")
            and c.role != "Chief Executive Officer"
            and not c.assignedTask
        ),
        key=lambda c: caseSeverity(c, thresholds),
        reverse=True,
    )

    hospital = options.hospital
    rest_zone = options.restZone
    ledger = options.hospital.ledger
    case_index = 0
    drop: set[str] = set()

    for character in order:
        if case_index >= capacity:
            break
        psychologist = on_duty[min(case_index, len(on_duty) - 1)]
        verdict = assessPsychologistCase(character, psychologistThresholds(psychologist.skill))
        if verdict is None:
            continue
        detail = ", ".join(verdict.reasons)

        if verdict.route == "fire":
            message = f"ПСИХОЛОГ: {psychologist.name} снимает {character.name} с работы ({detail}) — на него больше не рассчитывают."
            drop.add(character.id)
            fired.append(character.name)
            case_index += 1
            logs.append(message)
            ledger = [createLedgerEntry(options.week, message, "staffing"), *ledger][:12]
            if options.onNotify:
                options.onNotify(message)
            continue

        if verdict.route == "ward":
            booking = bookTreatmentStay(hospital, character, options.staff, options.week)
            if booking is None:
                continue
            hospital = replace(hospital, patients=[*hospital.patients, booking.patient])
            message = f"ПСИХОЛОГ: {psychologist.name} отправляет {character.name} в палату «{booking.wardName}» ({detail}), лечение {booking.patient.weeksRemaining} нед."
            case_index += 1
            logs.append(message)
            ledger = [createLedgerEntry(options.week, message, "admission"), *ledger][:12]
            if options.onNotify:
                options.onNotify(message)
            continue

        if free_rest_slots(rest_zone) <= 0:
            continue
        placement = admit_to_rest(character, options.week)
        case_index += 1
        rest_zone = replace(rest_zone, placements=[*rest_zone.placements, placement])
        message = f"ПСИХОЛОГ: {psychologist.name} отправляет {character.name} в зону отдыха ({detail})."
        logs.append(message)
        if options.onNotify:
            options.onNotify(message)

    roster = [c for c in options.roster if c.id not in drop]
    return PsychologistWeekResult(roster, replace(hospital, ledger=ledger), rest_zone, logs, fired)