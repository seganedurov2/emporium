"""Correction Centre — port of ``src/correctionEngine.ts``.

Obedience-conditioning courses that raise Fear and, past a threshold, convert the
excess into permanent Assimilation. Open groups (no teacher cap); the centre never
kills — a life-threatening wound sends the trainee to the Hospital instead.
Pure over roster + enrolments.
"""

from __future__ import annotations

import random as _random
from collections.abc import Callable
from dataclasses import dataclass, replace

from emporium_core.engines.wound import Wound, WoundOptions, applyWound
from emporium_core.game_types import Character

RandomFn = Callable[[], float]

CorrectionCourseId = str
CorrectionIntensity = str

FEAR_TO_ASSIMILATION_THRESHOLD = 70
ASSIMILATION_CONVERSION_RATE = 0.5
FEAR_HOSPITAL_THRESHOLD = 95


@dataclass(frozen=True, slots=True)
class CorrectionCourseDefinition:
    id: CorrectionCourseId
    name: str
    shortDescription: str  # noqa: N815
    fearTarget: int  # noqa: N815
    durationWeeks: int  # noqa: N815
    weeklyFee: float  # noqa: N815
    developsSkills: list[str]  # noqa: N815
    grantsTrainedStatus: bool  # noqa: N815
    weeklyIncome: float  # noqa: N815
    injuryChance: float  # noqa: N815
    minFear: int  # noqa: N815


CORRECTION_COURSES: list[CorrectionCourseDefinition] = [
    CorrectionCourseDefinition(
        "adaptation", "Курс адаптации",
        "Шесть недель перевоспитания: растёт страх, развиваются три эротических навыка, по завершении — статус «Обучен в Emporium».",
        80, 6, 420, ["Обслуживание", "Покорность", "Выносливость"], True, 0, 0.22, 10,
    ),
    CorrectionCourseDefinition(
        "commercial_discipline", "Коммерческая дисциплина",
        "Платный курс дрессировки: страх растёт, а центр получает доход с каждого ученика.",
        90, 4, 0, ["Обслуживание", "Дисциплина"], False, 340, 0.28, 25,
    ),
]

CORRECTION_COURSE_BY_ID: dict[CorrectionCourseId, CorrectionCourseDefinition] = {
    c.id: c for c in CORRECTION_COURSES
}

CORRECTION_INTENSITY_TARGETS: dict[CorrectionIntensity, int] = {
    "standard": 80, "enhanced": 90, "intensive": 100,
}

CORRECTION_INTENSITY_LABELS: dict[CorrectionIntensity, str] = {
    "standard": "Стандартная (цель 80)",
    "enhanced": "Усиленная (цель 90)",
    "intensive": "Интенсивная (цель 100)",
}

FEAR_GAIN_BY_INTENSITY: dict[CorrectionIntensity, int] = {
    "standard": 6, "enhanced": 9, "intensive": 13,
}


@dataclass(slots=True)
class CorrectionEnrolment:
    characterId: str  # noqa: N815
    courseId: CorrectionCourseId  # noqa: N815
    intensity: CorrectionIntensity
    weeksAttended: int  # noqa: N815
    startedWeek: int  # noqa: N815
    hospitalised: bool | None = None


def _clamp(value: float, lo: float = 0, hi: float = 100) -> float:
    return max(lo, min(hi, value))


def weeklyFearGain(intensity: CorrectionIntensity, currentFear: float) -> int:  # noqa: N802
    base = FEAR_GAIN_BY_INTENSITY[intensity]
    resistance = currentFear / 100
    return max(1, round(base * (1.25 - resistance * 0.5)))


@dataclass(slots=True)
class FearConversion:
    fear: float
    assimilation: float
    converted: int


def convertFear(fear: float, assimilation: float) -> FearConversion:  # noqa: N802
    if fear <= FEAR_TO_ASSIMILATION_THRESHOLD:
        return FearConversion(fear, assimilation, 0)
    excess = fear - FEAR_TO_ASSIMILATION_THRESHOLD
    converted = round(excess * ASSIMILATION_CONVERSION_RATE)
    return FearConversion(_clamp(fear - converted), _clamp(assimilation + converted), converted)


@dataclass(slots=True)
class CorrectionTickOptions:
    roster: list[Character]
    enrolments: list[CorrectionEnrolment]
    week: int
    hasMedic: bool | None = None  # noqa: N815
    random: RandomFn | None = None


@dataclass(slots=True)
class CorrectionTickResult:
    roster: list[Character]
    enrolments: list[CorrectionEnrolment]
    hospitalised: list[str]
    graduates: list[str]
    feesCollected: float
    commercialIncome: float
    log: list[str]


def tickCorrectionCentre(options: CorrectionTickOptions) -> CorrectionTickResult:  # noqa: N802
    roster = options.roster
    week = options.week
    rng = options.random or _random.random
    enrolments: list[CorrectionEnrolment] = []
    hospitalised: list[str] = []
    graduates: list[str] = []
    log: list[str] = []
    fees_collected = 0.0
    commercial_income = 0.0

    next_by_id = {c.id: c for c in roster}

    for enrolment in options.enrolments:
        character = next_by_id.get(enrolment.characterId)
        if character is None:
            continue
        course = CORRECTION_COURSE_BY_ID.get(enrolment.courseId)
        if course is None:
            continue

        if enrolment.hospitalised:
            enrolments.append(enrolment)
            continue

        fees_collected += course.weeklyFee
        commercial_income += course.weeklyIncome

        fear = _clamp(character.fear + weeklyFearGain(enrolment.intensity, character.fear))
        conversion = convertFear(fear, character.assimilation)

        updated = replace(
            character,
            fear=conversion.fear,
            assimilation=conversion.assimilation,
            submission=_clamp(character.submission + 2),
        )

        if rng() < course.injuryChance:
            base_severity = 20 + round(rng() * 55)
            severity = round(base_severity * 0.5) if options.hasMedic else base_severity
            wound_result = applyWound(updated, WoundOptions(severity=severity, week=week, random=rng))
            if wound_result.fatal:
                updated = replace(
                    updated,
                    healthLevel="Critical",
                    exactHealth=min(updated.exactHealth if updated.exactHealth is not None else 40, 12),
                )
                next_by_id[character.id] = updated
                enrolments.append(replace(enrolment, hospitalised=True))
                hospitalised.append(character.name)
                log.append(
                    f"{character.name} получил(а) опасное для жизни ранение на «{course.name}» — автоматический медик стабилизировал и отправил в Больницу."
                )
                continue
            updated = wound_result.character
            log.append(f"На «{course.name}»: {wound_result.log}{' Медик обработал травму.' if options.hasMedic else ''}")

        weeks_attended = enrolment.weeksAttended + 1
        if weeks_attended < course.durationWeeks:
            next_by_id[character.id] = updated
            enrolments.append(replace(enrolment, weeksAttended=weeks_attended))
            continue

        if course.grantsTrainedStatus:
            updated = replace(updated, submission=_clamp(updated.submission + 8), trainedAtEmporium=True)
        else:
            updated = replace(updated, submission=_clamp(updated.submission + 8))
        next_by_id[character.id] = updated
        graduates.append(character.name)
        skill_note = f", развиты навыки: {', '.join(course.developsSkills)}" if course.developsSkills else ""
        log.append(
            f"{character.name} завершил(а) «{course.name}»: страх {round(conversion.fear)}, ассимиляция {round(conversion.assimilation)}{skill_note}."
        )

    return CorrectionTickResult(
        roster=[next_by_id.get(c.id, c) for c in roster],
        enrolments=enrolments,
        hospitalised=hospitalised,
        graduates=graduates,
        feesCollected=fees_collected,
        commercialIncome=commercial_income,
        log=log,
    )


def enrollInCorrection(  # noqa: N802
    enrolments: list[CorrectionEnrolment],
    characterId: str,  # noqa: N803
    courseId: CorrectionCourseId,  # noqa: N803
    intensity: CorrectionIntensity,
    week: int,
) -> list[CorrectionEnrolment]:
    return [
        *filter(lambda e: e.characterId != characterId, enrolments),
        CorrectionEnrolment(characterId, courseId, intensity, 0, week),
    ]


def cancelCorrectionEnrolment(  # noqa: N802
    enrolments: list[CorrectionEnrolment], characterId: str,  # noqa: N803
) -> list[CorrectionEnrolment]:
    return [e for e in enrolments if e.characterId != characterId]


CourseWound = Wound