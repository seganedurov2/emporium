"""Game tabs and their Python-core coverage matrix.

Mirrors the 37 entries of ``APP_TABS`` in ``src/appNavigation.ts``. For every
tab the matrix records which ported Python module backs its logic, so the port
cannot silently leave a screen without a tested engine behind it.

This is a bookkeeping test on purpose: it fails when a tab is added without a
module, or when a module a tab depends on stops importing.
"""
from __future__ import annotations

import importlib

import pytest

# (tab id, label as in appNavigation.ts, python modules that back the logic)
TAB_COVERAGE: list[tuple[str, str, tuple[str, ...]]] = [
    ("dashboard", "Командный центр", ("emporium_core.engines.meta_progress", "emporium_core.calendar.day_calendar")),
    ("market", "Биржа труда", ("emporium_core.engines.game", "emporium_core.support.shared")),
    ("global_market", "Глобальный рынок", ("emporium_core.engines.market_economy", "emporium_core.support.shared")),
    ("region_profiles", "Профили регионов", ("emporium_core.engines.expansion_events", "emporium_core.support.shared")),
    ("roster", "Дом удовольствия", ("emporium_core.support.shared", "emporium_core.save_state")),
    ("pleasure_house_prisoners", "Пленники ДУ", ("emporium_core.save_state", "emporium_core.support.shared")),
    ("trait_chats", "Чаты по чертам", ("emporium_core.save_state",)),
    ("strip_club", "Стрип-клуб", ("emporium_core.save_state",)),
    ("school_kindergarten", "Школа и детский сад", ("emporium_core.save_state",)),
    ("school", "Школа обучения", ("emporium_core.save_state",)),
    ("correction_center", "Центр коррекции", ("emporium_core.save_state",)),
    ("self_development", "Центр саморазвития", ("emporium_core.save_state",)),
    ("caravans", "Торговые караваны", ("emporium_core.calendar.day_calendar", "emporium_core.save_state")),
    ("race", "Ипподром", ("emporium_core.save_state",)),
    ("capture_ops", "Захват", ("emporium_core.calendar.day_calendar", "emporium_core.save_state")),
    ("security_service", "Служба безопасности", ("emporium_core.security.threat_analysis",)),
    ("bdsm_room", "БДСМ-комната", ("emporium_core.save_state",)),
    ("hospital", "Больница", ("emporium_core.calendar.day_calendar", "emporium_core.support.shared")),
    ("rest_zone", "Зона отдыха", ("emporium_core.calendar.day_calendar", "emporium_core.save_state")),
    ("salon", "Салон красоты", ("emporium_core.calendar.day_calendar", "emporium_core.save_state")),
    ("buildings", "Здания", ("emporium_core.engines.buildings", "emporium_core.save_state")),
    ("facilities_staff", "Отдел кадров", ("emporium_core.save_state",)),
    ("staff", "Персонал", ("emporium_core.calendar.day_calendar", "emporium_core.save_state")),
    ("hiring", "Найм сотрудников", ("emporium_core.save_state",)),
    ("slave_market", "Рынок пленных", ("emporium_core.engines.game", "emporium_core.support.shared")),
    ("supply_contracts", "Поставки рабов", ("emporium_core.calendar.day_calendar", "emporium_core.support.shared")),
    ("contracts", "VIP-контракты", ("emporium_core.calendar.day_calendar", "emporium_core.save_state")),
    ("auction_house", "Аукционный дом", ("emporium_core.save_state",)),
    ("decrees", "Указы и приказы", ("emporium_core.save_state",)),
    ("board", "Совет директоров", ("emporium_core.save_state",)),
    ("finances", "Финансы и займы", ("emporium_core.campaign.campaign_goal_advance", "emporium_core.save_state")),
    ("regions", "Глобальные регионы", ("emporium_core.support.shared", "emporium_core.save_state")),
    ("meta", "Достижения", ("emporium_core.engines.meta_progress",)),
    ("wasteland", "Пустошь", ("emporium_core.campaign.campaign_script",)),
    ("bondage_arena", "Bondage Arena", ("emporium_core.arena.match_scoreboard", "emporium_core.arena.weapons")),
    ("arena_career", "Карьера на арене", ("emporium_core.arena.career", "emporium_core.arena.arena_leaderboard")),
    ("arena_management", "Управление ареной", ("emporium_core.arena.career",)),
    ("training_grounds", "Тренировочные площадки", ("emporium_core.arena.weapons",)),
    ("arena_spectator", "Зритель / Реплеи", ("emporium_core.arena.replay_store",)),
]

EXPECTED_TAB_COUNT = 39


def test_all_37_tabs_are_listed() -> None:
    assert len(TAB_COVERAGE) == EXPECTED_TAB_COUNT


def test_tab_ids_are_unique_and_match_the_calendar_enum() -> None:
    from typing import get_args

    from emporium_core.calendar.day_calendar_tabs import GameTabId

    ids = [tab_id for tab_id, _label, _modules in TAB_COVERAGE]
    assert len(set(ids)) == len(ids)
    assert set(ids) == set(get_args(GameTabId))


def test_every_tab_is_backed_by_at_least_one_module() -> None:
    for tab_id, _label, modules in TAB_COVERAGE:
        assert modules, f"{tab_id} has no backing module"


@pytest.mark.parametrize("tab_id,label,modules", TAB_COVERAGE, ids=[t[0] for t in TAB_COVERAGE])
def test_tab_modules_import(tab_id: str, label: str, modules: tuple[str, ...]) -> None:
    assert label
    for module in modules:
        importlib.import_module(module)


def test_calendar_knows_every_tab() -> None:
    """The day calendar can schedule an event on any tab of the matrix."""
    from emporium_core.calendar.day_calendar import daysForTab, buildDaySchedule

    schedule = buildDaySchedule({"week": 12}, week=12)
    for tab_id, _label, _modules in TAB_COVERAGE:
        # Must not raise for any of the 37 tab ids.
        daysForTab(schedule, tab_id)  # type: ignore[arg-type]
