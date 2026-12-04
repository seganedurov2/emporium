"""Navigation table of the desktop shell — the web client's ``appNavigation.ts``.

The web build is the reference for the product: its sidebar lists **37** tabs in
eight groups, and every one of them is backed by a ported engine here. This module
is the single Python copy of that table; the shell (``ui/app.py``) and the tests
(``tests/test_navigation.py``) read it instead of keeping their own list.

Changing a tab means changing ``WEB_TABS`` — the old Flask-era ids are mapped onto
the web ids through ``LEGACY_ALIASES`` so older links and tests keep working.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class NavTab:
    """One sidebar entry: the web id, its group, label and icon."""

    id: str
    title: str
    icon: str
    group: str


# (group, ((id, title, icon), ...)) — same order and ids as `APP_TABS` in
# `E:\emporium\app\src\appNavigation.ts`.
NAVIGATION: tuple[tuple[str, tuple[tuple[str, str, str], ...]], ...] = (
    (
        "ОСНОВНОЕ",
        (
            ("dashboard", "Командный центр", "dashboard"),
            ("market", "Биржа труда", "market"),
            ("global_market", "Глобальный рынок", "market"),
            ("region_profiles", "Профили регионов", "regions"),
        ),
    ),
    (
        "ЗАВЕДЕНИЯ",
        (
            ("roster", "Дом удовольствий", "venue"),
            ("pleasure_house_prisoners", "Пленники ДУ", "venue"),
            ("trait_chats", "Чаты по чертам", "staff"),
            ("strip_club", "Стрип-клуб", "venue"),
            ("salon", "Салон красоты", "venue"),
        ),
    ),
    (
        "ПЕРСОНАЛ",
        (
            ("facilities_staff", "Отдел кадров", "staff"),
            ("staff", "Сотрудники", "staff"),
            ("hiring", "Найм сотрудников", "pool"),
            ("school", "Школа обучения", "school"),
            ("school_kindergarten", "Школа и детский сад", "school"),
            ("correction_center", "Центр коррекции", "correction"),
            ("self_development", "Центр саморазвития", "development"),
        ),
    ),
    (
        "ЭКОНОМИКА",
        (
            ("finances", "Финансы и займы", "finance"),
            ("regions", "Глобальные регионы", "regions"),
            ("buildings", "Здания", "buildings"),
            ("auction_house", "Аукционный дом", "auction"),
            ("decrees", "Указы и приказы", "policies"),
            ("board", "Совет директоров", "board"),
        ),
    ),
    (
        "ТОРГОВЛЯ",
        (
            ("slave_market", "Рынок пленных", "slaves"),
            ("supply_contracts", "Поставки пленных", "supply"),
            ("contracts", "VIP-контракты", "contracts"),
            ("caravans", "Торговые караваны", "caravans"),
            ("capture_ops", "Захват", "capture"),
        ),
    ),
    (
        "СЕРВИС",
        (
            ("hospital", "Больница", "hospital"),
            ("rest_zone", "Зона отдыха", "rest"),
            ("security_service", "Служба безопасности", "security"),
            ("bdsm_room", "БДСМ-комната", "room"),
        ),
    ),
    (
        "РАЗВИТИЕ",
        (
            ("race", "Ипподром", "race"),
            ("wasteland", "Пустошь", "wasteland"),
            ("meta", "Достижения", "achievements"),
            ("bondage_arena", "Bondage Arena", "arena"),
            ("arena_career", "Карьера на арене", "arena"),
            ("arena_management", "Управление ареной", "arena"),
            ("training_grounds", "Тренировочные площадки", "training"),
            ("arena_spectator", "Зритель / Реплеи", "spectator"),
        ),
    ),
)

WEB_TABS: tuple[NavTab, ...] = tuple(
    NavTab(tab_id, title, icon, group)
    for group, tabs in NAVIGATION
    for tab_id, title, icon in tabs
)

TAB_TITLES: dict[str, str] = {tab.id: tab.title for tab in WEB_TABS}
TAB_ICONS: dict[str, str] = {tab.id: tab.icon for tab in WEB_TABS}
TAB_GROUP: dict[str, str] = {tab.id: tab.group for tab in WEB_TABS}
GROUP_LABELS: tuple[str, ...] = tuple(group for group, _ in NAVIGATION)

# The web `APP_TABS` has 37 game screens; saving and settings are shell pages, not
# game tabs, and `log`/`help` are kept for the desktop only.
EXTRA_TABS: tuple[NavTab, ...] = (
    NavTab("saves", "Сохранения", "saves", "СИСТЕМА"),
    NavTab("settings", "Настройки", "settings", "СИСТЕМА"),
    NavTab("log", "Журнал", "log", "СИСТЕМА"),
    NavTab("help", "Справка", "help", "СИСТЕМА"),
)

# Flask-era ids -> web ids. Kept so old tests, deep links and saved `activeTab`
# values keep resolving to the same screen.
LEGACY_ALIASES: dict[str, str] = {
    "venue_pleasure_house": "roster",
    "venue_strip_club": "strip_club",
    "venue_beauty_salon": "salon",
    "auction": "auction_house",
    "supply": "supply_contracts",
    "security": "security_service",
    "pool": "market",
    "achievements": "meta",
    "warehouse": "buildings",
    "materials_store": "buildings",
    "policy": "decrees",
    "arena": "bondage_arena",
    "calendar": "dashboard",
}


def resolve(tab_id: str) -> str:
    """The web id for ``tab_id`` (which may be a retired Flask-era name)."""
    return LEGACY_ALIASES.get(tab_id, tab_id)


def is_known(tab_id: str) -> bool:
    resolved = resolve(tab_id)
    return resolved in TAB_TITLES or resolved in {tab.id for tab in EXTRA_TABS}


__all__ = [
    "EXTRA_TABS",
    "GROUP_LABELS",
    "LEGACY_ALIASES",
    "NAVIGATION",
    "TAB_GROUP",
    "TAB_ICONS",
    "TAB_TITLES",
    "WEB_TABS",
    "NavTab",
    "is_known",
    "resolve",
]
