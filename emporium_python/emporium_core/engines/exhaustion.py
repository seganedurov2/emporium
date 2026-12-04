"""Exhaustion / weekly health wear — port of ``src/exhaustionEngine.ts``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

VenueId = Literal["pleasure_house", "strip_club", "beauty_salon"]


def weekly_health_wear(venue: str, exhaustion: float) -> int:
    """Health points a week of duty costs an operative (negative heals)."""
    clamped = max(0, min(100, exhaustion))
    if venue == "unassigned":
        return -min(2, int(clamped // 25))
    shift_cost = 2 if venue and venue != "trade" else 1
    fatigue_cost = int(clamped // 25)
    return shift_cost + fatigue_cost


@dataclass(frozen=True, slots=True)
class ExhaustionUpgrade:
    venue_id: VenueId
    venue_name: str
    level: int
    max_level: int
    costs: list[float]
    effect_descriptions: list[str]


EXHAUSTION_UPGRADES: dict[VenueId, ExhaustionUpgrade] = {
    "pleasure_house": ExhaustionUpgrade(
        "pleasure_house", "Дом удовольствия", 0, 3,
        [0, 20000, 50000, 100000],
        [
            "Стандартное восстановление усталости.",
            "Уровень 1: -15% к накоплению усталости персонала.",
            "Уровень 2: -30% усталости и +15% к восстановлению за смену.",
            "Уровень 3: полный иммунитет к усталости и автоматические смены оздоровления.",
        ],
    ),
    "strip_club": ExhaustionUpgrade(
        "strip_club", "Стрип-клуб", 0, 3,
        [0, 25000, 60000, 120000],
        [
            "Стандартное восстановление усталости.",
            "Уровень 1: -15% к накоплению усталости танцовщиц.",
            "Уровень 2: -30% усталости и VIP-зона отдыха для гостей.",
            "Уровень 3: полноценная зона отдыха за сценой и нулевое выгорание.",
        ],
    ),
    "beauty_salon": ExhaustionUpgrade(
        "beauty_salon", "Салон красоты", 0, 15000,
        [0, 15000, 40000, 90000],
        [
            "Стандартное управление временем персонала и клиентов.",
            "Уровень 1: оптимизированное расписание (-10% времени на процедуру).",
            "Уровень 2: улучшенная эргономика (-25% времени и расходников).",
            "Уровень 3: мастерское управление спа-комплексом (нулевые затраты времени персонала).",
        ],
    ),
}