"""Parity port of src/schoolEngine.test.ts."""

from __future__ import annotations

from emporium_core._js import js_round
from emporium_core.engines.school import (
    SCHOOL_COURSE_BY_ID,
    SCHOOL_COURSES,
    STUDENT_SKILL_CAP_RATIO,
    TEACHING_QUALITY_WEIGHTS,
    SchoolEnrolment,
    SchoolTickOptions,
    TeacherProfile,
    can_teach_course,
    cancel_enrolment,
    charisma_stat_of,
    enroll_student,
    intelligence_stat_of,
    student_skill_cap,
    teaching_quality,
    teaching_stat_of,
    tick_school,
)
from emporium_core.game_types import Character

_BASE_TEACHER = TeacherProfile(name="Наставник", skill=70, teachingSkill=70, charisma=60, intelligence=50)


def base_student(**overrides: object) -> Character:
    base = {
        "id": "s1", "name": "Ученик", "gender": "women", "age": 22,
        "exactHealth": 80, "wounds": [], "skill": 50, "submission": 50,
        "loyalty": 50, "region": "region_1", "regionName": "Регион 1",
    }
    base.update(overrides)
    return Character(**base)  # type: ignore[arg-type]


def test_teaching_quality() -> None:
    assert teaching_quality(_BASE_TEACHER) == js_round(70 * 0.5 + 60 * 0.25 + 50 * 0.25)
    assert teaching_quality(TeacherProfile(name="t", skill=100)) == js_round(100 * 0.6 * 0.5 + 50 * 0.25 + 50 * 0.25)
    assert teaching_quality(TeacherProfile(name="t", skill=0, teachingSkill=0, charisma=0, intelligence=0)) == 0


def test_stat_defaults() -> None:
    assert teaching_stat_of(TeacherProfile(name="t", skill=100)) == 60
    assert charisma_stat_of(TeacherProfile(name="t", skill=50)) == 50
    assert intelligence_stat_of(TeacherProfile(name="t", skill=50)) == 50
    assert teaching_stat_of(TeacherProfile(name="t", skill=40, teachingSkill=90)) == 90


def test_student_skill_cap() -> None:
    assert student_skill_cap(TeacherProfile(name="t", skill=100)) == 90
    assert student_skill_cap(TeacherProfile(name="t", skill=70)) == 63
    assert student_skill_cap(TeacherProfile(name="t", skill=1)) == 1
    assert student_skill_cap(TeacherProfile(name="t", skill=0)) == 1
    assert STUDENT_SKILL_CAP_RATIO == 0.9


def test_can_teach() -> None:
    weak = TeacherProfile(name="t", skill=70, teachingSkill=10)
    strong = TeacherProfile(name="t", skill=70, teachingSkill=90)
    assert can_teach_course(weak, SCHOOL_COURSE_BY_ID["basic"]) is False
    assert can_teach_course(strong, SCHOOL_COURSE_BY_ID["vocational"]) is True


def test_weights_sum_to_one() -> None:
    s = TEACHING_QUALITY_WEIGHTS.teaching + TEACHING_QUALITY_WEIGHTS.charisma + TEACHING_QUALITY_WEIGHTS.intelligence
    assert s == 1


def test_courses() -> None:
    assert len(SCHOOL_COURSES) == 4
    for c in SCHOOL_COURSES:
        assert c.duration_weeks > 0
        assert c.min_teacher_level > 0
    by_id = SCHOOL_COURSE_BY_ID
    assert by_id["basic"].duration_weeks == 4
    assert by_id["vocational"].duration_weeks == 6
    assert by_id["dispositional"].duration_weeks == 3
    assert by_id["commercial"].duration_weeks == 4
    assert by_id["commercial"].weekly_income > 0
    assert len([c for c in SCHOOL_COURSES if c.weekly_income > 0]) == 1


def test_course_by_id_covers_all() -> None:
    assert sorted(SCHOOL_COURSE_BY_ID.keys()) == sorted(c.id for c in SCHOOL_COURSES)


def test_tick_advances_not_graduate() -> None:
    enrolments = [SchoolEnrolment("s1", "basic", 0, 1)]
    result = tick_school(_opts([base_student()], enrolments))
    assert result.graduates == []
    assert len(result.enrolments) == 1
    assert result.enrolments[0].weeksAttended == 1
    assert result.fees_collected == SCHOOL_COURSE_BY_ID["basic"].weekly_fee


def test_tick_graduate() -> None:
    enrolments = [SchoolEnrolment("s1", "basic", 3, 1)]
    result = tick_school(_opts([base_student()], enrolments))
    assert len(result.graduates) == 1
    student = result.roster[0]
    assert student.trainedAtEmporium is True
    assert student.skill >= 50
    assert any("завершил" in line for line in result.log)


def test_tick_skill_capped() -> None:
    weak = TeacherProfile(name="Weak", skill=20, teachingSkill=20, charisma=20, intelligence=20)
    enrolments = [SchoolEnrolment("s1", "basic", 3, 1)]
    student = base_student(skill=10)
    result = tick_school(_opts([student], enrolments, teacher=weak))
    assert result.roster[0].skill <= student_skill_cap(weak)


def test_tick_incapacitated() -> None:
    wounded = base_student(id="w1", wounds=[{"id": "w1"}])
    sick = base_student(id="w2", exactHealth=20)
    enrolments = [
        SchoolEnrolment("w1", "basic", 0, 1),
        SchoolEnrolment("w2", "basic", 0, 1),
    ]
    result = tick_school(_opts([wounded, sick], enrolments))
    assert result.graduates == []
    assert len(result.enrolments) == 2
    assert all(e.weeksAttended == 0 for e in result.enrolments)
    assert result.fees_collected == 0


def test_tick_dispositional() -> None:
    enrolments = [SchoolEnrolment("s1", "dispositional", 2, 1)]
    student = base_student(skill=50, submission=40, loyalty=40)
    result = tick_school(_opts([student], enrolments))
    assert result.roster[0].skill == 50
    assert result.roster[0].submission > 40
    assert result.roster[0].loyalty > 40
    assert result.roster[0].trainedAtEmporium is False


def test_tick_commercial() -> None:
    enrolments = [SchoolEnrolment("s1", "commercial", 3, 1)]
    result = tick_school(_opts([base_student()], enrolments))
    assert result.fees_collected == 0
    assert result.commercial_income == SCHOOL_COURSE_BY_ID["commercial"].weekly_income


def test_tick_no_teacher() -> None:
    enrolments = [SchoolEnrolment("s1", "basic", 3, 1)]
    student = base_student(skill=10)
    result = tick_school(_opts([student], enrolments, teacher=None))
    assert len(result.graduates) == 1
    assert result.roster[0].skill > 10


def test_tick_drops_ghost_enrolments() -> None:
    enrolments = [SchoolEnrolment("ghost", "basic", 0, 1)]
    result = tick_school(_opts([base_student()], enrolments))
    assert result.enrolments == []
    assert result.fees_collected == 0


def test_enroll_replaces() -> None:
    enrolments = [SchoolEnrolment("s1", "basic", 2, 1)]
    nxt = enroll_student(enrolments, "s1", "vocational", 3)
    assert len(nxt) == 1
    assert nxt[0].courseId == "vocational"
    assert nxt[0].weeksAttended == 0
    assert nxt[0].startedWeek == 3


def test_enroll_keeps_others() -> None:
    enrolments = [
        SchoolEnrolment("s1", "basic", 1, 1),
        SchoolEnrolment("s2", "dispositional", 0, 2),
    ]
    nxt = enroll_student(enrolments, "s1", "commercial", 3)
    assert len(nxt) == 2
    assert next(e for e in nxt if e.characterId == "s2").courseId == "dispositional"


def test_cancel() -> None:
    enrolments = [
        SchoolEnrolment("s1", "basic", 1, 1),
        SchoolEnrolment("s2", "dispositional", 0, 2),
    ]
    nxt = cancel_enrolment(enrolments, "s1")
    assert len(nxt) == 1
    assert nxt[0].characterId == "s2"
    assert cancel_enrolment([], "s1") == []


def test_cancel_unknown_noop() -> None:
    enrolments = [SchoolEnrolment("s1", "basic", 1, 1)]
    assert cancel_enrolment(enrolments, "nope") == enrolments


def _opts(
    roster: list[Character],
    enrolments: list[SchoolEnrolment],
    teacher: TeacherProfile | None = _BASE_TEACHER,
    week: int = 5,
) -> SchoolTickOptions:
    return SchoolTickOptions(roster=roster, enrolments=enrolments, teacher=teacher, week=week)