"""Pleasure house upgrades — port of ``src/pleasureHouseEngine.ts``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from emporium_core._js import js_round

PleasureHouseUpgradeId = Literal["bdsm_services", "fetish_services", "alcohol_service", "room_upgrades"]


@dataclass(frozen=True, slots=True)
class PleasureHouseUpgrade:
    id: PleasureHouseUpgradeId
    name: str
    tagline: str
    max_level: int
    costs: list[float]
    effect_descriptions: list[str]


PLEASURE_HOUSE_UPGRADES: dict[PleasureHouseUpgradeId, PleasureHouseUpgrade] = {
    "bdsm_services": PleasureHouseUpgrade(
        "bdsm_services", "БДСМ-услуги", "Оказание БДСМ-услуг клиентам дома удовольствия", 3,
        [0, 30000, 75000, 150000],
        [
            "Стандартный перечень услуг.",
            "Уровень 1: оборудованный БДСМ-кабинет, +15% дохода дома удовольствия.",
            "Уровень 2: тренировочная комната и подготовленный персонал, +30% дохода.",
            "Уровень 3: полная БДСМ-программа для VIP-клиентов, +45% дохода.",
        ],
    ),
    "fetish_services": PleasureHouseUpgrade(
        "fetish_services", "Фетиш-услуги", "Премиальные фетиш-услуги по запросу", 3,
        [0, 25000, 60000, 120000],
        [
            "Стандартный перечень услуг.",
            "Уровень 1: фетиш-каталог и реквизит, +10% дохода дома удовольствия.",
            "Уровень 2: персональные фетиш-сессии, +20% дохода.",
            "Уровень 3: эксклюзивные фетиш-вечера для постоянцев, +30% дохода.",
        ],
    ),
    "alcohol_service": PleasureHouseUpgrade(
        "alcohol_service", "Алкоголь", "Расширенная барная карта и запасы алкоголя", 3,
        [0, 15000, 40000, 80000],
        [
            "Базовое барное обслуживание.",
            "Уровень 1: больше алкоголя в зале, +8% дохода, +2 усталости за смену.",
            "Уровень 2: барная карта премиум-класса, +16% дохода, +4 усталости за смену.",
            "Уровень 3: круглосуточное барное обслуживание, +24% дохода, +6 усталости за смену.",
        ],
    ),
    "room_upgrades": PleasureHouseUpgrade(
        "room_upgrades", "Улучшение комнат", "Комфорт и обстановка номеров дома удовольствия", 3,
        [0, 20000, 50000, 100000],
        [
            "Стандартные номера.",
            "Уровень 1: обновлённая обстановка, -10% накопления усталости.",
            "Уровень 2: люксовые номера и зоны восстановления, -20% усталости.",
            "Уровень 3: персональные апартаменты для каждого работника, -30% усталости.",
        ],
    ),
}

PLEASURE_HOUSE_UPGRADE_IDS: list[PleasureHouseUpgradeId] = list(PLEASURE_HOUSE_UPGRADES.keys())


def pleasure_house_revenue_multiplier(upgrades: dict[PleasureHouseUpgradeId, int]) -> float:
    return (
        1
        + 0.15 * upgrades.get("bdsm_services", 0)
        + 0.10 * upgrades.get("fetish_services", 0)
        + 0.08 * upgrades.get("alcohol_service", 0)
    )


def pleasure_house_exhaustion_bump(upgrades: dict[PleasureHouseUpgradeId, int], base_bump: float) -> int:
    room_reduction = 0.10 * upgrades.get("room_upgrades", 0)
    alcohol_penalty = 2 * upgrades.get("alcohol_service", 0)
    return max(1, js_round(base_bump * (1 - room_reduction))) + alcohol_penalty