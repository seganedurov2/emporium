"""School training courses — port of ``src/schoolEngine.ts``."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Literal

from emporium_core._js import js_round
from emporium_core.game_types import Character

SchoolCourseId = Literal["basic", "vocational", "dispositional", "commercial"]


@dataclass(frozen=True, slots=True)
class SchoolCourseDefinition:
    id: SchoolCourseId
    name: str
    short_description: str
    duration_weeks: int
    weekly_fee: float
    skill_reward: float
    submission_reward: float
    weekly_income: float
    grants_trained_status: bool
    min_teacher_level: int


SCHOOL_COURSES: list[SchoolCourseDefinition] = [
    SchoolCourseDefinition("basic", "Базовый курс", "Общая подготовка: поднимает базовый навык и выдаёт статус «Обучен в Emporium».", 4, 350, 8, 0, 0, True, 20),
    SchoolCourseDefinition("vocational", "Профессиональный курс", "Углублённая специализация. Уровень ученика не превысит 90% уровня преподавателя.", 6, 520, 14, 0, 0, True, 40),
    SchoolCourseDefinition("dispositional", "Курс дисциплины", "Работа с характером: растёт покорность и лояльность, а не навык.", 3, 280, 0, 12, 0, False, 25),
    SchoolCourseDefinition("commercial", "Коммерческий курс", "Обучение с отработкой: ученик приносит небольшой доход, пока учится.", 4, 0, 6, 4, 260, True, 30),
]

SCHOOL_COURSE_BY_ID: dict[SchoolCourseId, SchoolCourseDefinition] = {c.id: c for c in SCHOOL_COURSES}


@dataclass(frozen=True, slots=True)
class TeachingQualityWeights:
    teaching: float = 0.5
    charisma: float = 0.25
    intelligence: float = 0.25


TEACHING_QUALITY_WEIGHTS = TeachingQualityWeights()
STUDENT_SKILL_CAP_RATIO = 0.9


@dataclass(slots=True)
class SchoolEnrolment:
    characterId: str
    courseId: SchoolCourseId
    weeksAttended: int
    startedWeek: int


@dataclass(slots=True)
class TeacherProfile:
    name: str
    skill: float
    teachingSkill: float | None = None
    charisma: float | None = None
    intelligence: float | None = None


def _clamp(value: float, lo: float = 0, hi: float = 100) -> float:
    return max(lo, min(hi, value))


def teaching_stat_of(teacher: TeacherProfile) -> float:
    return teacher.teachingSkill if teacher.teachingSkill is not None else js_round(teacher.skill * 0.6)


def charisma_stat_of(teacher: TeacherProfile) -> float:
    return teacher.charisma if teacher.charisma is not None else 50


def intelligence_stat_of(teacher: TeacherProfile) -> float:
    return teacher.intelligence if teacher.intelligence is not None else 50


def teaching_quality(teacher: TeacherProfile) -> int:
    quality = (
        teaching_stat_of(teacher) * TEACHING_QUALITY_WEIGHTS.teaching
        + charisma_stat_of(teacher) * TEACHING_QUALITY_WEIGHTS.charisma
        + intelligence_stat_of(teacher) * TEACHING_QUALITY_WEIGHTS.intelligence
    )
    return int(_clamp(js_round(quality)))


def student_skill_cap(teacher: TeacherProfile) -> int:
    return max(1, int(teacher.skill * STUDENT_SKILL_CAP_RATIO))


def can_teach_course(teacher: TeacherProfile, course: SchoolCourseDefinition) -> bool:
    return teaching_stat_of(teacher) >= course.min_teacher_level


@dataclass(slots=True)
class SchoolTickOptions:
    roster: list[Character]
    enrolments: list[SchoolEnrolment]
    teacher: TeacherProfile | None
    week: int
    random: Callable[[], float] | None = None


@dataclass(slots=True)
class SchoolTickResult:
    roster: list[Character]
    enrolments: list[SchoolEnrolment]
    graduates: list[str]
    fees_collected: float
    commercial_income: float
    log: list[str]


def tick_school(options: SchoolTickOptions) -> SchoolTickResult:
    roster = options.roster
    teacher = options.teacher
    enrolments: list[SchoolEnrolment] = []
    graduates: list[str] = []
    log: list[str] = []
    fees_collected = 0.0
    commercial_income = 0.0

    by_id = {c.id: c for c in roster}
    next_map = {c.id: c for c in roster}

    for enrolment in options.enrolments:
        character = by_id.get(enrolment.characterId)
        if not character:
            continue
        course = SCHOOL_COURSE_BY_ID.get(enrolment.courseId)
        if not course:
            continue

        incapacitated = len(character.wounds) > 0 or character.exactHealth <= 30
        if incapacitated:
            enrolments.append(enrolment)
            continue

        fees_collected += course.weekly_fee
        commercial_income += course.weekly_income

        weeks_attended = enrolment.weeksAttended + 1
        if weeks_attended < course.duration_weeks:
            enrolments.append(replace(enrolment, weeksAttended=weeks_attended))
            continue

        quality = teaching_quality(teacher) if teacher else 40
        quality_factor = 0.5 + quality / 100
        cap = student_skill_cap(teacher) if teacher else 60

        current_skill = character.skill
        gained = js_round(course.skill_reward * quality_factor)
        target_skill = min(cap, current_skill + gained)
        skill = max(current_skill, target_skill)

        submission = _clamp(character.submission + course.submission_reward)
        loyalty = _clamp(character.loyalty + js_round(course.submission_reward / 2))

        updated = replace(
            character,
            skill=skill,
            submission=submission,
            loyalty=loyalty,
            trainedAtEmporium=True if course.grants_trained_status else character.trainedAtEmporium,
        )
        next_map[character.id] = updated
        graduates.append(character.name)

        parts = [f"{character.name} завершил(а) «{course.name}»"]
        if skill > current_skill:
            parts.append(f"навык {current_skill} → {skill}")
        if course.submission_reward > 0:
            parts.append(f"покорность +{course.submission_reward}")
        if course.grants_trained_status:
            parts.append("статус «Обучен в Emporium»")
        log.append(f"{', '.join(parts)}.")

    return SchoolTickResult(
        roster=[next_map.get(c.id, c) for c in roster],
        enrolments=enrolments,
        graduates=graduates,
        fees_collected=fees_collected,
        commercial_income=commercial_income,
        log=log,
    )


def enroll_student(
    enrolments: list[SchoolEnrolment],
    character_id: str,
    course_id: SchoolCourseId,
    week: int,
) -> list[SchoolEnrolment]:
    return [
        *[e for e in enrolments if e.characterId != character_id],
        SchoolEnrolment(characterId=character_id, courseId=course_id, weeksAttended=0, startedWeek=week),
    ]


def cancel_enrolment(enrolments: list[SchoolEnrolment], character_id: str) -> list[SchoolEnrolment]:
    return [e for e in enrolments if e.characterId != character_id]