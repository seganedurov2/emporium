"""View models for the web GUI sections, backed by emporium_core engines.

Each builder returns a plain dict consumed by ``templates/section.html``:

    {
        "id": str, "title": str, "intro": str,
        "stats": [(label, value), ...],
        "cards": [{"title", "subtitle", "value", "badge", "note"?, "action"?}, ...],
        "table": {"headers": [...], "rows": [[...], ...]} | None,
        "table_two": {"title", "headers", "rows"} | None,
        "planned": bool,
    }

``note`` is rendered like the subtitle; ``action`` renders a form button
(``{"label", "url", "disabled"}``) that submits to the given URL.

An empty warehouse (``state.warehouse``) blocks construction of every building
outside the flagship venues; goods bought in the store go there.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.engines.game_engine import REGIONS
from emporium_core.engines.buildings import BUILDING_DEFINITIONS
from emporium_core.engines.building_materials import (
    MATERIAL_CATALOG,
    building_catalog,
    format_requirements,
    material_by_id,
    stock_total,
    warehouse_status,
)
from app.engines.market_economy import (
    create_initial_market_demand,
    create_initial_regional_standing,
    market_tier,
    calculate_final_market_price,
)


def _planned(section_id: str, title: str) -> Dict[str, Any]:
    return {
        "id": section_id,
        "title": title,
        "intro": "Этот раздел ещё в разработке и скоро появится в Python-порте.",
        "stats": [],
        "cards": [],
        "table": None,
        "planned": True,
    }


def _dict_field(data: Any, key: str, default: Any) -> Any:
    """Read a field from a plain dict or the pydantic-like state objects."""
    if isinstance(data, dict):
        return data.get(key, default)
    return getattr(data, key, default)


def _region_name(region_id: str) -> str:
    for r in REGIONS:
        if r["id"] == region_id:
            return r["name"]
    return region_id.replace("_", " ").title()


def _finances(state) -> Dict[str, Any]:
    econ = state.city_economy or {}
    funds = econ.get("funds", 0)
    stats = [
        ("Казна", f"{funds:,.0f} ₽"),
        ("Уровень синдиката", str(econ.get("level", 1))),
        ("Дельта в неделю", f"{econ.get('treasury_delta', 0):+,.0f} ₽"),
        ("Неделя", str(state.week)),
    ]
    return {
        "id": "finances",
        "title": "Финансы и займы",
        "intro": "Казна, уровень синдиката и недельный баланс.",
        "stats": stats,
        "cards": [],
        "table": None,
        "planned": False,
    }


def _regions(state) -> Dict[str, Any]:
    demand = state.market_demand or create_initial_market_demand()
    standing = state.market_standing or create_initial_regional_standing()
    rows = []
    for region_id in sorted(demand.keys()):
        d = demand[region_id]
        s = standing.get(region_id, 50)
        tier = market_tier(d)
        price = calculate_final_market_price(10000, d, s)
        rows.append([_region_name(region_id), f"{d:.2f}", f"{s:.0f}", str(tier), f"{price:,.0f} ₽"])
    return {
        "id": "regions",
        "title": "Глобальные регионы",
        "intro": "Спрос, рейтинг и итоговая цена по регионам.",
        "stats": [("Регионов", str(len(rows)))],
        "cards": [],
        "table": {"headers": ["Регион", "Спрос", "Рейтинг", "Тип", "Цена"], "rows": rows},
        "planned": False,
    }


def _warehouse_units(state) -> int:
    return stock_total(getattr(state, "warehouse", None) or {})


def _materials_store(state, tab: str = "materials") -> Dict[str, Any]:
    """Магазин стройматериалов (вкладка гипермаркета): купленное поступает на склад.
    Без этих товаров строительство вспомогательных зданий невозможно."""
    funds = float(_dict_field(state.city_economy or {}, "funds", 0))
    stock = getattr(state, "warehouse", None) or {}
    cards = []
    for good in MATERIAL_CATALOG:
        have = int(stock.get(good.id, 0))
        cards.append({
            "title": good.name,
            "subtitle": f"{good.description}",
            "value": f"{good.price:,.0f} ₽ / {good.unit}".replace(",", " "),
            "badge": f"{good.category} · на складе {have}",
            "action": {
                "label": "Купить 1 на склад",
                "url": f"/materials/buy/{good.id}?qty=1",
                "disabled": funds < good.price,
            },
        })
    return {
        "id": "building_materials_store",
        "title": "Гипермаркет",
        "intro": (
            "Все строительные товары для возведения вспомогательных зданий синдиката. "
            "Купленное сразу поступает на склад. ⚠️ Без стройматериалов на складе "
            "строительство любых зданий (кроме трёх флагманских заведений) невозможен."
        ),
        "stats": [
            ("Товаров", str(len(MATERIAL_CATALOG))),
            ("На складе, ед.", str(_warehouse_units(state))),
            ("Казна", f"{funds:,.0f} ₽".replace(",", " ")),
        ],
        "cards": cards,
        "table": None,
        "planned": False,
        "tab": tab,
        "tabs": [
            {"id": "materials", "label": "Магазин стройматериалов", "url": "/section/building_materials_store?tab=materials"},
            {"id": "bdsm", "label": "БДСМ-магазин", "url": "/section/building_materials_store?tab=bdsm"},
        ],
    }


def _bdsm_shop(state) -> Dict[str, Any]:
    """БДСМ-магазин (вкладка гипермаркета): атрибуты и оборудование для комнат воспитания."""
    funds = float(_dict_field(state.city_economy or {}, "funds", 0))
    stock = getattr(state, "warehouse", None) or {}
    items = [
        {"id": "bdsm_collar", "name": "Ошейник с замком", "price": 850, "unit": "шт", "desc": "Стимулирует покорность и предотвращает побег."},
        {"id": "bdsm_whip", "name": "Кнут дрессировщик", "price": 3200, "unit": "шт", "desc": "Ускоряет воспитание покорности в БДСМ-комнате."},
        {"id": "bdsm_chain", "name": "Цепь для привязи", "price": 2100, "unit": "шт", "desc": "Фиксация персонажей во время занятий."},
        {"id": "bdsm_gag", "name": "Кляп с ремнями", "price": 1400, "unit": "шт", "desc": "Снижает шанс звукового оповещения при акциях."},
        {"id": "bdsm_cuffs", "name": "Наручники стальные", "price": 1900, "unit": "шт", "desc": "Обездвиживание на время процедуры."},
        {"id": "bdsm_blindfold", "name": "Маска на глаза", "price": 700, "unit": "шт", "desc": "Лишает зрения для усиления эффекта воспитания."},
    ]
    cards = []
    for it in items:
        have = int(stock.get(it["id"], 0))
        cards.append({
            "title": it["name"],
            "subtitle": it["desc"],
            "value": f"{it['price']:,.0f} ₽ / {it['unit']}".replace(",", " "),
            "badge": f"на складе {have}",
            "action": {
                "label": "Купить",
                "url": f"/materials/buy/{it['id']}?qty=1",
                "disabled": funds < it["price"],
            },
        })
    return {
        "id": "building_materials_store",
        "title": "Гипермаркет",
        "intro": "Атрибуты и оборудование для БДСМ-комнат и воспитания персонажей.",
        "stats": [
            ("Товаров", str(len(items))),
            ("Казна", f"{funds:,.0f} ₽".replace(",", " ")),
        ],
        "cards": cards,
        "table": None,
        "planned": False,
        "tab": "bdsm",
        "tabs": [
            {"id": "materials", "label": "Магазин стройматериалов", "url": "/section/building_materials_store?tab=materials"},
            {"id": "bdsm", "label": "БДСМ-магазин", "url": "/section/building_materials_store?tab=bdsm"},
        ],
    }


def _warehouse(state) -> Dict[str, Any]:
    """Склад: stock in hand and which construction sites are unlocked."""
    stock = getattr(state, "warehouse", None) or {}
    levels = getattr(state, "building_levels", None) or {}
    rows = []
    for entry in building_catalog():
        building_id = str(entry["id"])
        materials = entry["materials"]  # type: ignore[assignment]
        allowed, reason = warehouse_status(stock, building_id, int(levels.get(building_id, 0)) + 1)
        exempt = not materials
        rows.append([
            str(entry["name"]),
            format_requirements(materials),  # type: ignore[arg-type]
            str(levels.get(building_id, 0)),
            "Доступно" if exempt else ("Можно строить" if allowed else "Заблокировано"),
            reason,
        ])
    stock_rows = []
    for material_id, amount in stock.items():
        if int(amount) <= 0:
            continue
        good = material_by_id(str(material_id))
        stock_rows.append([good.name if good else str(material_id), str(int(amount)), good.unit if good else "ед."])
    return {
        "id": "warehouse",
        "title": "Склад",
        "intro": (
            "Остатки стройматериалов и доступность объектов. Дом удовольствий, салон красоты "
            "и стрип-клуб не требуют материалов; всё остальное строится только со склада."
        ),
        "stats": [("Остаток, ед.", str(_warehouse_units(state))), ("Позиций", str(len(stock_rows)))],
        "cards": [],
        "table": {
            "headers": ["Объект", "Нужно материалов", "Уровень", "Статус", "Комментарий"],
            "rows": rows,
        },
        "table_two": {
            "title": "Остатки на складе",
            "headers": ["Товар", "Кол-во", "Ед."],
            "rows": stock_rows,
        },
        "planned": False,
    }


def _buildings(state) -> Dict[str, Any]:
    levels = getattr(state, "building_levels", None) or {}
    stock = getattr(state, "warehouse", None) or {}
    cards = []
    for definition in BUILDING_DEFINITIONS:
        level = int(levels.get(definition.id, 0))
        target = level + 1
        allowed, reason = warehouse_status(stock, definition.id, target)
        cards.append({
            "title": definition.name,
            "subtitle": definition.short_description,
            "value": f"Уровень {level}" if level else "Не построено",
            "badge": "Построено" if level else "—",
            "note": "Доступно" if allowed else f"Склад не готов: {reason}",
        })
    return {
        "id": "buildings",
        "title": "Здания",
        "intro": (
            "Вспомогательные здания синдиката. Строительство и улучшение требуют стройматериалов "
            "со склада — пополните его в магазине стройматериалов."
        ),
        "stats": [("Зданий", str(len(cards))), ("На складе, ед.", str(_warehouse_units(state)))],
        "cards": cards,
        "table": None,
        "planned": False,
    }


def _auction(state) -> Dict[str, Any]:
    from emporium_core.engines.auction_house import (
        create_empty_auction_house,
        count_progression_items,
    )

    ah = create_empty_auction_house()
    progression = count_progression_items(ah)
    stats = [
        ("Лотов", str(len(getattr(ah, "lots", [])))),
        ("Прогрессионных", str(progression)),
    ]
    return {
        "id": "auction_house",
        "title": "Аукционный дом",
        "intro": "Лоты, оценка и продажи с торгов.",
        "stats": stats,
        "cards": [],
        "table": None,
        "planned": False,
    }


def _hospital(state) -> Dict[str, Any]:
    from emporium_core.engines.hospital import (
        create_hospital_state,
        total_beds,
        beds_in_use,
        weekly_upkeep,
    )

    hs = create_hospital_state()
    stats = [
        ("Койко-мест", str(total_beds(hs))),
        ("Занято", str(beds_in_use(hs))),
        ("Обслуживание/нед", f"{weekly_upkeep(hs):,.0f} ₽"),
    ]
    return {
        "id": "hospital",
        "title": "Больница",
        "intro": "Палаты, оборудование и лечение.",
        "stats": stats,
        "cards": [],
        "table": None,
        "planned": False,
    }


def _school(state) -> Dict[str, Any]:
    from emporium_core.engines.school import SCHOOL_COURSES

    cards = []
    for c in SCHOOL_COURSES:
        cards.append({
            "title": c.name,
            "subtitle": c.short_description,
            "value": f"{c.duration_weeks} нед.",
            "badge": f"{c.weekly_fee} ₽/нед",
        })
    return {
        "id": "school",
        "title": "Школа обучения",
        "intro": "Курсы обучения, преподаватели и зачисление.",
        "stats": [("Курсов", str(len(cards)))],
        "cards": cards,
        "table": None,
        "planned": False,
    }


def _caravans(state) -> Dict[str, Any]:
    from emporium_core.engines.caravan_raids import danger_for_region, raid_chance_for_route

    rows = []
    for r in REGIONS:
        name = r["name"]
        danger = danger_for_region(name)
        chance = raid_chance_for_route(name)
        rows.append([name, f"{danger:.2f}", f"{chance:.1f}%"])
    return {
        "id": "caravans",
        "title": "Торговые караваны",
        "intro": "Опасность маршрутов и шанс рейда по регионам.",
        "stats": [("Маршрутов", str(len(rows)))],
        "cards": [],
        "table": {"headers": ["Регион", "Опасность", "Шанс рейда"], "rows": rows},
        "planned": False,
    }


def _slave_market(state) -> Dict[str, Any]:
    from emporium_core.engines.slave_contracts import generate_slave_contract

    cards = []
    for _ in range(4):
        c = generate_slave_contract("market", week=state.week)
        cards.append({
            "title": c.title or c.buyer_name,
            "subtitle": f"{c.buyer_name} · {c.region_name} · {c.quantity_wanted} чел.",
            "value": f"{c.price_per_head:,.0f} ₽/гол.",
            "badge": c.min_quality,
        })
    stats = [("Контрактов", str(len(cards)))]
    return {
        "id": "slave_market",
        "title": "Рынок пленных",
        "intro": "Контракты покупателей на поставку пленных.",
        "stats": stats,
        "cards": cards,
        "table": None,
        "planned": False,
    }


def _supply_contracts(state) -> Dict[str, Any]:
    from emporium_core.engines.slave_contracts import (
        generate_slave_contract,
        SUPPLY_REGION_SELLERS,
    )

    cards = []
    for region_id in SUPPLY_REGION_SELLERS[:4]:
        c = generate_slave_contract("black_market", week=state.week)
        cards.append({
            "title": c.region_name or region_id,
            "subtitle": f"Канал: чёрный рынок · {c.demand_tier}",
            "value": f"{c.price_per_head:,.0f} ₽/гол.",
            "badge": c.min_quality,
        })
    stats = [("Поставщиков", str(len(SUPPLY_REGION_SELLERS)))]
    return {
        "id": "supply_contracts",
        "title": "Поставки рабов",
        "intro": "Регионы-поставщики и каналы чёрного рынка.",
        "stats": stats,
        "cards": cards,
        "table": None,
        "planned": False,
    }


_BUILDERS = {
    "finances": _finances,
    "regions": _regions,
    "buildings": _buildings,
    "building_materials_store": _materials_store,
    "warehouse": _warehouse,
    "auction_house": _auction,
    "hospital": _hospital,
    "school": _school,
    "caravans": _caravans,
    "slave_market": _slave_market,
    "supply_contracts": _supply_contracts,
}

_TITLES = {
    "finances": "Финансы и займы",
    "regions": "Глобальные регионы",
    "buildings": "Здания",
    "auction_house": "Аукционный дом",
    "hospital": "Больница",
    "school": "Школа обучения",
    "caravans": "Торговые караваны",
    "slave_market": "Рынок пленных",
    "supply_contracts": "Поставки рабов",
    "security_service": "Служба безопасности",
    "building_materials_store": "Магазин стройматериалов",
    "bdsm_shop": "БДСМ-магазин",
    "warehouse": "Склад",
    "boiler_room": "Котельная (автоматическая)",
    "plastering_robot": "Робот-штукатур (гусеничный)",
    "construction_robot": "Робот-строитель (гусеничный)",
}


def build_section(section_id: str, state, tab: str = "materials") -> Dict[str, Any]:
    builder = _BUILDERS.get(section_id)
    if builder is None:
        return _planned(section_id, _TITLES.get(section_id, section_id.replace("_", " ").title()))
    try:
        if section_id == "building_materials_store" and tab == "bdsm":
            return _bdsm_shop(state)
        return builder(state, tab)
    except Exception as exc:  # never 500 the whole page on a section bug
        result = _planned(section_id, _TITLES.get(section_id, section_id))
        result["intro"] = f"Не удалось загрузить раздел: {exc}"
        return result