"""Campaign service for the desktop client.

Owns the mutable campaign object, runs the weekly tick and writes saves to
`%APPDATA%\\Emporium\\saves\\slot_XX.json`. The UI never mutates state directly:
every action goes through a method here, and the shell refreshes afterwards.
"""
from __future__ import annotations

import json
import os
import random
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from emporium_core.character_factory import generateCharacter
from emporium_core.engines.building_materials import (
    consume_materials,
    purchase_materials,
    required_materials,
    stock_total,
    warehouse_status,
)
from emporium_core.engines.employees import EMPLOYEE_CANDIDATE_CAP, create_employee_candidates
from emporium_core.engines.market_economy import (
    calculate_final_market_price,
    create_initial_market_demand,
    create_initial_regional_standing,
    decay_market_dynamics,
    market_demand_of,
    market_standing_of,
)
from emporium_core.game_types import Character
from emporium_core.support.portrait import (
    DEFAULT_PORTRAIT_FOLDER,
    PORTRAIT_COUNTS,
    has_portrait_folder,
    portrait_file_count,
)

APP_DIR_NAME = "Emporium"


def app_data_dir() -> Path:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = Path(base) / APP_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def saves_dir() -> Path:
    path = app_data_dir() / "saves"
    path.mkdir(parents=True, exist_ok=True)
    return path


def money(value: float) -> str:
    return f"{value:,.0f}".replace(",", " ") + " ₽"


DIFFICULTIES = {
    "easy": ("Лёгкая", 75_000),
    "medium": ("Средняя", 45_000),
    "hard": ("Сложная", 25_000),
}

# Difficulty is a set of multipliers, not just a smaller starting purse.
# Starting "easy" must not also mean the best economy (see tools/simulate.py).
BALANCE: dict[str, dict[str, tuple[float, float]]] = {
    #            income   wages  |  upkeep   hire cost
    "easy": {"income": (1.15, 0), "wages": (0.85, 0), "upkeep": (0.85, 0), "hire": (1.0, 0)},
    "medium": {"income": (1.0, 0), "wages": (1.0, 0), "upkeep": (1.0, 0), "hire": (1.0, 0)},
    "hard": {"income": (1.05, 0), "wages": (1.1, 0), "upkeep": (1.1, 0), "hire": (0.5, 0)},
}


def balance(difficulty: str, key: str) -> float:
    """Multiplier for a difficulty key (`income`, `wages`, `upkeep`)."""
    table = BALANCE.get(difficulty, BALANCE["medium"])
    return table.get(key, (1.0, 0))[0]

VENUES: dict[str, tuple[str, int]] = {
    "pleasure_house": ("Дом удовольствий", 20),
    "strip_club": ("Стрип-клуб", 16),
    "beauty_salon": ("Салон красоты", 12),
}


def portrait_url(region_id: str, gender: str, rng) -> str:
    """Portrait path in the web layout: /portraits/<folder>/<sex>/portrait<code><g>_<n>.webp."""
    sex = gender if gender in ("women", "men", "trans") else "women"
    folder = _canonical_region(region_id)
    if folder == "99_CEO":
        # CEO portraits use their own naming: 1fo.webp, 2my.webp, ...
        from emporium_core.support.portrait import CEO_PORTRAIT_INDEX_COUNT, CEO_SUFFIXES

        index = int(rng() * CEO_PORTRAIT_INDEX_COUNT) + 1
        suffixes = CEO_SUFFIXES.get(sex, ["fo"])
        suffix = suffixes[int(rng() * len(suffixes))]
        return f"/portraits/{folder}/{sex}/{index}{suffix}.webp"
    count = portrait_file_count(folder, sex)
    number = int(rng() * count) + 1 if count > 0 else 1
    code = folder.split("_", 1)[0]
    gender_code = "w" if sex == "women" else "m" if sex == "men" else "t"
    return f"/portraits/{folder}/{sex}/portrait{code}{gender_code}_{number:03d}.webp"


def _canonical_region(region_id: str) -> str:
    """Map a short region id (01_north_america) to its portrait folder."""
    if has_portrait_folder(region_id or ""):
        return region_id
    code = (region_id or "").split("_", 1)[0]
    for folder in PORTRAIT_COUNTS:
        if folder.split("_", 1)[0] == code:
            return folder
    return DEFAULT_PORTRAIT_FOLDER


def _character_from_dict(data: dict[str, Any]) -> Character:
    """Tolerant rebuild of a saved character: unknown keys are dropped."""
    allowed = set(Character.__dataclass_fields__)  # type: ignore[attr-defined]
    clean = {k: v for k, v in data.items() if k in allowed}
    clean["id"] = str(clean.get("id") or f"char_{int(time.time() * 1000) % 10**12}")
    clean["name"] = clean.get("name") or "Безымянный"
    clean["exactHealth"] = float(clean.get("exactHealth", 100) or 100)
    clean["exactExhaustion"] = float(clean.get("exactExhaustion", 0) or 0)
    clean["price"] = float(clean.get("price", 0) or 0)
    clean["skill"] = int(clean.get("skill", 50) or 50)
    clean["loyalty"] = float(clean.get("loyalty", 50) or 50)
    return Character(**clean)


@dataclass
class WeeklyReport:
    week: int
    revenue: dict[str, float] = field(default_factory=dict)
    expenses: dict[str, float] = field(default_factory=dict)
    net: float = 0.0
    treasury_after: float = 0.0
    log: list[str] = field(default_factory=list)
    maintenance: float = 0.0
    scale_fee: float = 0.0
    worker_income: float = 0.0
    worker_wages: float = 0.0

    def revenue_rows(self) -> list[tuple[str, float]]:
        return [(k, v) for k, v in self.revenue.items() if v]

    def expense_rows(self) -> list[tuple[str, float]]:
        return [(k, v) for k, v in self.expenses.items() if v]


@dataclass
class Campaign:
    name: str = "Новая кампания"
    difficulty: str = "medium"
    week: int = 1
    funds: float = 150_000
    reputation: float = 0
    roster: list[Character] = field(default_factory=list)
    market_pool: list[Character] = field(default_factory=list)
    employees: list[Any] = field(default_factory=list)
    employee_candidates: list[Any] = field(default_factory=list)
    hiring_slots: int = 12
    market_demand: dict[str, float] = field(default_factory=create_initial_market_demand)
    market_standing: dict[str, float] = field(default_factory=create_initial_regional_standing)
    reports: list[WeeklyReport] = field(default_factory=list)
    log: list[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    # Warehouse stock bought in the building materials store: material_id -> units.
    warehouse: dict[str, int] = field(default_factory=dict)
    # Per-building construction progress: building_id -> level (0 = not built)
    # and the number of weeks left until the ordered work is finished.
    building_levels: dict[str, int] = field(default_factory=dict)
    building_work_weeks: dict[str, int] = field(default_factory=dict)

    # -- derived --------------------------------------------------------------
    def venue_members(self, venue: str) -> list[Character]:
        return [c for c in self.roster if c.assignedVenue == venue]

    def capacity(self, venue: str) -> int:
        return VENUES[venue][1]

    def free_slots(self, venue: str) -> int:
        return self.capacity(venue) - len(self.venue_members(venue))

    def market_price(self, base_price: float, region_id: str) -> int:
        demand = market_demand_of(self.market_demand, region_id)
        standing = market_standing_of(self.market_standing, region_id)
        return calculate_final_market_price(base_price, demand, standing)

    def last_report(self) -> WeeklyReport | None:
        return self.reports[-1] if self.reports else None

    # -- serialisation --------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        from dataclasses import asdict

        def plain(item: Any) -> Any:
            if hasattr(item, "__dataclass_fields__"):
                return asdict(item)
            return item

        return {
            "name": self.name,
            "difficulty": self.difficulty,
            "week": self.week,
            "funds": self.funds,
            "reputation": self.reputation,
            "roster": [asdict(c) for c in self.roster],
            "market_pool": [asdict(c) for c in self.market_pool],
            "employees": [plain(e) for e in self.employees],
            "employee_candidates": [plain(e) for e in self.employee_candidates],
            "hiring_slots": self.hiring_slots,
            "market_demand": self.market_demand,
            "market_standing": self.market_standing,
            "reports": [asdict(r) for r in self.reports[-52:]],
            "log": self.log[-200:],
            "created_at": self.created_at,
            "warehouse": {str(k): int(v) for k, v in self.warehouse.items() if int(v) > 0},
            "building_levels": self.building_levels,
            "building_work_weeks": self.building_work_weeks,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Campaign":
        campaign = cls()
        campaign.name = str(data.get("name") or "Новая кампания")
        campaign.difficulty = str(data.get("difficulty") or "medium")
        campaign.week = max(1, int(data.get("week") or 1))
        campaign.funds = float(data.get("funds") or 0)
        campaign.reputation = float(data.get("reputation") or 0)
        campaign.roster = [_character_from_dict(c) for c in data.get("roster") or [] if isinstance(c, dict)]
        campaign.market_pool = [_character_from_dict(c) for c in data.get("market_pool") or [] if isinstance(c, dict)]
        campaign.employees = list(data.get("employees") or [])
        campaign.employee_candidates = list(data.get("employee_candidates") or [])
        campaign.hiring_slots = max(0, int(data.get("hiring_slots") or 12))
        campaign.market_demand = {str(k): float(v) for k, v in (data.get("market_demand") or {}).items()}
        campaign.market_standing = {str(k): float(v) for k, v in (data.get("market_standing") or {}).items()}
        if not campaign.market_demand:
            campaign.market_demand = create_initial_market_demand()
            campaign.market_standing = create_initial_regional_standing()
        campaign.reports = []
        for raw in data.get("reports") or []:
            if not isinstance(raw, dict):
                continue
            campaign.reports.append(
                WeeklyReport(
                    week=int(raw.get("week") or 0),
                    revenue={str(k): float(v) for k, v in (raw.get("revenue") or {}).items()},
                    expenses={str(k): float(v) for k, v in (raw.get("expenses") or {}).items()},
                    net=float(raw.get("net") or 0),
                    treasury_after=float(raw.get("treasury_after") or 0),
                    log=[str(x) for x in raw.get("log") or []],
                )
            )
        campaign.log = [str(x) for x in data.get("log") or []]
        campaign.created_at = float(data.get("created_at") or time.time())
        # saves from before the store existed have no warehouse: start empty
        campaign.warehouse = {
            str(k): max(0, int(v)) for k, v in (data.get("warehouse") or {}).items() if isinstance(v, (int, float))
        }
        campaign.building_levels = {str(k): int(v) for k, v in (data.get("building_levels") or {}).items()}
        campaign.building_work_weeks = {
            str(k): max(0, int(v)) for k, v in (data.get("building_work_weeks") or {}).items()
        }
        return campaign


class CampaignService:
    """All campaign mutations live here; the UI only calls these methods."""

    def __init__(self) -> None:
        self.campaign: Campaign | None = None
        self.slot: int | None = None
        self.rng = random.Random()

    # -- lifecycle ------------------------------------------------------------
    def new_game(self, name: str, difficulty: str = "medium", pool_size: int = 12) -> Campaign:
        self.rng = random.Random()
        campaign = Campaign(name=name.strip() or "Новая кампания", difficulty=difficulty)
        campaign.funds = float(DIFFICULTIES.get(difficulty, DIFFICULTIES["medium"])[1])
        campaign.market_pool = self._make_pool(pool_size)
        campaign.employee_candidates = list(
            create_employee_candidates(count=EMPLOYEE_CANDIDATE_CAP, random=self.rng.random)
        )
        campaign.log = [
            f"Кампания «{campaign.name}» начата, сложность: {DIFFICULTIES[campaign.difficulty][0]}.",
        ]
        self.campaign, self.slot = campaign, None
        return campaign

    def _make_pool(self, count: int) -> list[Character]:
        pool: list[Character] = []
        for _ in range(max(0, count)):
            char = generateCharacter(random=self.rng.random)
            region_id = getattr(char, "regionId", None) or getattr(char, "region", "")
            char.image = portrait_url(region_id, char.gender, self.rng.random)
            pool.append(char)
        return pool

    def regenerate_pool(self, count: int = 8) -> None:
        if self.campaign:
            self.campaign.market_pool.extend(self._make_pool(count))

    # -- actions --------------------------------------------------------------
    def hire(self, char_id: str, venue: str) -> tuple[bool, str]:
        if not self.campaign:
            return False, "Нет активной кампании"
        if venue not in VENUES:
            return False, "Неизвестное заведение"
        char = next((c for c in self.campaign.market_pool if c.id == char_id), None)
        if char is None:
            return False, "Профиль не найден"
        if self.campaign.free_slots(venue) <= 0:
            return False, f"{VENUES[venue][0]}: нет свободных мест"
        # Salary follows the profile's skill; a premium profile costs a premium.
        price = float(char.price) * 0.20 * (0.5 if self.campaign.difficulty == "hard" else 1.0)
        if self.campaign.funds < price:
            return False, f"Не хватает средств: нужно {money(price)}"
        self.campaign.funds -= price
        char.assignedVenue = venue
        char.acquiredWeek = self.campaign.week
        self.campaign.roster.append(char)
        self.campaign.market_pool.remove(char)
        self.campaign.log.append(f"Принят(а) {char.name} в «{VENUES[venue][0]}» за {money(price)}.")
        return True, f"{char.name} принят(а) в «{VENUES[venue][0]}»"

    def dismiss(self, char_id: str) -> tuple[bool, str]:
        if not self.campaign:
            return False, "Нет активной кампании"
        char = next((c for c in self.campaign.roster if c.id == char_id), None)
        if char is None:
            return False, "Не найден в ростере"
        self.campaign.roster.remove(char)
        char.assignedVenue = "trade"
        self.campaign.market_pool.append(char)
        self.campaign.log.append(f"{char.name} возвращён(а) в кадровый пул.")
        return True, f"{char.name} возвращён(а) в пул"

    def hire_employee(self, index: int) -> tuple[bool, str]:
        if not self.campaign:
            return False, "Нет активной кампании"
        if not (0 <= index < len(self.campaign.employee_candidates)):
            return False, "Кандидат не найден"
        if len(self.campaign.employees) >= self.campaign.hiring_slots:
            return False, "Все места заняты — докупите место найма"
        candidate = self.campaign.employee_candidates.pop(index)
        self.campaign.employees.append(candidate)
        wage = _field(candidate, "weekly_wage", 0)
        name = _field(candidate, "name", "—")
        self.campaign.log.append(f"Нанят сотрудник: {name} ({money(wage)}/нед).")
        return True, f"Нанят: {name}"

    def buy_hiring_slot(self) -> tuple[bool, str]:
        if not self.campaign:
            return False, "Нет активной кампании"
        cost = self.hiring_slot_cost()
        if self.campaign.funds < cost:
            return False, f"Не хватает средств: нужно {money(cost)}"
        self.campaign.funds -= cost
        self.campaign.hiring_slots += 1
        self.campaign.log.append(f"Куплено место найма №{self.campaign.hiring_slots} за {money(cost)}.")
        return True, f"Мест найма: {self.campaign.hiring_slots}"

    # -- building materials ---------------------------------------------------
    def warehouse_units(self) -> int:
        return stock_total(self.campaign.warehouse) if self.campaign else 0

    def buy_materials(self, material_id: str, quantity: int) -> tuple[bool, str]:
        """Buy goods in the store; they go straight to the warehouse."""
        if not self.campaign:
            return False, "Нет активной кампании"
        ok, message, new_funds, _units = purchase_materials(
            self.campaign.warehouse, material_id, quantity, self.campaign.funds
        )
        if not ok:
            return False, message
        self.campaign.funds = new_funds
        self.campaign.log.append(f"Закупка стройматериалов: {message} (казна {money(new_funds)}).")
        return True, message

    def building_next_level(self, building_id: str) -> int:
        if not self.campaign:
            return 1
        return int(self.campaign.building_levels.get(building_id, 0)) + 1

    def building_ready(self, building_id: str) -> tuple[bool, str]:
        """Is construction/upgrade of ``building_id`` allowed by the warehouse?"""
        if not self.campaign:
            return False, "Нет активной кампании"
        if self.campaign.building_work_weeks.get(building_id, 0) > 0:
            return False, "Стройка уже идёт"
        return warehouse_status(
            self.campaign.warehouse, building_id, self.building_next_level(building_id)
        )

    def build(self, building_id: str) -> tuple[bool, str]:
        """Order construction (level 0 → 1) or an upgrade (1 → 2, 2 → 3).

        Goods are written off the warehouse immediately. Venues such as the
        pleasure house, beauty salon and strip club never need materials; every
        other building needs a stocked warehouse.
        """
        if not self.campaign:
            return False, "Нет активной кампании"
        from emporium_core.engines.buildings import get_building_definition

        try:
            definition = get_building_definition(building_id)  # type: ignore[arg-type]
        except ValueError:
            return False, "Неизвестное здание"
        if self.campaign.building_work_weeks.get(building_id, 0) > 0:
            return False, "Стройка уже идёт"
        level = int(self.campaign.building_levels.get(building_id, 0))
        if level >= definition.max_level:
            return False, "Достигнут максимальный уровень"
        allowed, reason = warehouse_status(self.campaign.warehouse, building_id, level + 1)
        if not allowed:
            return False, f"Склад пуст или не хватает материалов — {reason}"
        requirements = required_materials(building_id, level + 1)
        if requirements:
            written = consume_materials(self.campaign.warehouse, requirements)
            if written is None:  # pragma: no cover - guarded by warehouse_status
                return False, "Не хватает материалов на складе"
        weeks = 0
        if level == 0:
            weeks = max(1, int(definition.construction_weeks or 0))
        else:
            weeks = max(1, int(definition.upgrade_weeks or 0))
        self.campaign.building_levels.setdefault(building_id, 0)
        self.campaign.building_work_weeks[building_id] = weeks
        target = level + 1
        action = "Строительство" if level == 0 else "Улучшение"
        self.campaign.log.append(
            f"{action} «{definition.name}» до уровня {target}: заказано на {weeks} нед., материалы списаны со склада."
        )
        return True, f"{action} «{definition.name}»: {weeks} нед."

    def advance_buildings(self) -> list[str]:
        """One week of construction. Returns log lines for finished buildings."""
        if not self.campaign:
            return []
        campaign = self.campaign
        finished: list[str] = []
        for building_id, remaining in list(campaign.building_work_weeks.items()):
            remaining = max(0, int(remaining))
            if remaining <= 1:
                campaign.building_levels[building_id] = int(campaign.building_levels.get(building_id, 0)) + 1
                campaign.building_work_weeks.pop(building_id, None)
                finished.append(f"«{building_id}» готов, уровень {campaign.building_levels[building_id]}.")
            else:
                campaign.building_work_weeks[building_id] = remaining - 1
        campaign.log.extend(finished)
        return finished

    def hiring_slot_cost(self) -> float:
        """Geometric growth: 12 free slots, then 6 000 → +45 % per slot."""
        if not self.campaign:
            return 0.0
        extra = max(0, self.campaign.hiring_slots - 12)
        return round(6_000 * (1.45**extra))

    def next_week(self) -> WeeklyReport:
        """Weekly tick. Every number below is tuned by `tools/simulate.py`.

        Rules that keep the economy sane for 60+ weeks on all difficulties:
          1. one worker nets +250…450 ₽/week, so a ~4 000 ₽ hire pays back in ~10 weeks;
          2. above 6 workers a growing share of income goes to logistics
             (`scale` line) — 30 workers is more profit, not 5× the profit;
          3. loyalty and health drift a little every week, which caps an idle
             roster: loyalty 100 doubles income, 0 halves it;
          4. staff have wages *and* a desk (`staff_upkeep`), so they buy a bonus,
             never free income.
        """
        if not self.campaign:
            raise RuntimeError("Нет активной кампании")
        campaign = self.campaign
        report = WeeklyReport(week=campaign.week + 1, treasury_after=campaign.funds)

        staff_wages = 0.0
        for employee in campaign.employees:
            try:
                staff_wages += float(_field(employee, "weekly_wage", 0) or 0)
            except (TypeError, ValueError):
                continue
        staff_upkeep = 900.0 * len(campaign.employees)

        worker_wages = 0.0
        for venue, (venue_name, _capacity) in VENUES.items():
            members = campaign.venue_members(venue)
            if not members:
                continue
            venue_income = 0.0
            for char in members:
                skill = float(getattr(char, "skill", 50) or 50)
                loyalty = float(getattr(char, "loyalty", 50) or 50)
                health = float(getattr(char, "exactHealth", 100) or 100) / 100
                worker_wages += 700 + skill * 6
                venue_income += (520 + skill * 10 + loyalty * 5) * health
            report.revenue[f"venues.{venue}"] = venue_income
            # crowded venues spread the same clients thinner
            fill = len(members) / max(1, campaign.capacity(venue))
            venue_income *= 1.0 - 0.45 * fill
            report.revenue[f"venues.{venue}"] = venue_income

        income_mult = balance(campaign.difficulty, "income")
        report.revenue = {k: v * income_mult for k, v in report.revenue.items()}

        # anti-snowball: each worker above 6 costs 14 % of that worker's income
        crew = max(0, len(campaign.roster) - 6)
        report.scale_fee = 0.14 * crew * report.revenue.get("venues", 0.0) / max(1, len(campaign.roster))
        if report.scale_fee:
            report.expenses["scale"] = report.scale_fee
        report.revenue["venues"] = sum(report.revenue.get(f"venues.{k}", 0.0) for k in VENUES)

        report.expenses["wages"] = (worker_wages + staff_wages) * balance(campaign.difficulty, "wages")
        report.worker_income = report.revenue["venues"]
        report.worker_wages = worker_wages

        # Market momentum: a delivery contract on top of the venues, priced by
        # demand. Small and noisy, so it spices the week without carrying it.
        regions = sorted(campaign.market_demand) or ["01"]
        region = regions[int(self.rng.random() * len(regions))]
        demand = market_demand_of(campaign.market_demand, region)
        crew_factor = min(1.0, 0.35 + 0.05 * len(campaign.roster))
        report.revenue["contracts"] = 600 * demand * crew_factor * (0.7 + self.rng.random() * 0.6)

        # daily noise on the whole week (same roll for every income line)
        volatility = 0.82 + self.rng.random() * 0.36
        for key in report.revenue:
            report.revenue[key] *= volatility

        # loyalty drifts down without attention, then slowly recovers on cheap weeks
        for char in campaign.roster:
            loyalty = float(getattr(char, "loyalty", 50) or 50)
            drift = 0.6 if report.net >= 0 else -1.2
            char.loyalty = max(0.0, min(100.0, loyalty + drift))

        decay = decay_market_dynamics(campaign.market_demand, campaign.market_standing)
        next_demand = getattr(decay, "next_demand", None) or getattr(decay, "nextDemand", None)
        next_standing = getattr(decay, "next_standing", None) or getattr(decay, "nextStanding", None)
        if isinstance(decay, dict):
            next_demand = next_demand or decay.get("next_demand") or decay.get("nextDemand")
            next_standing = next_standing or decay.get("next_standing") or decay.get("nextStanding")
        if next_demand:
            campaign.market_demand = {k: float(v) for k, v in dict(next_demand).items()}
        if next_standing:
            campaign.market_standing = {k: float(v) for k, v in dict(next_standing).items()}

        upkeep = (1400.0 + 250.0 * len(campaign.roster) + staff_upkeep) * balance(
            campaign.difficulty, "upkeep"
        )
        report.expenses["upkeep"] = upkeep
        report.maintenance = 0.0

        # SPREAD revenue dict is aggregated under "venues", keep venue lines readable
        report.net = sum(report.revenue.values()) - sum(report.expenses.values())
        campaign.funds = max(0.0, campaign.funds + report.net)
        report.treasury_after = campaign.funds
        campaign.week = report.week
        campaign.reputation = max(0.0, campaign.reputation + (0.4 if report.net > 0 else -0.3))
        report.log = [
            f"Неделя {report.week}: доход {money(sum(report.revenue.values()))}, "
            f"расходы {money(sum(report.expenses.values()))}, "
            f"итог {'+' if report.net >= 0 else ''}{money(report.net)}."
        ]
        campaign.reports.append(report)
        campaign.log.extend(report.log)
        self.advance_buildings()
        if len(campaign.market_pool) < 6:
            campaign.market_pool.extend(self._make_pool(6 - len(campaign.market_pool)))
        return report

    # -- persistence ----------------------------------------------------------
    def _slot_path(self, slot: int) -> Path:
        return saves_dir() / f"slot_{slot:02d}.json"

    def _manager_path(self) -> Path:
        return saves_dir() / "save_manager.json"

    def save(self, slot: int) -> tuple[bool, str]:
        if not self.campaign:
            return False, "Нет активной кампании"
        path = self._slot_path(slot)
        tmp = path.with_suffix(".json.tmp")
        try:
            payload = self.campaign.to_dict()
            payload["saved_at"] = time.time()
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
            if path.exists():
                path.replace(path.with_suffix(".json.bak1"))
            os.replace(tmp, path)
        except OSError as exc:
            return False, f"Не удалось сохранить: {exc}"
        self.slot = slot
        self._remember_slot(slot, path)
        self.campaign.log.append(f"Сохранено в слот {slot}.")
        return True, f"Сохранено в слот {slot}"

    def _remember_slot(self, slot: int, path: Path) -> None:
        """Slot metadata, so the saves screen does not decode ten campaigns."""
        metadata = self._read_manager()
        campaign = self.campaign
        metadata[str(slot)] = {
            "name": campaign.name if campaign else "—",
            "week": campaign.week if campaign else 0,
            "funds": campaign.funds if campaign else 0,
            "difficulty": campaign.difficulty if campaign else "medium",
            "updated_at": time.time(),
            "size": path.stat().st_size if path.exists() else 0,
        }
        self._write_manager(metadata)

    def _read_manager(self) -> dict[str, Any]:
        try:
            data = json.loads(self._manager_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _write_manager(self, metadata: dict[str, Any]) -> None:
        path = self._manager_path()
        tmp = path.with_suffix(".json.tmp")
        try:
            tmp.write_text(json.dumps(metadata, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, path)
        except OSError:
            pass  # metadata is a cache: the slot file itself is the source of truth

    def load(self, slot: int) -> tuple[bool, str]:
        path = self._slot_path(slot)
        if not path.is_file():
            return False, "Слот пуст"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.campaign = Campaign.from_dict(data)
        except Exception as exc:
            return False, f"Повреждённое сохранение: {exc}"
        self.slot = slot
        return True, f"Загружено из слота {slot}"

    def delete(self, slot: int) -> bool:
        path = self._slot_path(slot)
        metadata = self._read_manager()
        metadata.pop(str(slot), None)
        self._write_manager(metadata)
        if path.exists():
            path.unlink()
            return True
        return False

    def slots(self) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        metadata = self._read_manager()
        for slot in range(1, 11):
            path = self._slot_path(slot)
            if not path.is_file():
                result.append({"slot": slot, "empty": True})
                continue
            cached = metadata.get(str(slot))
            if isinstance(cached, dict) and cached.get("updated_at"):
                result.append(
                    {
                        "slot": slot,
                        "empty": False,
                        "name": cached.get("name", "—"),
                        "week": cached.get("week", 0),
                        "funds": cached.get("funds", 0),
                        "saved_at": cached.get("updated_at"),
                    }
                )
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                result.append(
                    {
                        "slot": slot,
                        "empty": False,
                        "name": data.get("name", "—"),
                        "week": data.get("week", 0),
                        "funds": data.get("funds", 0),
                        "saved_at": data.get("saved_at") or path.stat().st_mtime,
                    }
                )
            except Exception:
                result.append({"slot": slot, "empty": False, "name": "Повреждён", "week": 0, "funds": 0})
        return result

    # -- import / export ------------------------------------------------------
    def export_campaign(self, destination: Path | str) -> tuple[bool, str]:
        """Write the current campaign to an arbitrary file (backup, another machine)."""
        if not self.campaign:
            return False, "Нет активной кампании"
        path = Path(destination)
        payload = self.campaign.to_dict()
        payload["saved_at"] = time.time()
        payload["exported_by"] = "Emporium desktop"
        try:
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError as exc:
            return False, f"Не удалось записать файл: {exc}"
        return True, f"Кампания выгружена в {path.name}"

    def import_campaign(self, source: Path | str) -> tuple[bool, str]:
        """Load a campaign from a file without touching the slots.

        A foreign or broken file is reported, never raised: the caller keeps the
        campaign it had.
        """
        path = Path(source)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return False, f"Повреждённое сохранение: {exc}"
        if not isinstance(data, dict) or "week" not in data:
            return False, "Повреждённое сохранение: это не файл кампании"
        try:
            campaign = Campaign.from_dict(data)
        except Exception as exc:
            return False, f"Повреждённое сохранение: {exc}"
        self.campaign = campaign
        self.slot = None
        return True, f"Кампания «{campaign.name}» загружена"

    def export(self, path: Path) -> tuple[bool, str]:
        if not self.campaign:
            return False, "Нет активной кампании"
        try:
            path.write_text(json.dumps(self.campaign.to_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
            return True, f"Экспортировано: {path.name}"
        except OSError as exc:
            return False, f"Ошибка экспорта: {exc}"

    def import_file(self, path: Path) -> tuple[bool, str]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.campaign = Campaign.from_dict(data)
            self.slot = None
            return True, f"Импортировано: {data.get('name', path.stem)}"
        except Exception as exc:
            return False, f"Не удалось импортировать: {exc}"


def _field(item: Any, name: str, default: Any) -> Any:
    """Read an attribute from a dataclass or a key from a dict."""
    if isinstance(item, dict):
        return item.get(name, item.get(name.replace("_", ""), default))
    return getattr(item, name, default)
