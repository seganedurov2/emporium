"""Rest zone — port of ``src/restZoneEngine.ts``."""

from __future__ import annotations

import math
import random as _random
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Literal

from emporium_core._js import js_round, to_base36
from emporium_core.engines.buildings import exhaustion_from_exact, health_from_exact
from emporium_core.game_types import Character

RandomFn = Callable[[], float]

CareSeverity = Literal["critical", "attention", "stable"]
CareNeedKind = Literal["medical", "rest", "skin", "grooming"]
CareRoute = Literal["rest_zone", "salon", "none"]

SKIN_STEPS: list[str] = ["Flawless", "Clear", "Dry", "Blemished", "Irritated"]


@dataclass(frozen=True, slots=True)
class CareNeed:
    kind: CareNeedKind
    label: str


@dataclass(frozen=True, slots=True)
class CareAssessment:
    severity: CareSeverity
    status: str
    needs: list[CareNeed]
    recommended_route: CareRoute


def improve_skin_condition(skin: str) -> str:
    try:
        index = SKIN_STEPS.index(skin)
    except ValueError:
        return skin
    return SKIN_STEPS[index - 1] if index > 0 else skin


def assess_care_needs(character: Character) -> CareAssessment:
    needs: list[CareNeed] = []
    critical = character.healthLevel == "Critical"

    if critical or character.healthLevel == "Poor":
        needs.append(CareNeed("medical", "Медицинская помощь"))
    elif character.healthLevel == "Fair":
        needs.append(CareNeed("medical", "Плановый осмотр"))

    if character.exhaustionLevel in ("Burned Out", "Exhausted"):
        needs.append(CareNeed("rest", "Отдых и восстановление"))
    elif character.exhaustionLevel == "Tired":
        needs.append(CareNeed("rest", "Желателен отдых"))

    if character.skinCondition in ("Irritated", "Blemished"):
        needs.append(CareNeed("skin", "Уход за кожей"))
    elif character.skinCondition == "Dry":
        needs.append(CareNeed("skin", "Увлажнение кожи"))

    needs_body = any(n.kind in ("medical", "rest") for n in needs)
    needs_skin = any(n.kind == "skin" for n in needs)

    return CareAssessment(
        severity="critical" if critical else "attention" if needs else "stable",
        status="Требуется срочная помощь" if critical else "Нужен уход" if needs else "Состояние стабильное",
        needs=needs,
        recommended_route="rest_zone" if needs_body else "salon" if needs_skin else "none",
    )


def recommended_salon_treatment_id(assessment: CareAssessment) -> str | None:
    if any(n.kind == "skin" for n in assessment.needs):
        return "t_skin_condition"
    if not assessment.needs:
        return None
    return "t_hairstyle"


@dataclass(frozen=True, slots=True)
class RestProgram:
    name: str
    description: str
    weeks: int
    weekly_cost: float
    exhaustion_recovery: float
    health_recovery: float
    loyalty_recovery: float
    submission_recovery: float
    skin_recovery: bool


REST_PROGRAM = RestProgram(
    name="Полная реабилитация",
    description="Курс под наблюдением врачей: снимает усталость, восстанавливает здоровье и кожу.",
    weeks=4,
    weekly_cost=1800,
    exhaustion_recovery=22,
    health_recovery=9,
    loyalty_recovery=2,
    submission_recovery=1,
    skin_recovery=True,
)


@dataclass(frozen=True, slots=True)
class RestZoneMilestone:
    name: str
    seats: int
    description: str


REST_ZONE_TIERS: list[RestZoneMilestone] = [
    RestZoneMilestone("Тихая комната", 3, "Три места в подвале за складом. Бесплатно, но тесно."),
    RestZoneMilestone("Гостевой блок", 5, "Пять мест с отдельными комнатами и нормальным уходом."),
    RestZoneMilestone("Санаторий", 8, "Восемь мест, врач на смене и полный пансион."),
    RestZoneMilestone("Курортный комплекс", 12, "Двенадцать мест: вся команда синдиката может уйти на отдых сразу."),
]

REST_ZONE_BASE_SEATS = 3
REST_SEAT_BASE_COST = 3000
REST_SEAT_COST_GROWTH = 0.08
REST_SEAT_UPKEEP = 150
SEATS_PER_ATTENDANT = 4
REST_ATTENDANT_SUBMISSION = 1

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


@dataclass(slots=True)
class RestAttendant:
    id: str
    name: str
    skill: float


@dataclass(slots=True)
class RestPlacement:
    id: str
    characterId: str
    characterName: str
    programName: str
    weeksTotal: int
    weeksRemaining: int
    returnVenue: str
    admittedWeek: int


@dataclass(slots=True)
class RestZoneState:
    seats: int = REST_ZONE_BASE_SEATS
    attendantIds: list[str] = field(default_factory=list)
    placements: list[RestPlacement] = field(default_factory=list)
    totalWeeksHosted: int = 0
    totalSpent: float = 0


@dataclass(slots=True)
class RestWeekResult:
    state: RestZoneState
    roster: list[Character]
    logs: list[str]
    discharged: list[str]


@dataclass(frozen=True, slots=True)
class RestEligibility:
    eligible: bool
    reason: str


@dataclass(slots=True)
class RestZoneAvailability:
    hospitalPatientIds: list[str] = field(default_factory=list)
    busyCharacterIds: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class RestZoneSeatQuote:
    cost: int
    affordable: bool
    seats_after: int


def create_rest_zone_state() -> RestZoneState:
    return RestZoneState()


def _roman_numeral(step: int) -> str:
    return ROMAN[step - 1] if 1 <= step <= len(ROMAN) else f"+{step}"


def rest_zone_name(seats: int) -> str:
    reached = REST_ZONE_TIERS[0]
    for tier in REST_ZONE_TIERS:
        if seats >= tier.seats:
            reached = tier
    if seats <= reached.seats:
        return reached.name
    return f"{reached.name} {_roman_numeral(seats - reached.seats)}"


def rest_zone_capacity(state: RestZoneState) -> int:
    return state.seats


def next_rest_seat_cost(state: RestZoneState) -> int:
    extra_seats = max(0, state.seats - REST_ZONE_BASE_SEATS)
    return js_round(REST_SEAT_BASE_COST * math.pow(1 + REST_SEAT_COST_GROWTH, extra_seats))


def rest_zone_weekly_upkeep(state: RestZoneState) -> int:
    return state.seats * REST_SEAT_UPKEEP


def quote_rest_seat(state: RestZoneState, funds: float) -> RestZoneSeatQuote:
    cost = next_rest_seat_cost(state)
    return RestZoneSeatQuote(cost=cost, affordable=funds >= cost, seats_after=state.seats + 1)


def recommended_attendant_count(seats: int) -> int:
    return max(1, math.ceil(seats / SEATS_PER_ATTENDANT))


def active_attendants(state: RestZoneState, employees: list[RestAttendant]) -> list[RestAttendant]:
    return [e for e in employees if e.id in state.attendantIds]


def is_attendant(state: RestZoneState, employee_id: str) -> bool:
    return employee_id in state.attendantIds


def attendant_submission_gain(attendants: list[RestAttendant]) -> int:
    if not attendants:
        return 0
    skill_bonus = sum(int(a.skill // 50) for a in attendants)
    return len(attendants) * REST_ATTENDANT_SUBMISSION + skill_bonus


def rest_program_cost() -> float:
    return REST_PROGRAM.weeks * REST_PROGRAM.weekly_cost


def free_rest_slots(state: RestZoneState) -> int:
    return max(0, rest_zone_capacity(state) - len(state.placements))


def resting_character_ids(state: RestZoneState) -> list[str]:
    return [p.characterId for p in state.placements]


def find_placement(state: RestZoneState, character_id: str) -> RestPlacement | None:
    return next((p for p in state.placements if p.characterId == character_id), None)


def rest_eligibility(
    character: Character,
    state: RestZoneState,
    availability: RestZoneAvailability,
) -> RestEligibility:
    if character.id in availability.hospitalPatientIds:
        return RestEligibility(False, f"{character.name} лежит в больнице — сначала выписка.")
    if character.id in availability.busyCharacterIds:
        return RestEligibility(False, f"{character.name} сейчас в поле — отдых отменяется.")
    if find_placement(state, character.id):
        return RestEligibility(False, f"{character.name} уже на отдыхе в зоне восстановления.")
    if character.pregnancy and character.pregnancy.status == "hospitalized":
        return RestEligibility(False, f"{character.name} в родовом отделении — нужен уход, а не отпуск.")
    if assess_care_needs(character).severity == "stable":
        return RestEligibility(False, f"{character.name} чувствует себя хорошо, отдых не требуется.")
    if free_rest_slots(state) <= 0:
        return RestEligibility(False, "В зоне отдыха нет свободных мест.")
    return RestEligibility(True, "")


def admit_to_rest(character: Character, week: int, random: RandomFn = _random.random) -> RestPlacement:
    return RestPlacement(
        id="rest_" + to_base36(math.floor(random() * 1e15)),
        characterId=character.id,
        characterName=character.name,
        programName=REST_PROGRAM.name,
        weeksTotal=REST_PROGRAM.weeks,
        weeksRemaining=REST_PROGRAM.weeks,
        returnVenue=character.assignedVenue or "trade",
        admittedWeek=week,
    )


def _auto_admit_exhausted(
    state: RestZoneState,
    roster: list[Character],
    attendants: list[RestAttendant],
    availability: RestZoneAvailability,
    week: int,
    logs: list[str],
    random: RandomFn,
) -> tuple[list[Character], list[RestPlacement]]:
    if not attendants:
        return roster, []
    free_slots = free_rest_slots(state)
    if free_slots <= 0:
        return roster, []

    admissions = min(free_slots, len(attendants))
    resting_ids = {p.characterId for p in state.placements}
    busy_ids = set(availability.busyCharacterIds)
    hospital_ids = set(availability.hospitalPatientIds)

    def severity(c: Character) -> int:
        return 3 if c.exhaustionLevel == "Burned Out" else 2 if c.exhaustionLevel == "Exhausted" else 1

    candidates = [
        c
        for c in roster
        if c.id not in resting_ids
        and c.id not in busy_ids
        and c.id not in hospital_ids
        and not (c.pregnancy and c.pregnancy.status == "hospitalized")
        and any(n.kind == "rest" for n in assess_care_needs(c).needs)
    ]
    candidates.sort(key=lambda c: (severity(c), c.exactExhaustion), reverse=True)
    candidates = candidates[:admissions]

    new_placements: list[RestPlacement] = []
    for character in roster:
        if not any(c.id == character.id for c in candidates):
            continue
        placement = admit_to_rest(character, week, random)
        new_placements.append(placement)
        attendant = attendants[len(new_placements) - 1]
        logs.append(
            f"ЗОНА ОТДЫХА: {attendant.name} отправляет {character.name} на программу восстановления "
            f"(усталость: {character.exhaustionLevel}, {character.exactExhaustion}/100)."
        )

    return roster, new_placements


def advance_rest_zone_week(
    state: RestZoneState,
    roster: list[Character],
    attendants: list[RestAttendant] | None = None,
    availability: RestZoneAvailability | None = None,
    week: int = 0,
    random: RandomFn = _random.random,
) -> RestWeekResult:
    attendants = attendants or []
    availability = availability or RestZoneAvailability()
    logs: list[str] = []
    discharged: list[str] = []
    hosted_weeks = 0
    submission_gain = attendant_submission_gain(attendants)

    _, new_placements = _auto_admit_exhausted(state, roster, attendants, availability, week, logs, random)

    resting_roster: list[Character] = []
    for character in roster:
        placement = find_placement(state, character.id)
        if not placement:
            resting_roster.append(character)
            continue
        hosted_weeks += 1
        finishing = placement.weeksRemaining <= 1
        exact_exhaustion = max(0, character.exactExhaustion - REST_PROGRAM.exhaustion_recovery)
        exact_health = min(100, character.exactHealth + REST_PROGRAM.health_recovery)
        skin_condition = (
            improve_skin_condition(character.skinCondition)
            if finishing and REST_PROGRAM.skin_recovery
            else character.skinCondition
        )
        resting_roster.append(
            replace(
                character,
                exactExhaustion=exact_exhaustion,
                exhaustionLevel=exhaustion_from_exact(exact_exhaustion),
                exactHealth=exact_health,
                healthLevel=health_from_exact(exact_health),
                loyalty=min(100, character.loyalty + REST_PROGRAM.loyalty_recovery),
                submission=min(100, (character.submission or 0) + max(REST_PROGRAM.submission_recovery, submission_gain)),
                skinCondition=skin_condition,
            )
        )

    placements: list[RestPlacement] = []
    roster_ids = {c.id for c in roster}
    for placement in state.placements:
        if placement.characterId not in roster_ids:
            logs.append(f"ЗОНА ОТДЫХА: {placement.characterName} покидает зону отдыха — персонал покинул синдикат.")
            continue
        weeks_remaining = placement.weeksRemaining - 1
        if weeks_remaining <= 0:
            discharged.append(placement.characterName)
            logs.append(
                f"REST ZONE: {placement.characterName} завершил программу «{placement.programName}» "
                f"({placement.weeksTotal} нед.) и вернулся к службе."
            )
        else:
            placements.append(replace(placement, weeksRemaining=weeks_remaining))

    placements.extend(new_placements)

    return RestWeekResult(
        state=RestZoneState(
            seats=state.seats,
            attendantIds=state.attendantIds,
            placements=placements,
            totalWeeksHosted=state.totalWeeksHosted + hosted_weeks,
            totalSpent=state.totalSpent,
        ),
        roster=resting_roster,
        logs=logs,
        discharged=discharged,
    )


def _tier_seats(seats: object) -> int:
    try:
        level = int(float(seats))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        level = 0
    return REST_ZONE_TIERS[level - 1].seats if 1 <= level <= len(REST_ZONE_TIERS) else REST_ZONE_BASE_SEATS


def normalize_rest_zone(raw: object, roster: list[Character], employees: list[RestAttendant] | None = None) -> RestZoneState:
    employees = employees or []
    if not isinstance(raw, dict):
        return create_rest_zone_state()
    roster_ids = {c.id for c in roster}
    raw_seats = raw.get("seats")
    seats = max(REST_ZONE_BASE_SEATS, int(float(raw_seats or 0)) or _tier_seats(raw.get("level")))
    employee_ids = {e.id for e in employees}
    weeks_total = max(1, REST_PROGRAM.weeks)

    raw_att = raw.get("attendantIds")
    attendant_ids = (
        [i for i in raw_att if isinstance(i, str) and i in employee_ids]
        if isinstance(raw_att, list)
        else []
    )

    raw_place = raw.get("placements")
    placements: list[RestPlacement] = []
    if isinstance(raw_place, list):
        for p in raw_place:
            if not isinstance(p, dict):
                continue
            cid = p.get("characterId")
            if not isinstance(cid, str) or cid not in roster_ids:
                continue
            try:
                wr = int(float(p.get("weeksRemaining") or weeks_total))
            except (TypeError, ValueError):
                wr = weeks_total
            placements.append(
                RestPlacement(
                    id=str(p.get("id", "")),
                    characterId=cid,
                    characterName=str(p.get("characterName", "")),
                    programName=REST_PROGRAM.name,
                    weeksTotal=weeks_total,
                    weeksRemaining=max(1, min(weeks_total, wr)),
                    returnVenue=str(p.get("returnVenue", "trade")),
                    admittedWeek=int(float(p.get("admittedWeek") or 0)),
                )
            )
        placements = placements[:seats]

    def _num(key: str) -> int:
        try:
            return max(0, int(float(raw.get(key) or 0)))
        except (TypeError, ValueError):
            return 0

    return RestZoneState(
        seats=seats,
        attendantIds=attendant_ids,
        placements=placements,
        totalWeeksHosted=_num("totalWeeksHosted"),
        totalSpent=_num("totalSpent"),
    )


def nextRestSeatCost(state: RestZoneState) -> int:  # noqa: N802
    extra_seats = max(0, state.seats - REST_ZONE_BASE_SEATS)
    return round(REST_SEAT_BASE_COST * (1 + REST_SEAT_COST_GROWTH) ** extra_seats)


def recommendedAttendantCount(seats: int) -> int:  # noqa: N802
    import math
    return max(1, math.ceil(seats / SEATS_PER_ATTENDANT))