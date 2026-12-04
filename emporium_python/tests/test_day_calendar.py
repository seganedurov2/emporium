"""Parity tests for ``emporium_core.calendar.day_calendar`` — mirrors
``src/dayCalendar.test.ts``."""
from __future__ import annotations

from emporium_core.calendar import day_calendar as dc


def test_starts_the_campaign_on_1_january_2026() -> None:
    first = dc.campaignDateForDay(0)
    assert dc.CALENDAR_START_YEAR == 2026
    # 1 января 2026 — четверг (3 при счёте с понедельника).
    assert (first.year, first.month, first.day, first.weekday) == (2026, 0, 1, 3)
    assert dc.formatCampaignDate(first) == "1 января 2026"


def test_maps_weeks_to_seven_day_blocks() -> None:
    assert dc.campaignWeekForDay(0) == 1
    assert dc.campaignWeekForDay(6) == 1
    assert dc.campaignWeekForDay(7) == 2
    assert dc.firstDayIndexOfWeek(12) == 11 * dc.DAYS_PER_WEEK
    assert dc.campaignWeekForDay(dc.firstDayIndexOfWeek(12)) == 12


def test_round_trips_dates_and_week_numbers() -> None:
    assert dc.dayIndexForDate(2026, 0, 1) == 0
    assert dc.dayIndexForDate(2027, 0, 1) == 365
    assert dc.campaignWeekForDate(2026, 0, 1) == 1
    d365 = dc.campaignDateForDay(365)
    assert (d365.year, d365.month, d365.day) == (2027, 0, 1)


def test_month_grid_monday_first() -> None:
    cells = dc.monthGrid(2026, 0)
    assert len(cells) % dc.DAYS_PER_WEEK == 0
    assert cells[0] is None  # 1 января 2026 — четверг
    assert sum(1 for c in cells if c is not None) == 31


def test_format_helpers() -> None:
    d = dc.campaignDateForDay(0)
    assert dc.formatIsoDate(d) == "2026-01-01"
    assert dc.formatShortDate(d) == "01.01.2026"
    assert dc.formatDayHeading(d) == "Чт, 1 января"
    assert dc.formatMonthHeading(2026, 0) == "янв 2026"
    assert dc.WEEKDAY_SHORT == ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


def _campaign(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "week": 12,
        "caravans": [
            {
                "id": "caravan_1",
                "name": "Экспресс «Шёлк и специи»",
                "originRegion": "Западная Европа и Скандинавия",
                "destRegion": "Восточная Азия",
                "leaderName": "Елена Вэнс",
                "investment": 20000,
                "weeksTotal": 3,
                "weeksRemaining": 1,
                "status": "traveling",
                "raidsTriggered": 0,
                "dispatchedWeek": 12,
            }
        ],
        "captureOperations": [],
        "contracts": [],
        "slaveContracts": [],
        "tradeSupplyContracts": [],
        "hospital": {"patients": []},
        "restZone": {"placements": []},
        "beautySalon": {"scheduledTreatments": []},
        "auxiliaryBuildings": [],
        "employees": [],
        "lastWeeklyReport": None,
    }
    base.update(over)
    return base


def test_places_caravan_arrival_on_last_day_of_due_week() -> None:
    schedule = dc.buildDaySchedule(_campaign(), week=12)
    assert len(schedule.days) == dc.DAYS_PER_WEEK
    caravan_events = [
        e for day in schedule.days for e in day.events if e.id.startswith("caravan:")
    ]
    assert caravan_events
    assert all(e.tab == "caravans" for e in caravan_events)
    arrival = next(e for e in caravan_events if e.id.endswith(":arrival"))
    # weeksRemaining 1 -> arrival at weekEnd
    assert arrival.dayIndex == dc.firstDayIndexOfWeek(12) + dc.DAYS_PER_WEEK - 1


def test_every_day_has_date_inside_that_week() -> None:
    schedule = dc.buildDaySchedule(_campaign(week=20), week=20)
    for day in schedule.days:
        assert dc.campaignWeekForDay(day.dayIndex) == 20
        assert day.date.dayIndex == day.dayIndex


def test_lost_caravan_shows_on_immediate_day() -> None:
    schedule = dc.buildDaySchedule(
        _campaign(
            caravans=[
                {
                    "id": "caravan_2", "name": "Гиблый", "originRegion": "А",
                    "destRegion": "Б", "leaderName": "L", "investment": 1,
                    "weeksTotal": 3, "weeksRemaining": 0,
                    "status": "lost", "raidsTriggered": 1, "dispatchedWeek": 10,
                }
            ]
        ),
        week=12,
    )
    assert any(e.kind == "raid" for e in schedule.days[0].events)


def test_capture_ops_and_contracts() -> None:
    schedule = dc.buildDaySchedule(
        _campaign(
            captureOperations=[
                {
                    "id": "op1", "codename": "Ночной жук", "targetName": "X",
                    "targetRegionName": "Регион", "captureChance": 40,
                    "weeksRemaining": 0, "status": "outbound",
                }
            ],
            contracts=[
                {
                    "id": "c1", "title": "VIP", "clientName": "Клиент",
                    "requiredAttractiveness": 50, "weeksRemaining": 0,
                    "status": "active",
                }
            ],
        ),
        week=12,
    )
    assert any(e.tab == "capture_ops" for e in schedule.days[-1].events)
    deadline = next(
        e for day in schedule.days for e in day.events if e.id == "contract:c1"
    )
    assert deadline.kind == "deadline" and deadline.tab == "contracts"


def test_wages_every_week() -> None:
    schedule = dc.buildDaySchedule(_campaign(), week=12)
    wages = [e for day in schedule.days for e in day.events if e.id == "wages:weekly"]
    assert len(wages) == 1
    assert wages[0].tab == "finances"
    assert wages[0].detail == "Сотрудников: 0"


def test_days_for_tab() -> None:
    schedule = dc.buildDaySchedule(_campaign(), week=12)
    caravans = dc.daysForTab(schedule, "caravans")
    assert caravans and all(e.tab == "caravans" for day in caravans for e in day.events)
    assert dc.daysForTab(schedule, "race") == []
