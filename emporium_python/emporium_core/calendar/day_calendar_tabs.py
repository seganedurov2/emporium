"""Вкладки, к которым привязаны события дневного календаря — port of
``src/dayCalendarTabs.ts``.

Отдельный модуль без зависимостей, чтобы ``day_calendar.py`` не тянул за собой
``appNavigation.ts`` (а вместе с ним — иконки и React-компоненты).
"""
from __future__ import annotations

from typing import Literal, TypeAlias

GameTabId: TypeAlias = Literal[
    "dashboard",
    "market",
    "global_market",
    "region_profiles",
    "roster",
    "caravans",
    "race",
    "capture_ops",
    "security_service",
    "bdsm_room",
    "hospital",
    "rest_zone",
    "salon",
    "buildings",
    "facilities_staff",
    "staff",
    "hiring",
    "slave_market",
    "supply_contracts",
    "contracts",
    "auction_house",
    "decrees",
    "board",
    "finances",
    "regions",
    "pleasure_house_prisoners",
    "trait_chats",
    "strip_club",
    "school_kindergarten",
    "school",
    "correction_center",
    "self_development",
    "meta",
    "wasteland",
    "bondage_arena",
    "arena_career",
    "arena_management",
    "training_grounds",
    "arena_spectator",
]
