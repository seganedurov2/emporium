"""Дневной календарь кампании — port of ``src/dayCalendar.ts`` (TS).

Кампания по-прежнему идёт неделями (борда «Следующая неделя» = семь шагов),
но игрок проходит её днями. Каждый день недели — это «страница» календаря.

Дата кампании привязана к номеру недели и всегда стартует 1 января 2026 года,
так что неделя 1 — это 1–7 января 2026.

``buildDaySchedule`` читает сохранение кампании (в headless-ядре — plain dict
с теми же полями) и раскладывает всё, что в ней запланировано, по дням текущей
недели: караваны, захваты, VIP-контракты, закупки пленных, поставки из
регионов, больничные койки, зону отдыха, процедуры салона, ремонты зданий и
контракты сотрудников.
"""
from __future__ import annotations

import datetime as _dt
import math
from dataclasses import dataclass
from typing import Any, Literal

from emporium_core.calendar.day_calendar_tabs import GameTabId
from emporium_core.engines.buildings import get_building_definition

# Кампания всегда начинается 1 января 2026 года.
CALENDAR_START_YEAR = 2026
# Дней в кампании до начала игры: неделя 1 начинается ровно в эту дату.
DAYS_PER_WEEK = 7

_MONTHS_GENITIVE = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]
_MONTHS_SHORT = [
    "янв", "фев", "мар", "апр", "май", "июн",
    "июл", "авг", "сен", "окт", "ноя", "дек",
]
WEEKDAY_SHORT = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
WEEKDAY_LONG = [
    "понедельник", "вторник", "среда", "четверг",
    "пятница", "суббота", "воскресенье",
]
MONTH_NAMES = _MONTHS_GENITIVE
MONTH_NAMES_SHORT = _MONTHS_SHORT

# Номер недели, которая идёт первой в новой кампании.
FIRST_WEEK = 12

# Григорианская база: 1 января 2026, UTC (как Date.UTC в TS).
_EPOCH = _dt.datetime(2026, 1, 1, tzinfo=_dt.timezone.utc)


@dataclass(frozen=True)
class CampaignDate:
    """Календарная дата кампании. ``dayIndex`` — номер дня от 1 января 2026 (0-based)."""
    year: int
    # 0-based месяц, как в ``Date``.
    month: int
    # День месяца, 1–31.
    day: int
    # День недели, 0 — понедельник … 6 — воскресенье.
    weekday: int
    # Номер дня кампании (0-based).
    dayIndex: int


def _pad2(value: int) -> str:
    return str(value).zfill(2)


def campaignWeekForDay(dayIndex: float) -> int:
    """Номер недели, в которую попал переданный день. Неделя 1 начинается в
    день 0: день 0..6 — неделя 1, день 7..13 — неделя 2 и так далее."""
    return int(math.floor(max(0, math.floor(dayIndex)) / DAYS_PER_WEEK)) + 1


def dayOfWeek(dayIndex: float) -> int:
    """Номер дня (0-based) внутри недели: 0 — понедельник."""
    normalized = max(0, math.floor(dayIndex))
    return ((normalized % DAYS_PER_WEEK) + DAYS_PER_WEEK) % DAYS_PER_WEEK


def firstDayIndexOfWeek(week: float) -> int:
    """Первый день (0-based) указанной недели кампании."""
    return (max(1, math.floor(week)) - 1) * DAYS_PER_WEEK


def campaignDateForDay(dayIndex: float) -> CampaignDate:
    """Дата кампании по номеру дня. Кампания начинается 1 января 2026 года и
    идёт по григорианскому календарю."""
    normalized = max(0, math.floor(dayIndex))
    date = _EPOCH + _dt.timedelta(days=normalized)
    # В JS 0 — воскресенье; в календаре неделя начинается с понедельника.
    return CampaignDate(
        year=date.year,
        month=date.month - 1,
        day=date.day,
        weekday=date.weekday(),  # python Mon=0..Sun=6, same as the calendar
        dayIndex=normalized,
    )


def dayIndexForDate(year: int, month: int, day: int) -> int:
    """День кампании по дате. Для дат до 2026 года вернёт 0."""
    target = _dt.datetime(year, month + 1, day, tzinfo=_dt.timezone.utc)
    return max(0, round((target - _EPOCH).total_seconds() / 86400))


def campaignWeekForDate(year: int, month: int, day: int) -> int:
    """Номер недели по дате."""
    return campaignWeekForDay(dayIndexForDate(year, month, day))


def formatCampaignDate(date: CampaignDate) -> str:
    """«1 января 2026»."""
    return f"{date.day} {_MONTHS_GENITIVE[date.month]} {date.year}"


def formatIsoDate(date: CampaignDate) -> str:
    """«2026-01-01» — для ключей и атрибутов ``date``."""
    return f"{date.year}-{_pad2(date.month + 1)}-{_pad2(date.day)}"


def formatShortDate(date: CampaignDate) -> str:
    """«01.01.2026»."""
    return f"{_pad2(date.day)}.{_pad2(date.month + 1)}.{date.year}"


def formatDayHeading(date: CampaignDate) -> str:
    """«Пн, 1 января» — подпись дня в ленте недели."""
    return f"{WEEKDAY_SHORT[date.weekday]}, {date.day} {_MONTHS_GENITIVE[date.month]}"


def formatMonthHeading(year: int, month: int) -> str:
    """«янв 2026» — подпись месяца в календаре."""
    return f"{_MONTHS_SHORT[month]} {year}"


def monthGrid(year: int, month: int) -> list[CampaignDate | None]:
    """Раскладка месяца для сетки календаря: неделя начинается с понедельника."""
    days_in_month = (
        _dt.date(year + (month + 1) // 12, (month + 1) % 12 + 1, 1) - _dt.timedelta(days=1)
    ).day
    first_weekday = (_dt.date(year, month + 1, 1).weekday() + 1) % 7  # python Mon=0 -> JS-based Mon=0 here
    # python .weekday(): Mon=0..Sun=6 — тот же порядок, что и в календаре.
    first_weekday = _dt.date(year, month + 1, 1).weekday()
    cells: list[CampaignDate | None] = [None] * first_weekday
    for day in range(1, days_in_month + 1):
        cells.append(campaignDateForDay(dayIndexForDate(year, month, day)))
    while len(cells) % DAYS_PER_WEEK != 0:
        cells.append(None)
    return cells


def _day_index_in_week(daysBeforeEnd: int) -> int:
    """Индекс дня внутри недели. Неделя стартует в понедельник:
    ``daysRemaining`` считается от конца недели (воскресенья)."""
    return max(0, min(DAYS_PER_WEEK - 1, DAYS_PER_WEEK - 1 - daysBeforeEnd))


DayEventKind = Literal[
    "arrival", "departure", "raid", "contract", "supply", "hospital",
    "rest", "salon", "building", "wages", "report", "deadline",
]
EventTone = Literal["info", "success", "warning", "danger"]


@dataclass
class DayEvent:
    id: str
    kind: DayEventKind
    # Вкладка, в которой ведётся это направление.
    tab: GameTabId
    title: str
    tone: EventTone
    # День кампании (0-based), в который событие происходит.
    dayIndex: int
    detail: str | None = None


@dataclass
class CalendarDay:
    dayIndex: int
    date: CampaignDate
    events: list[DayEvent]


@dataclass
class DaySchedule:
    # Неделя, к которой относится расписание.
    week: int
    days: list[CalendarDay]
    # События, вынесенные за пределы текущей недели (открытые в понедельник).
    openEvents: list[DayEvent]


def _clamp_week_remaining(value: Any, floor: int = 0) -> int:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = 0.0
    if math.isnan(number):
        number = 0.0
    return max(floor, math.floor(number))


def _int_or(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def buildDaySchedule(
    state: dict[str, Any],
    week: int | None = None,
    horizonWeeks: int = 8,
) -> DaySchedule:
    """Раскладывает всё, что запланировано в кампании, по дням недели ``week``.

    Логика раскладки:
      - события со сроком «сейчас» (срок истёк) — на понедельник;
      - события, у которых осталось ``n`` недель, — на воскресенье недели
        ``week + n - 1``;
      - ремонты зданий идут по дням с сроком внутри недели.
    """
    week = max(1, math.floor(week if week is not None else _int_or(state.get("week"), 1)))
    horizonWeeks = max(0, math.floor(horizonWeeks))
    weekStart = firstDayIndexOfWeek(week)
    weekEnd = weekStart + DAYS_PER_WEEK - 1
    events: list[DayEvent] = []
    openEvents: list[DayEvent] = []
    currentWeek = max(1, _int_or(state.get("week"), 1))

    def dayForRemaining(weeksRemaining: Any, offsetInWeek: int = 0) -> int | None:
        dueWeek = currentWeek + _clamp_week_remaining(weeksRemaining) - 1
        if dueWeek < week:
            return None
        if dueWeek > week + horizonWeeks:
            return None
        base = firstDayIndexOfWeek(dueWeek) + _day_index_in_week(offsetInWeek)
        if dueWeek == week:
            # События наступившей недели раскладываем от понедельника.
            return min(
                weekEnd,
                firstDayIndexOfWeek(dueWeek)
                + _day_index_in_week(min(DAYS_PER_WEEK - 1, offsetInWeek)),
            )
        return base

    def push(event: dict[str, Any], dayIndex: int | None) -> None:
        if dayIndex is None:
            if not any(candidate.id == event["id"] for candidate in openEvents):
                openEvents.append(DayEvent(**event, dayIndex=weekEnd))
            return
        if any(candidate.id == event["id"] for candidate in events):
            return
        events.append(DayEvent(**event, dayIndex=dayIndex))

    # Событие, которое случится в понедельник наступившей недели (стык недель).
    immediateDay = weekStart

    # --- Караваны: прибытие и отбытие ---------------------------------------
    for index, caravan in enumerate(state.get("caravans") or []):
        status = caravan.get("status")
        if status != "traveling":
            if status in ("lost", "raided"):
                push(
                    {
                        "id": f"caravan:{caravan['id']}:loss",
                        "kind": "raid",
                        "tab": "caravans",
                        "tone": "danger",
                        "title": f"Караван «{caravan['name']}» потерян",
                        "detail": f"Направление: {caravan['destRegion']} · инвестиции {caravan['investment']}",
                    },
                    immediateDay,
                )
            continue
        remaining = _clamp_week_remaining(caravan.get("weeksRemaining"))
        if remaining <= 1:
            push(
                {
                    "id": f"caravan:{caravan['id']}:arrival",
                    "kind": "arrival",
                    "tab": "caravans",
                    "tone": "success",
                    "title": f"Прибытие каравана «{caravan['name']}»",
                    "detail": f"Из {caravan['originRegion']} в {caravan['destRegion']} · глава {caravan['leaderName']}",
                },
                weekEnd,
            )
        else:
            push(
                {
                    "id": f"caravan:{caravan['id']}:progress",
                    "kind": "departure",
                    "tab": "caravans",
                    "tone": "info",
                    "title": f"Караван «{caravan['name']}» в пути",
                    "detail": f"До {caravan['destRegion']} — {remaining} нед.",
                },
                dayForRemaining(remaining, index % 3),
            )

    # --- Захваты: отряд на маршруте ------------------------------------------
    for index, operation in enumerate(state.get("captureOperations") or []):
        if operation.get("status") != "outbound":
            continue
        remaining = _clamp_week_remaining(operation.get("weeksRemaining"))
        if remaining <= 0:
            push(
                {
                    "id": f"capture:{operation['id']}:snatch",
                    "kind": "raid",
                    "tab": "capture_ops",
                    "tone": "warning",
                    "title": f"Захват «{operation['codename']}»: выход на цель",
                    "detail": f"{operation['targetName']} · {operation['targetRegionName']} · шанс {operation['captureChance']}%",
                },
                weekEnd,
            )
        else:
            push(
                {
                    "id": f"capture:{operation['id']}:road",
                    "kind": "departure",
                    "tab": "capture_ops",
                    "tone": "info",
                    "title": f"Отряд «{operation['codename']}» на маршруте",
                    "detail": f"Цель: {operation['targetName']} · осталось {remaining} нед.",
                },
                dayForRemaining(remaining, index % 3),
            )

    # --- VIP-контракты -------------------------------------------------------
    for index, contract in enumerate(state.get("contracts") or []):
        if contract.get("status") != "active":
            continue
        remaining = _clamp_week_remaining(contract.get("weeksRemaining"))
        push(
            {
                "id": f"contract:{contract['id']}",
                "kind": "deadline" if remaining <= 1 else "contract",
                "tab": "contracts",
                "tone": "warning" if remaining <= 1 else "info",
                "title": f"{'Сдача' if remaining <= 1 else 'Работа'} по «{contract['title']}»",
                "detail": f"{contract['clientName']} · привлекательность от {contract['requiredAttractiveness']}",
            },
            weekEnd if remaining <= 1 else dayForRemaining(remaining, (index % 3) + 1),
        )

    # --- Заказы на пленных ---------------------------------------------------
    for index, contract in enumerate(state.get("slaveContracts") or []):
        if contract.get("status") != "active":
            continue
        remaining = _clamp_week_remaining(contract.get("weeksRemaining"))
        deadline = contract.get("deadlineWeek")
        deadline = deadline if isinstance(deadline, (int, float)) else None
        isDeadline = deadline <= week if deadline is not None else remaining <= 1
        push(
            {
                "id": f"slaveContract:{contract['id']}",
                "kind": "deadline" if isDeadline else "supply",
                "tab": "supply_contracts",
                "tone": "warning" if isDeadline else "info",
                "title": f"{'Срок заказа' if isDeadline else 'Заказ'}: {contract['buyerName']}",
                "detail": f"{contract['quantityDelivered']}/{contract['quantityWanted']} чел. · {contract['pricePerHead']} за голову",
            },
            weekEnd if isDeadline else dayForRemaining(remaining, (index % 3) + 1),
        )

    # --- Поставки из регионов ------------------------------------------------
    for index, contract in enumerate(state.get("tradeSupplyContracts") or []):
        if contract.get("status") != "active":
            continue
        remaining = _clamp_week_remaining(contract.get("weeksRemaining"))
        push(
            {
                "id": f"supply:{contract['id']}",
                "kind": "deadline" if remaining <= 1 else "supply",
                "tab": "supply_contracts",
                "tone": "warning" if remaining <= 1 else "info",
                "title": f"Выкуп из {contract['regionName']}",
                "detail": f"до {contract['weeklyQuantity']} чел./нед. · {contract['pricePerHead']} за голову · осталось {remaining} нед.",
            },
            weekEnd if remaining <= 1 else dayForRemaining(remaining, index % 3),
        )

    # --- Больница: выписки и роды -------------------------------------------
    patients = (state.get("hospital") or {}).get("patients") or []
    for index, patient in enumerate(patients):
        remaining = _clamp_week_remaining(patient.get("weeksRemaining"))
        isDischarge = remaining <= 1
        admission = patient.get("admission")
        detail = (
            "Роды и восстановление" if admission == "birth"
            else "Наблюдение" if admission == "observation"
            else "Лечение"
        )
        push(
            {
                "id": f"hospital:{patient['characterId']}:{patient['admittedWeek']}",
                "kind": "hospital",
                "tab": "hospital",
                "tone": "success" if isDischarge else "info",
                "title": (
                    f"Выписка: {patient['characterName']}" if isDischarge
                    else f"Палата: {patient['characterName']}"
                ),
                "detail": detail,
            },
            weekEnd if isDischarge else dayForRemaining(remaining, index % 2),
        )

    # --- Зона отдыха ---------------------------------------------------------
    placements = (state.get("restZone") or {}).get("placements") or []
    for index, placement in enumerate(placements):
        remaining = _clamp_week_remaining(placement.get("weeksRemaining"))
        isDone = remaining <= 1
        push(
            {
                "id": f"rest:{placement['id']}",
                "kind": "rest",
                "tab": "rest_zone",
                "tone": "success" if isDone else "info",
                "title": (
                    f"Возврат: {placement['characterName']}" if isDone
                    else f"Отдых: {placement['characterName']}"
                ),
                "detail": f"{placement['programName']} · осталось {remaining} нед.",
            },
            weekEnd if isDone else dayForRemaining(remaining, index % 2),
        )

    # --- Салон красоты -------------------------------------------------------
    treatments = (state.get("beautySalon") or {}).get("scheduledTreatments") or []
    for index, treatment in enumerate(treatments):
        if treatment.get("status") != "queued":
            continue
        targetWeek = max(1, math.floor(_int_or(treatment.get("nextRunWeek"), 1)))
        day = firstDayIndexOfWeek(targetWeek) + _day_index_in_week((index + 2) % 5)
        automatic = (
            f" · каждые {treatment['intervalWeeks']} нед." if treatment.get("isAutomatic") else ""
        )
        push(
            {
                "id": f"salon:{treatment['id']}",
                "kind": "salon",
                "tab": "salon",
                "tone": "info",
                "title": f"Салон: {treatment['treatmentName']}",
                "detail": f"{treatment['characterName']}{automatic}",
            },
            (
                weekStart if day < weekStart
                else None if day > weekEnd + DAYS_PER_WEEK * horizonWeeks
                else day
            ),
        )

    # --- Ремонты зданий ------------------------------------------------------
    for index, building in enumerate(state.get("auxiliaryBuildings") or []):
        weeks = _clamp_week_remaining(building.get("upgradeWeeksRemaining") or 0)
        if weeks <= 0:
            continue
        try:
            definition_name = get_building_definition(building["id"]).name
        except Exception:
            definition_name = building["id"]
        push(
            {
                "id": f"building:{building['id']}",
                "kind": "building",
                "tab": "buildings",
                "tone": "info",
                "title": f"Работы в здании «{definition_name}»",
                "detail": f"Осталось {weeks} нед. до уровня {building.get('upgradeTargetLevel') if building.get('upgradeTargetLevel') else '—'}",
            },
            weekEnd - 1 if weeks <= 1 else dayForRemaining(weeks, index % 4),
        )

    # --- Контракты сотрудников ----------------------------------------------
    expiring = [
        employee
        for employee in (state.get("employees") or [])
        if employee.get("status") == "active" and isinstance(employee.get("contractEndWeek"), (int, float))
    ]
    for index, employee in enumerate(expiring):
        endWeek = employee["contractEndWeek"]
        if endWeek < week or endWeek > week + horizonWeeks:
            continue
        push(
            {
                "id": f"employee:{employee['id']}:contract",
                "kind": "deadline",
                "tab": "staff",
                "tone": "warning",
                "title": f"Истекает контракт: {employee['name']}",
                "detail": f"{employee['specialty']} · мораль {employee['morale']}",
            },
            firstDayIndexOfWeek(endWeek) + _day_index_in_week((index + 1) % 5),
        )

    # --- Касса и расчётный день ---------------------------------------------
    push(
        {
            "id": "wages:weekly",
            "kind": "wages",
            "tab": "finances",
            "tone": "info",
            "title": "Расчётный день: зарплаты, содержание и кредит",
            "detail": f"Сотрудников: {len(state.get('employees') or [])}",
        },
        weekEnd,
    )
    report = state.get("lastWeeklyReport")
    if report and report.get("week", 0) >= week:
        push(
            {
                "id": f"report:{report['week']}",
                "kind": "report",
                "tab": "finances",
                "tone": "info",
                "title": f"Финансовый отчёт за неделю {report['week']}",
                "detail": f"Чистый доход {report['netIncome']} · касса {report['treasuryAfter']}",
            },
            weekStart,
        )

    days: list[CalendarDay] = []
    for i in range(DAYS_PER_WEEK):
        dayIndex = weekStart + i
        days.append(
            CalendarDay(
                dayIndex=dayIndex,
                date=campaignDateForDay(dayIndex),
                events=[event for event in events if event.dayIndex == dayIndex],
            )
        )
    return DaySchedule(week=week, days=days, openEvents=openEvents)


def daysForTab(schedule: DaySchedule, tab: GameTabId) -> list[CalendarDay]:
    """Все дни одной вкладки в пределах ленты недель."""
    out: list[CalendarDay] = []
    for day in schedule.days:
        filtered = [event for event in day.events if event.tab == tab]
        if filtered:
            out.append(CalendarDay(dayIndex=day.dayIndex, date=day.date, events=filtered))
    return out
