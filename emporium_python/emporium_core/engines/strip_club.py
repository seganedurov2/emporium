"""Strip club upgrades — port of ``src/stripClubEngine.ts``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from emporium_core._js import js_round

StripClubUpgradeId = Literal[
    "client_capacity", "dancer_capacity", "vip_zones", "food_alcohol", "interior_music"
]


@dataclass(frozen=True, slots=True)
class StripClubUpgrade:
    id: StripClubUpgradeId
    name: str
    tagline: str
    max_level: int
    costs: list[float]
    effect_descriptions: list[str]


STRIP_CLUB_UPGRADES: dict[StripClubUpgradeId, StripClubUpgrade] = {
    "client_capacity": StripClubUpgrade(
        "client_capacity", "Места для клиентов и персонала", "Вместимость зала и штат обслуживающего персонала", 3,
        [0, 20000, 50000, 100000],
        [
            "Стандартная вместимость зала.",
            "Уровень 1: расширенный зал и барная стойка, +10% дохода стрип-клуба.",
            "Уровень 2: второй этаж и VIP-обслуживание, +20% дохода.",
            "Уровень 3: грандиозный зал на всех гостей, +30% дохода.",
        ],
    ),
    "dancer_capacity": StripClubUpgrade(
        "dancer_capacity", "Места для танцовщиц", "Сцена, раздевалки и гримёрки для танцовщиц", 3,
        [0, 25000, 60000, 120000],
        [
            "Одна сцена и общая гримёрка.",
            "Уровень 1: вторая сцена и отдельные кабинки, +12% дохода стрип-клуба.",
            "Уровень 2: зал танцевальных номеров и приватные кабинеты, +24% дохода.",
            "Уровень 3: три сцены и люксовые гримёрки, +36% дохода.",
        ],
    ),
    "vip_zones": StripClubUpgrade(
        "vip_zones", "Улучшение VIP-зон", "Приватные ложи и обслуживание постоянных клиентов", 3,
        [0, 30000, 75000, 150000],
        [
            "Стандартный зал без выделенных зон.",
            "Уровень 1: оборудованные VIP-ложи, +15% дохода стрип-клуба.",
            "Уровень 2: приватные салоны с баром, +30% дохода.",
            "Уровень 3: элитные апартаменты для постоянцев, +45% дохода.",
        ],
    ),
    "food_alcohol": StripClubUpgrade(
        "food_alcohol", "Еда и алкоголь", "Кухня и барная карта стрип-клуба", 3,
        [0, 15000, 40000, 80000],
        [
            "Базовое барное обслуживание.",
            "Уровень 1: расширенное меню и закуски, +8% дохода, +2 усталости за смену.",
            "Уровень 2: кухня премиум-класса и импортный алкоголь, +16% дохода, +4 усталости.",
            "Уровень 3: круглосуточное обслуживание номеров, +24% дохода, +6 усталости.",
        ],
    ),
    "interior_music": StripClubUpgrade(
        "interior_music", "Интерьер и музыка", "Атмосфера зала, свет и звук", 3,
        [0, 18000, 45000, 90000],
        [
            "Стандартный интерьер и фоновая музыка.",
            "Уровень 1: дизайнерский интерьер и диджей-пульт, -10% накопления усталости.",
            "Уровень 2: световые шоу и живое звучание, -20% усталости.",
            "Уровень 3: иммерсивная сцена с оркестровой ямой, -30% усталости.",
        ],
    ),
}

STRIP_CLUB_UPGRADE_IDS: list[StripClubUpgradeId] = list(STRIP_CLUB_UPGRADES.keys())


def strip_club_revenue_multiplier(upgrades: dict[StripClubUpgradeId, int]) -> float:
    return (
        1
        + 0.10 * upgrades.get("client_capacity", 0)
        + 0.12 * upgrades.get("dancer_capacity", 0)
        + 0.15 * upgrades.get("vip_zones", 0)
        + 0.08 * upgrades.get("food_alcohol", 0)
    )


def strip_club_exhaustion_bump(upgrades: dict[StripClubUpgradeId, int], base_bump: float) -> int:
    interior_reduction = 0.10 * upgrades.get("interior_music", 0)
    alcohol_penalty = 2 * upgrades.get("food_alcohol", 0)
    return max(1, js_round(base_bump * (1 - interior_reduction))) + alcohol_penalty