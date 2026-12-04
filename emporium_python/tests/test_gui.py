"""GUI tests — the window is built and rendered, but never shown.

Tk needs a display; where there is none the window tests skip. The pure parts
(day advance, demo state, money font pick) are tested unconditionally.

The GUI mirrors the web app: sidebar with all 37 tabs, a top bar with the
campaign week and "Следующий день", a seven-day week strip and the tab panel.
"""
from __future__ import annotations

import pytest

from emporium_core import gui
from emporium_core.calendar.day_calendar_tabs import GameTabId


# ---------------------------------------------------------------- pure helpers


def test_navigation_covers_every_game_tab() -> None:
    from typing import get_args

    listed = [tab_id for _group, items in gui.NAV_GROUPS for tab_id, _title, _icon in items]
    assert len(listed) == len(set(listed)), "duplicate tab in navigation"
    assert set(listed) == set(get_args(GameTabId))


def test_every_nav_tab_has_a_title_and_a_hint() -> None:
    for tab_id in gui.TAB_TITLES:
        assert gui.TAB_TITLES[tab_id].strip()
        assert gui.TAB_HINTS.get(tab_id, "").strip(), f"{tab_id} has no subtitle"


def test_advance_day_stays_inside_the_week_then_rolls_over() -> None:
    campaign = gui.Campaign(week=12, day=0, funds=1000.0, reputation=50.0)
    for expected_day in range(1, 7):
        gui.advance_day(campaign)
        assert campaign.day == expected_day
        assert campaign.week == 12
    gui.advance_day(campaign)  # Sunday -> next Monday
    assert campaign.week == 13
    assert campaign.day == 0
    assert campaign.funds > 1000.0
    assert campaign.log, "the week tick must be journalled"


def test_campaign_day_index_follows_the_week() -> None:
    campaign = gui.Campaign(week=1, day=0)
    assert campaign.day_index == 0
    campaign = gui.Campaign(week=3, day=4)
    assert campaign.day_index == 14 + 4


def test_demo_state_has_something_scheduled_every_week() -> None:
    from emporium_core.calendar.day_calendar import buildDaySchedule

    for week in (1, 12, 40, 100):
        schedule = buildDaySchedule(gui._demo_state(gui.Campaign(week=week)), week=week)
        assert len(schedule.days) == 7
        assert any(day.events for day in schedule.days), f"week {week} is empty"


def test_demo_state_always_schedules_the_payroll_day() -> None:
    from emporium_core.calendar.day_calendar import buildDaySchedule

    schedule = buildDaySchedule(gui._demo_state(gui.Campaign(week=7)), week=7)
    ids = [event.id for day in schedule.days for event in day.events]
    assert "wages:weekly" in ids


def test_script_snapshot_reflects_the_campaign() -> None:
    campaign = gui.Campaign(week=45, funds=500_000.0, reputation=64.0, employees=7, venues=3, deals=20)
    snapshot = gui._script_snapshot(campaign)
    assert snapshot.week == 45
    assert snapshot.funds == 500_000.0
    assert snapshot.employees == 7


def test_money_font_is_a_triple() -> None:
    family, size, weight = gui.money_font()
    assert isinstance(family, str) and family
    assert size == 12 and weight == "bold"


# ---------------------------------------------------------------- window


@pytest.fixture()
def app():
    try:
        window = gui.EmporiumApp()
    except Exception as exc:  # pragma: no cover - no display
        pytest.skip(f"Tk window is unavailable: {exc}")
    window.withdraw()
    try:
        yield window
    finally:
        window.destroy()


def test_window_builds_the_site_layout(app) -> None:
    assert app.title() == "Emporium — Python Core"
    assert len(app._nav_rows) == 37
    assert app.active_tab == "dashboard"
    assert app.title_label.cget("text") == "Командный центр"
    assert "Неделя" in app.week_label.cget("text")


def test_every_nav_row_can_be_selected(app) -> None:
    for tab_id in gui.TAB_TITLES:
        app.select_tab(tab_id)
        app.update_idletasks()
        assert app.active_tab == tab_id
        assert app.title_label.cget("text") == gui.TAB_TITLES[tab_id]


def test_render_fills_the_week_strip(app) -> None:
    app.update_idletasks()
    app._render_calendar()
    app.update_idletasks()
    cards = app.days_row.winfo_children()
    assert len(cards) == 7


def test_next_day_advances_the_campaign_and_redraws(app) -> None:
    week, day = app.campaign.week, app.campaign.day
    app.on_next_day()
    app.update_idletasks()
    assert (app.campaign.week, app.campaign.day) != (week, day)
    assert app.week_label.cget("text") == f"Неделя {app.campaign.week}"


def test_panels_render_without_errors(app) -> None:
    for tab_id in ("dashboard", "finances", "meta", "bondage_arena", "wasteland", "caravans", "hospital"):
        app.select_tab(tab_id)
        app.update_idletasks()
        assert app.panel_inner.winfo_children(), f"{tab_id} panel is empty"


def test_random_seed_changes_the_campaign_seed(app) -> None:
    before = app.campaign.seed
    app.on_random_seed()
    assert app.campaign.seed != before
    assert str(app.campaign.seed) in app.seed_label.cget("text")
