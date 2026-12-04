"""Building materials: catalog, store purchases, warehouse stock and building requirements.

The store (``Магазин стройматериалов``) sells construction goods; whatever you buy
goes to the syndicate warehouse (``Склад``). Building anything that is not one of
the flagship venues (pleasure house, beauty salon, strip club) needs the goods
from the warehouse: an empty warehouse blocks new construction, while upgrades of
already standing buildings still work.
"""

from __future__ import annotations

from dataclasses import dataclass

from emporium_core.engines.buildings import BUILDING_DEFINITIONS

# Venues that are always available and never consume construction goods.
EXEMPT_CONSTRUCTION_IDS: frozenset[str] = frozenset({"pleasure_house", "beauty_salon", "strip_club"})


@dataclass(frozen=True, slots=True)
class MaterialGood:
    id: str
    name: str
    category: str
    price: float
    unit: str
    description: str


MATERIAL_CATALOG: list[MaterialGood] = [
    MaterialGood("cement", "Цемент", "Основание", 420, "мешок", "Портландцемент М500 для фундамента, стяжек и кладки."),
    MaterialGood("brick", "Кирпич", "Основание", 18, "шт", "Керамический полнотелый кирпич для несущих стен."),
    MaterialGood("sand", "Песок", "Основание", 1_100, "т", "Просеянный песок для бетона и засыпки."),
    MaterialGood("gravel", "Щебень", "Основание", 1_450, "т", "Щебень фракции 5–20 мм для фундамента."),
    MaterialGood("concrete", "Бетон", "Основание", 5_200, "м³", "Товарный бетон B22,5 с доставкой на объект."),
    MaterialGood("rebar", "Арматура", "Основание", 62, "пог. м", "Рифлёная арматура A500C для каркаса."),
    MaterialGood("timber", "Пиломатериалы", "Каркас", 12_800, "м³", "Брус и доска обрезная, камерная сушка."),
    MaterialGood("plywood", "Фанера", "Каркас", 1_250, "лист", "Берёзовая фанера ФК 12 мм для опалубки и обшивки."),
    MaterialGood("steel", "Металлопрокат", "Каркас", 78, "пог. м", "Профильная труба и уголок для перекрытий."),
    MaterialGood("roofing", "Кровельные материалы", "Каркас", 26_500, "компл.", "Металлочерепица, мастика и доборные элементы."),
    MaterialGood("insulation", "Изоляция", "Каркас", 2_900, "рулон", "Минеральная вата и пароизоляция для стен и кровли."),
    MaterialGood("windows", "Оконные блоки", "Отделка", 9_400, "шт", "Стеклопакеты ПВХ с монтажными креплениями."),
    MaterialGood("doors", "Двери", "Отделка", 7_600, "шт", "Стальные и межкомнатные дверные блоки."),
    MaterialGood("drywall", "Гипсокартон", "Отделка", 640, "лист", "ГКЛ 12,5 мм для перегородок и потолков."),
    MaterialGood("finishing", "Отделочные материалы", "Отделка", 14_200, "компл.", "Штукатурка, шпаклёвка, грунтовка и краска."),
    MaterialGood("flooring", "Напольные покрытия", "Отделка", 3_950, "упак.", "Плитка, ламинат и подложка для залов и палат."),
    MaterialGood("electrical", "Электрика", "Инженерия", 11_500, "компл.", "Кабель, щиты, автоматы, светильники."),
    MaterialGood("plumbing", "Сантехника и трубы", "Инженерия", 13_900, "компл.", "Трубы, фитинги, смесители и санфаянс."),
    MaterialGood("ventilation", "Вентиляция и отопление", "Инженерия", 18_400, "компл.", "Воздуховоды, радиаторы, котёл и автоматика."),
    MaterialGood("equipment", "Спецоборудование", "Оснащение", 24_700, "компл.", "Станки, стойки, мебель и оснащение рабочих мест."),
]

MATERIAL_PRICE_RULES: dict[str, str] = {
    "Основание": "Каркас здания требует полного комплекта основания.",
    "Каркас": "Стены, перекрытия и кровля собираются из каркасных материалов.",
    "Отделка": "Отделка залов, кабинетов и палат.",
    "Инженерия": "Свет, вода и тепло на объекте.",
    "Оснащение": "Рабочие места, мебель и техника.",
}

# --------------------------------------------------------------------------- #
# Building requirements
# --------------------------------------------------------------------------- #

# Every building id from ``BUILDING_DEFINITIONS`` gets a bill of materials.
_REQUIRED_BY_BUILDING: dict[str, list[tuple[str, int]]] = {
    "school": [("brick", 90), ("plywood", 10), ("finishing", 1), ("electrical", 1)],
    "self_development_center": [("brick", 90), ("drywall", 14), ("flooring", 3), ("finishing", 1)],
    "clinic": [("concrete", 2), ("windows", 2), ("plumbing", 1), ("electrical", 1)],
    "hospital": [("concrete", 4), ("brick", 160), ("roofing", 1), ("equipment", 2), ("plumbing", 2)],
    "caravan_depot": [("steel", 90), ("timber", 1), ("roofing", 1), ("electrical", 1)],
    "guard_post": [("concrete", 1), ("brick", 60), ("steel", 30), ("electrical", 1)],
    "bdsm_room": [("timber", 1), ("insulation", 2), ("equipment", 1), ("finishing", 1)],
    "ceo_office": [("brick", 70), ("windows", 2), ("doors", 1), ("equipment", 1)],
    "auction_house": [("concrete", 2), ("windows", 3), ("flooring", 4), ("equipment", 1)],
    "legal_dept": [("brick", 60), ("drywall", 12), ("electrical", 1), ("equipment", 1)],
    "training_grounds": [("gravel", 6), ("steel", 60), ("equipment", 2), ("electrical", 1)],
}

# Above level 1 an upgrade needs a smaller refit kit.
_UPGRADE_MATERIALS: list[tuple[str, int]] = [
    ("finishing", 1),
    ("flooring", 2),
    ("equipment", 1),
]


def material_by_id(material_id: str) -> MaterialGood | None:
    return next((item for item in MATERIAL_CATALOG if item.id == material_id), None)


def required_materials(building_id: str, target_level: int = 1) -> dict[str, int]:
    """Materials needed to reach ``target_level`` (1 = construction, 2+ = upgrade)."""
    if building_id in EXEMPT_CONSTRUCTION_IDS:
        return {}
    if target_level > 1:
        return dict(_UPGRADE_MATERIALS)
    bill = _REQUIRED_BY_BUILDING.get(building_id)
    if bill is None:
        return {"finishing": 1}
    return dict(bill)


def total_units(requirements: dict[str, int]) -> int:
    return sum(max(0, int(count)) for count in requirements.values())


def stock_total(stock: dict[str, int]) -> int:
    return sum(max(0, int(amount)) for amount in stock.values())


def requirements_satisfied(stock: dict[str, int], requirements: dict[str, int]) -> bool:
    return all(int(stock.get(mid, 0)) >= int(need) for mid, need in requirements.items())


def missing_materials(stock: dict[str, int], requirements: dict[str, int]) -> dict[str, int]:
    missing: dict[str, int] = {}
    for mid, need in requirements.items():
        have = int(stock.get(mid, 0))
        if have < int(need):
            missing[mid] = int(need) - have
    return missing


def consume_materials(stock: dict[str, int], requirements: dict[str, int]) -> dict[str, int] | None:
    """Write off ``requirements`` from ``stock`` in place. Returns None if short."""
    if not requirements_satisfied(stock, requirements):
        return None
    for mid, need in requirements.items():
        stock[mid] = int(stock.get(mid, 0)) - int(need)
    return stock


def format_requirements(requirements: dict[str, int]) -> str:
    if not requirements:
        return "стройматериалы не нужны"
    parts = []
    for mid, need in requirements.items():
        good = material_by_id(mid)
        parts.append(f"{good.name if good else mid} × {need}")
    return ", ".join(parts)


def warehouse_status(stock: dict[str, int], building_id: str, target_level: int = 1) -> tuple[bool, str]:
    """Can a construction/upgrade start? Returns (allowed, reason)."""
    requirements = required_materials(building_id, target_level)
    if not requirements:
        return True, "стройматериалы не требуются"
    missing = missing_materials(stock, requirements)
    if not missing:
        return True, "все материалы на складе"
    return False, "не хватает: " + format_requirements(missing)


def purchase_price(material_id: str, quantity: int) -> float | None:
    good = material_by_id(material_id)
    if good is None or quantity <= 0:
        return None
    return round(float(good.price) * int(quantity), 2)


def purchase_materials(
    stock: dict[str, int],
    material_id: str,
    quantity: int,
    funds: float,
) -> tuple[bool, str, float, float]:
    """Buy goods into the warehouse.

    Returns ``(ok, message, new_funds, new_stock_units)``.
    """
    good = material_by_id(material_id)
    if good is None:
        return False, "Такого товара нет в магазине", funds, stock_total(stock)
    if quantity <= 0:
        return False, "Количество должно быть больше нуля", funds, stock_total(stock)
    cost = purchase_price(material_id, quantity) or 0.0
    if funds < cost:
        return False, f"Не хватает средств: нужно {cost:,.0f} ₽".replace(",", " "), funds, stock_total(stock)
    stock[material_id] = int(stock.get(material_id, 0)) + int(quantity)
    return True, f"{good.name} × {quantity} на складе", funds - cost, stock_total(stock)


def building_catalog() -> list[dict[str, object]]:
    """Rows for UI: every building plus the venues that never need materials."""
    rows: list[dict[str, object]] = []
    for definition in BUILDING_DEFINITIONS:
        rows.append(
            {
                "id": definition.id,
                "name": definition.name,
                "materials": required_materials(definition.id, 1),
                "exempt": definition.id in EXEMPT_CONSTRUCTION_IDS,
            }
        )
    for venue_id, name in (
        ("pleasure_house", "Дом удовольствий"),
        ("beauty_salon", "Салон красоты"),
        ("strip_club", "Стрип-клуб"),
    ):
        rows.append({"id": venue_id, "name": name, "materials": {}, "exempt": True})
    return rows


# Dynamic snake_case aliases for test compatibility
def __getattr__(name: str):
    """Provide snake_case aliases for camelCase functions/classes."""
    def _snake_to_camel(s: str) -> str:
        parts = s.split('_')
        return parts[0] + ''.join(p.capitalize() for p in parts[1:])
    camel_name = _snake_to_camel(name)
    if camel_name in globals():
        return globals()[camel_name]
    if name in globals():
        return globals()[name]
    raise AttributeError(f"module 'emporium_core.engines.building_materials' has no attribute '{name}'")
