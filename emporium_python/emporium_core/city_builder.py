"""City builder model ported from src/cityBuilder.ts."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

CITY_SIZE = 40

BuildingKind = Literal["house", "shop", "office", "factory", "park"]
CellType = Literal["empty", "road", "lot"]


@dataclass
class Building:
    id: int
    kind: BuildingKind
    number: int
    street: str
    residents: int
    jobs: int
    progress: float
    started_at: int
    condition: float


@dataclass
class BlockStyle:
    kind: BuildingKind
    residents: int
    jobs: int
    build_seconds: int
    label: str


BLOCK_STYLES: dict[BuildingKind, BlockStyle] = {
    "house": BlockStyle("house", 8, 0, 10, "Дом"),
    "shop": BlockStyle("shop", 0, 6, 14, "Магазин"),
    "office": BlockStyle("office", 0, 24, 22, "Офис"),
    "factory": BlockStyle("factory", 0, 60, 32, "Завод"),
    "park": BlockStyle("park", 0, 1, 6, "Парк"),
}

STREET_NAMES = [
    "Ленина", "50 лет Октября", "Мира", "Комсомольская", "Советская",
    "Гагарина", "Пушкина", "Кирова", "Интернациональная", "Молодёжная",
    "Заводская", "Железнодорожная", "Полесская", "Строителей", "Набережная",
    "Свободы", "Октябрьская", "Пионерская",
]
AVENUE_NAMES = ["Пр. Республики", "Ул. Победы", "Ул. Дружбы", "Ул. Лесная"]


@dataclass
class CityBlock:
    x: int
    y: int
    w: int
    h: int
    lots: list[int] = field(default_factory=list)


@dataclass
class Cell:
    type: CellType = "empty"
    street: str = ""
    lot: int = 0
    building: Building | None = None


@dataclass
class CityState:
    size: int
    cells: list[list[Cell]]
    blocks: list[CityBlock] = field(default_factory=list)
    next_id: int = 1
    next_lot: int = 1


@dataclass
class CityStats:
    population: int = 0
    jobs: int = 0
    built: int = 0
    building: int = 0
    condition: float = 1.0


@dataclass
class PlaceResult:
    ok: bool
    error: str | None = None
    building: Building | None = None


def empty_city(size: int) -> CityState:
    cells = [[Cell(type="empty") for _ in range(size)] for _ in range(size)]
    return CityState(size=size, cells=cells, blocks=[], next_id=1, next_lot=1)


def mulberry32(seed: int):
    a = seed & 0xFFFFFFFF

    def rng() -> float:
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = (a ^ (a >> 15)) * (1 | a) & 0xFFFFFFFF
        t = (t + ((t ^ (t >> 7)) * (61 | t))) & 0xFFFFFFFF
        t ^= t >> 14
        return (t & 0xFFFFFFFF) / 4294967296

    return rng


def generate_city(seed: int, size: int = CITY_SIZE, pitch: int = 8) -> CityState:
    city = empty_city(size)
    rnd = mulberry32(seed)
    pitch = max(3, int(pitch))
    road_xs: list[int] = []
    road_ys: list[int] = []
    x = 2
    while x < size:
        road_xs.append(x)
        x += pitch
    y = 2
    while y < size:
        road_ys.append(y)
        y += pitch

    avenue_cols = {len(road_xs) // 2, len(road_xs) // 2 + 2}
    avenue_idx = 0
    for i, rx in enumerate(road_xs):
        if i in avenue_cols:
            name = AVENUE_NAMES[avenue_idx % len(AVENUE_NAMES)]
            avenue_idx += 1
        else:
            name = f"ул. {STREET_NAMES[(i + int(rnd() * 3)) % len(STREET_NAMES)]}"
        for yy in range(size):
            city.cells[yy][rx] = Cell(type="road", street=name)

    main_y = road_ys[len(road_ys) // 2]
    for j, ry in enumerate(road_ys):
        if ry == main_y:
            name = "ул. Интернациональная"
        else:
            name = f"ул. {STREET_NAMES[(j * 3 + int(rnd() * 5)) % len(STREET_NAMES)]}"
        for xx in range(size):
            city.cells[ry][xx] = Cell(type="road", street=name)

    for yi in range(len(road_ys) - 1):
        for xi in range(len(road_xs) - 1):
            bx = road_xs[xi] + 1
            by = road_ys[yi] + 1
            bw = road_xs[xi + 1] - road_xs[xi] - 1
            bh = road_ys[yi + 1] - road_ys[yi] - 1
            lots: list[int] = []
            lw = bw // 2
            lh = bh // 2
            for ly in range(2):
                for lx in range(2):
                    lot_id = city.next_lot
                    city.next_lot += 1
                    lots.append(lot_id)
                    x0 = bx + lx * lw
                    y0 = by + ly * lh
                    for yy in range(y0, y0 + lh):
                        for xx in range(x0, x0 + lw):
                            city.cells[yy][xx] = Cell(type="lot", lot=lot_id, building=None)
            city.blocks.append(CityBlock(x=bx, y=by, w=bw, h=bh, lots=lots))
    return city


def street_at(city: CityState, x: int, y: int) -> str:
    if 0 <= y < city.size and 0 <= x < city.size:
        cell = city.cells[y][x]
        if cell.type == "road":
            return cell.street
    best = ""
    best_dist = float("inf")
    for yy in range(city.size):
        for xx in range(city.size):
            c = city.cells[yy][xx]
            if c.type != "road":
                continue
            d = abs(xx - x) + abs(yy - y)
            if d < best_dist:
                best_dist = d
                best = c.street
            if d == 1:
                return c.street
    return best or "ул. Без названия"


def address_of(city: CityState, x: int, y: int) -> str:
    if not (0 <= y < city.size and 0 <= x < city.size):
        return ""
    cell = city.cells[y][x]
    if cell.type != "lot":
        return ""
    return f"{street_at(city, x, y)}, {cell.lot}"


@dataclass
class PlaceResult2(PlaceResult):
    pass


def place_building(city: CityState, x: int, y: int, kind: BuildingKind, now: int = 0) -> PlaceResult:
    if not (0 <= y < city.size and 0 <= x < city.size):
        return PlaceResult(ok=False, error="Вне карты")
    cell = city.cells[y][x]
    if cell.type == "road":
        return PlaceResult(ok=False, error="На проезжей части нельзя строить")
    if cell.type != "lot":
        return PlaceResult(ok=False, error="Нет участка")
    if cell.building is not None:
        return PlaceResult(ok=False, error="Участок уже занят")

    style = BLOCK_STYLES[kind]
    building = Building(
        id=city.next_id,
        kind=kind,
        number=cell.lot,
        street=street_at(city, x, y),
        residents=style.residents,
        jobs=style.jobs,
        progress=0.0,
        started_at=now,
        condition=1.0,
    )
    city.next_id += 1
    for yy in range(city.size):
        for xx in range(city.size):
            c = city.cells[yy][xx]
            if c.type == "lot" and c.lot == cell.lot:
                city.cells[yy][xx] = Cell(type="lot", lot=c.lot, building=building)
    return PlaceResult(ok=True, building=building)


def demolish(city: CityState, x: int, y: int) -> bool:
    if not (0 <= y < city.size and 0 <= x < city.size):
        return False
    cell = city.cells[y][x]
    if cell.type != "lot" or cell.building is None:
        return False
    lot = cell.lot
    for yy in range(city.size):
        for xx in range(city.size):
            c = city.cells[yy][xx]
            if c.type == "lot" and c.lot == lot:
                city.cells[yy][xx] = Cell(type="lot", lot=lot, building=None)
    return True


def tick(city: CityState, dt: float, speed: float) -> CityState:
    if speed <= 0 or dt <= 0:
        return city
    seen: set[int] = set()
    for y in range(city.size):
        for x in range(city.size):
            c = city.cells[y][x]
            if c.type != "lot" or c.building is None:
                continue
            b = c.building
            if id(b) in seen:
                continue
            seen.add(id(b))
            if b.progress < 1:
                per_second = 1.0 / BLOCK_STYLES[b.kind].build_seconds
                b.progress = min(1.0, b.progress + per_second * speed * dt)
            else:
                b.condition = max(0.2, b.condition - 0.00002 * speed * dt)
    return city


def city_stats(city: CityState) -> CityStats:
    population = 0
    jobs = 0
    built = 0
    building = 0
    condition_sum = 0.0
    seen: set[int] = set()
    for y in range(city.size):
        for x in range(city.size):
            c = city.cells[y][x]
            if c.type != "lot" or c.building is None:
                continue
            b = c.building
            if id(b) in seen:
                continue
            seen.add(id(b))
            if b.progress >= 1:
                built += 1
                population += b.residents
                jobs += b.jobs
                condition_sum += b.condition
            else:
                building += 1
    return CityStats(
        population=population,
        jobs=jobs,
        built=built,
        building=building,
        condition=(condition_sum / built) if built else 1.0,
    )


def list_buildings(city: CityState) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[int] = set()
    for y in range(city.size):
        for x in range(city.size):
            c = city.cells[y][x]
            if c.type != "lot" or c.building is None:
                continue
            b = c.building
            if id(b) in seen:
                continue
            seen.add(id(b))
            out.append({"x": x, "y": y, "building": b})
    return out


def list_streets(city: CityState) -> list[dict[str, Any]]:
    seen: dict[str, dict[str, Any]] = {}
    for y in range(1, city.size - 1):
        for x in range(1, city.size - 1):
            c = city.cells[y][x]
            if c.type != "road" or c.street in seen:
                continue
            horiz = (
                city.cells[y][x - 1].type == "road"
                and city.cells[y][x + 1].type == "road"
            )
            seen[c.street] = {"name": c.street, "horizontal": horiz, "index": (y if horiz else x)}
    return sorted(seen.values(), key=lambda v: v["index"])
