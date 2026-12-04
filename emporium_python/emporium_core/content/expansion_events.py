"""Expansion event content — port of ``src/content/expansionEvents.ts``.

New facilities and employee events. Every event declares campaign conditions;
the resolver only offers events that match the current save.
"""

from __future__ import annotations

from emporium_core.types import (
    EmployeeExperienceEffect,
    EmployeeMoraleEffect,
    ExpansionEvent,
    ExpansionEventChoice,
    ExpansionEventCondition,
    FundsEffect,
    ReputationEffect,
)

EXPANSION_EVENTS: list[ExpansionEvent] = [
    ExpansionEvent(
        kind="expansion",
        id="expansion_local_education_grant",
        title="Грант на профессиональное обучение",
        description="Региональный фонд развития предлагает поддержать корпоративное обучение. Деньги можно направить на улучшение учебной инфраструктуры.",
        category="education",
        conditions=[ExpansionEventCondition(min_week=3)],
        choices=[
            ExpansionEventChoice(id="accept", text="Принять грант (+$8 000, +2 репутации)", result_message="Фонд перечислил грант на развитие обучения.", effects=[FundsEffect(type="funds", delta=8000), ReputationEffect(type="reputation", delta=2)]),
            ExpansionEventChoice(id="decline", text="Отказаться от предложения (+1 репутация)", result_message="Компания поблагодарила фонд за предложение и укрепила деловые связи.", effects=[ReputationEffect(type="reputation", delta=1)]),
        ],
    ),
    ExpansionEvent(
        kind="expansion",
        id="expansion_school_audit",
        title="Проверка школьной программы",
        description="Проверяющий предлагает аудит курсов и расписания. Исправления займут ресурсы, но помогут сотрудникам учиться эффективнее.",
        category="education",
        conditions=[ExpansionEventCondition(building_id="school", min_building_level=1)],
        choices=[
            ExpansionEventChoice(id="audit", text="Оплатить аудит (-$4 000, +3 репутации)", result_message="Аудит помог улучшить программу обучения.", effects=[FundsEffect(type="funds", delta=-4000), ReputationEffect(type="reputation", delta=3)]),
            ExpansionEventChoice(id="defer", text="Отложить проверку", result_message="Проверку программы перенесли на следующий период.", effects=[]),
        ],
    ),
    ExpansionEvent(
        kind="expansion",
        id="expansion_guest_lecturer",
        title="Приглашённый лектор",
        description="Опытный преподаватель предлагает провести открытую лекцию для команды и поделиться материалами курса.",
        category="education",
        conditions=[ExpansionEventCondition(employee_specialty="teacher")],
        choices=[
            ExpansionEventChoice(id="host", text="Организовать лекцию (-$2 500, опыт преподавателей)", result_message="Сотрудники получили практические материалы и опыт.", effects=[FundsEffect(type="funds", delta=-2500), EmployeeExperienceEffect(type="employeeExperience", delta=30, specialty="teacher")]),
            ExpansionEventChoice(id="pass", text="Вежливо отказаться", result_message="Лекцию решили провести в другой раз.", effects=[]),
        ],
    ),
    ExpansionEvent(
        kind="expansion",
        id="expansion_course_materials",
        title="Срочная закупка учебных материалов",
        description="Поставщик предлагает комплект материалов со скидкой. Школа сможет использовать их уже на следующей неделе.",
        category="education",
        conditions=[ExpansionEventCondition(building_id="school", min_building_level=1, min_funds=2500)],
        choices=[
            ExpansionEventChoice(id="purchase", text="Купить комплект (-$2 500, опыт преподавателей)", result_message="Учебные материалы поступили в школу.", effects=[FundsEffect(type="funds", delta=-2500), EmployeeExperienceEffect(type="employeeExperience", delta=25, specialty="teacher")]),
            ExpansionEventChoice(id="skip", text="Не покупать", result_message="Школа продолжит работать с текущими материалами.", effects=[]),
        ],
    ),
    ExpansionEvent(
        kind="expansion",
        id="expansion_clinic_supply_delivery",
        title="Поставка медицинских расходников",
        description="Клиника может заказать дополнительный запас базовых медицинских материалов по фиксированной цене.",
        category="wellness",
        conditions=[ExpansionEventCondition(building_id="clinic", min_building_level=1, min_funds=3000)],
        choices=[
            ExpansionEventChoice(id="order", text="Заказать расходники (-$3 000, +2 репутации)", result_message="Поставка поступила в клинику, а партнёры отметили качество сервиса.", effects=[FundsEffect(type="funds", delta=-3000), ReputationEffect(type="reputation", delta=2)]),
            ExpansionEventChoice(id="wait", text="Дождаться обычной поставки", result_message="Клиника дождётся планового пополнения запасов.", effects=[]),
        ],
    ),
    ExpansionEvent(
        kind="expansion",
        id="expansion_clinic_community_day",
        title="День профилактических осмотров",
        description="Местное сообщество предлагает совместно провести день профилактики. Участие требует времени медицинского специалиста.",
        category="wellness",
        conditions=[ExpansionEventCondition(building_id="clinic", min_building_level=1, employee_specialty="clinician")],
        choices=[
            ExpansionEventChoice(id="participate", text="Участвовать (+$3 500, +4 репутации)", result_message="Партнёрство расширило сеть клиники и принесло доход.", effects=[FundsEffect(type="funds", delta=3500), ReputationEffect(type="reputation", delta=4)]),
            ExpansionEventChoice(id="decline", text="Отказаться от участия", result_message="Клиника сохранила расписание без изменений.", effects=[]),
        ],
    ),
    ExpansionEvent(
        kind="expansion",
        id="expansion_clinician_symposium",
        title="Медицинский симпозиум",
        description="Клинициста пригласили на профессиональную встречу. Компания может оплатить поездку и повысить квалификацию специалиста.",
        category="wellness",
        conditions=[ExpansionEventCondition(employee_specialty="clinician")],
        cooldown_weeks=12,
        choices=[
            ExpansionEventChoice(id="send", text="Оплатить участие (-$3 000, опыт клиницистов)", result_message="Сотрудник вернулся с новыми практическими знаниями.", effects=[FundsEffect(type="funds", delta=-3000), EmployeeExperienceEffect(type="employeeExperience", delta=35, specialty="clinician")]),
            ExpansionEventChoice(id="decline", text="Отказаться", result_message="Специалист продолжил работу по текущему плану.", effects=[]),
        ],
    ),
    ExpansionEvent(
        kind="expansion",
        id="expansion_coaching_workshop",
        title="Практикум по развитию команды",
        description="Коуч предлагает провести короткий практикум по постановке целей и работе с нагрузкой.",
        category="wellness",
        conditions=[ExpansionEventCondition(building_id="self_development_center", min_building_level=1, employee_specialty="coach")],
        choices=[
            ExpansionEventChoice(id="run", text="Провести практикум (+$1 000, +5 морали сотрудников)", result_message="Команда согласовала план развития и улучшила рабочее взаимодействие.", effects=[FundsEffect(type="funds", delta=1000), EmployeeMoraleEffect(type="employeeMorale", delta=5)]),
            ExpansionEventChoice(id="later", text="Перенести на следующую неделю", result_message="Практикум перенесли без дополнительных расходов.", effects=[]),
        ],
    ),
    ExpansionEvent(
        kind="expansion",
        id="expansion_mentor_network",
        title="Сеть наставников",
        description="Деловое объединение предлагает обмен наставниками для специалистов, работающих в центре саморазвития.",
        category="operations",
        conditions=[ExpansionEventCondition(building_id="self_development_center", min_building_level=1)],
        choices=[
            ExpansionEventChoice(id="join", text="Вступить в сеть (+3 морали, опыт коучей)", result_message="Центр подключился к сети профессионального обмена.", effects=[EmployeeMoraleEffect(type="employeeMorale", delta=3), EmployeeExperienceEffect(type="employeeExperience", delta=20, specialty="coach")]),
            ExpansionEventChoice(id="decline", text="Пока не вступать", result_message="Компания решила вернуться к предложению позднее.", effects=[]),
        ],
    ),
    ExpansionEvent(
        kind="expansion",
        id="expansion_facility_inspection",
        title="Проверка вспомогательных помещений",
        description="Инспектор нашёл несколько небольших несоответствий в обслуживании здания. Можно исправить их сейчас или дождаться следующей проверки.",
        category="operations",
        conditions=[ExpansionEventCondition(min_week=6, building_id="school", min_building_level=1)],
        choices=[
            ExpansionEventChoice(id="fix", text="Исправить замечания (-$2 000, +2 репутации)", result_message="Замечания устранены, здание прошло повторную проверку.", effects=[FundsEffect(type="funds", delta=-2000), ReputationEffect(type="reputation", delta=2)]),
            ExpansionEventChoice(id="defer", text="Отложить работы (-2 репутации)", result_message="Отсрочка сэкономила средства, но вызвала вопросы партнёров.", effects=[ReputationEffect(type="reputation", delta=-2)]),
        ],
    ),
    ExpansionEvent(
        kind="expansion",
        id="expansion_employee_award",
        title="Признание профессиональных заслуг",
        description="Партнёры отметили результаты одного из штатных специалистов и предлагают небольшую премию за командный вклад.",
        category="opportunity",
        conditions=[ExpansionEventCondition(min_week=5, employee_specialty="teacher")],
        choices=[
            ExpansionEventChoice(id="bonus", text="Выдать премию (-$1 500, +8 морали)", result_message="Премия отмечена сотрудником как признание вклада команды.", effects=[FundsEffect(type="funds", delta=-1500), EmployeeMoraleEffect(type="employeeMorale", delta=8, specialty="teacher")]),
            ExpansionEventChoice(id="recognize", text="Поблагодарить публично (+2 репутации)", result_message="Партнёры положительно оценили вклад команды.", effects=[ReputationEffect(type="reputation", delta=2)]),
        ],
    ),
]