"""All desktop screens for 2.0.0.

A tab returns rows/dicts and then draws them with the shared widgets, so the
same data can be asserted in tests without a Tk window (`view_*` helpers).
"""
from __future__ import annotations

import time
import tkinter as tk
from tkinter import ttk
from typing import Callable

from emporium_core.project.desktop import preferences
from emporium_core.project.desktop.service import (
    DIFFICULTIES,
    VENUES,
    money,
)
from emporium_core.engines.building_materials import (
    EXEMPT_CONSTRUCTION_IDS,
    MATERIAL_CATALOG,
    format_requirements,
    material_by_id,
    required_materials,
)
from emporium_core.engines.school import SCHOOL_COURSES, SCHOOL_COURSE_BY_ID
from emporium_core.project.ui import theme
from emporium_core.project.ui.app import EmporiumApp, TabView
from emporium_core.project.ui.theme import ACCENT, ACCENT_TEXT, BORDER, CARD, DIM, MUTED, PANEL, PANEL_HI, TEXT
from emporium_core.project.ui.widgets import Avatar, Card, DataTable, Modal, Pager, StatTile, progress_bar

KIND_LABEL = {"women": "Ж", "men": "М", "trans": "Т"}
HEALTH_COLOUR = {"Pristine": theme.GREEN, "Good": theme.GREEN, "Fair": ACCENT, "Poor": theme.RED, "Critical": theme.RED}


def region_name(region_id: str) -> str:
    from emporium_core.character_factory import REGIONS

    for region in REGIONS:
        if region.id == region_id:
            return region.name
    return (region_id or "—").split("_", 1)[-1].replace("_", " ").title()


def health_colour(level: str) -> str:
    return HEALTH_COLOUR.get(level, MUTED)


# --- dashboard -----------------------------------------------------------------


class DashboardTab(TabView):
    icon = "dashboard"

    def build(self) -> None:
        t = self.t
        wrap = tk.Frame(self, bg=theme.BG)
        wrap.pack(fill="both", expand=True, padx=18, pady=16)
        tk.Label(wrap, text="Командный центр", bg=theme.BG, fg=TEXT, font=t.fonts.h1, anchor="w").pack(fill="x")

        tiles = tk.Frame(wrap, bg=theme.BG)
        tiles.pack(fill="x", pady=(10, 14))
        self.tiles: dict[str, StatTile] = {}
        specs = [
            ("funds", "Казна"),
            ("net", "Недельный итог"),
            ("roster", "Ростер"),
            ("pool", "На рынке"),
            ("reputation", "Репутация"),
        ]
        for index, (key, label) in enumerate(specs):
            tile = StatTile(tiles, t, label, "—")
            tile.grid(row=0, column=index, sticky="nsew", padx=(0, 10))
            tiles.columnconfigure(index, weight=1, uniform="tiles")
            self.tiles[key] = tile

        columns = tk.Frame(wrap, bg=theme.BG)
        columns.pack(fill="both", expand=True)
        columns.columnconfigure(0, weight=1, uniform="cols")
        columns.columnconfigure(1, weight=1, uniform="cols")
        columns.rowconfigure(0, weight=1)
        left = Card(columns, t, "Отчёт последней недели")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.report_box = tk.Frame(left.content, bg=theme.BG)
        self.report_box.pack(fill="both", expand=True)

        right = Card(columns, t, "Заведения")
        right.grid(row=0, column=1, sticky="nsew")
        self.venues_box = tk.Frame(right.content, bg=theme.BG)
        self.venues_box.pack(fill="both", expand=True)

        actions = tk.Frame(wrap, bg=theme.BG)
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="Следующая неделя", style="Primary.TButton",
                   command=self.app.next_week).pack(side="left")
        ttk.Button(actions, text="Сохранить", style="Ghost.TButton",
                   command=self.app.save_current).pack(side="left", padx=8)
        ttk.Button(actions, text="Новая кампания", style="Ghost.TButton",
                   command=self.app.open_new_game).pack(side="left")

    def refresh(self) -> None:
        campaign = self.campaign
        if campaign is None:
            return
        report = campaign.last_report()
        self.tiles["funds"].update_value(money(campaign.funds))
        if report:
            colour = theme.GREEN if report.net >= 0 else theme.RED
            sign = "+" if report.net >= 0 else "−"
            self.tiles["net"].update_value(f"{sign}{money(abs(report.net))}", f"неделя {report.week}", colour)
        else:
            self.tiles["net"].update_value("—", "нет отчётов")
        self.tiles["roster"].update_value(str(len(campaign.roster)))
        self.tiles["pool"].update_value(str(len(campaign.market_pool)))
        self.tiles["reputation"].update_value(f"{campaign.reputation:.0f}")

        for child in self.report_box.winfo_children():
            child.destroy()
        if report is None:
            tk.Label(self.report_box, text="Первая неделя ещё не завершена.", bg=theme.BG, fg=MUTED,
                     font=self.t.fonts.body, anchor="w").pack(fill="x")
        else:
            for key, value in report.revenue_rows():
                self._report_row(f"Доход · {key}", money(value), theme.GREEN)
            for key, value in report.expense_rows():
                self._report_row(f"Расход · {key}", f"−{money(value)}", theme.RED)
            self._report_row("Итог недели", f"{'+' if report.net >= 0 else '−'}{money(abs(report.net))}",
                             theme.GREEN if report.net >= 0 else theme.RED, bold=True)

        for child in self.venues_box.winfo_children():
            child.destroy()
        for venue, (name, capacity) in VENUES.items():
            members = campaign.venue_members(venue)
            row = tk.Frame(self.venues_box, bg=theme.BG)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=name, bg=theme.BG, fg=TEXT, font=self.t.fonts.body, anchor="w").pack(side="left")
            tk.Label(row, text=f"{len(members)} / {capacity}", bg=theme.BG, fg=ACCENT_TEXT,
                     font=self.t.fonts.money).pack(side="right")
            progress_bar(row, self.t, len(members), capacity,
                         theme.GREEN if len(members) < capacity else ACCENT).pack(side="right", padx=8)

    def _report_row(self, label: str, value: str, colour: str, bold: bool = False) -> None:
        row = tk.Frame(self.report_box, bg=theme.BG)
        row.pack(fill="x", pady=2)
        font = self.t.fonts.body_b if bold else self.t.fonts.body
        tk.Label(row, text=label, bg=theme.BG, fg=TEXT if bold else MUTED, font=font, anchor="w").pack(side="left")
        tk.Label(row, text=value, bg=theme.BG, fg=colour, font=self.t.fonts.money).pack(side="right")


# --- market --------------------------------------------------------------------


class MarketTab(TabView):
    icon = "market"

    def build(self) -> None:
        t = self.t
        head = tk.Frame(self, bg=theme.BG)
        head.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(head, text="Глобальный рынок", bg=theme.BG, fg=TEXT, font=t.fonts.h1).pack(side="left")
        self.count_label = tk.Label(head, text="", bg=theme.BG, fg=MUTED, font=t.fonts.body)
        self.count_label.pack(side="left", padx=14)

        ttk.Button(head, text="Сгенерировать профили", style="Ghost.TButton",
                   command=self.generate).pack(side="right")

        self.venue_var = tk.StringVar(value=VENUES[list(VENUES)[0]][0])
        combo = ttk.Combobox(
            head,
            textvariable=self.venue_var,
            state="readonly",
            width=22,
            values=[name for name, _ in VENUES.values()],
            font=t.fonts.body,
        )
        combo.pack(side="right", padx=10)
        tk.Label(head, text="Принять в:", bg=theme.BG, fg=MUTED, font=t.fonts.micro).pack(side="right")

        board = Card(self, t, "Профили на рынке", scroll=True)
        board.pack(fill="both", expand=True, padx=18, pady=(0, 10))
        self.grid_box = tk.Frame(board.content, bg=theme.BG)
        self.grid_box.pack(fill="both", expand=True)
        self.pager = Pager(self, t, lambda _page: self.render_page(), per_page=8)
        self.pager.pack(anchor="center", pady=(0, 12))

    # -- data -----------------------------------------------------------------
    def generate(self) -> None:
        self.app.service.regenerate_pool(8)
        self.app.refresh_all()
        self.app.toast.show("Добавлено 8 профилей", theme.GREEN)

    def _venue_key(self) -> str:
        label = self.venue_var.get()
        for key, (name, _) in VENUES.items():
            if name == label:
                return key
        return list(VENUES)[0]

    def refresh(self) -> None:
        pool = self.campaign.market_pool if self.campaign else []
        self.count_label.configure(text=f"Предложений: {len(pool)}")
        self.pager.configure_pages(len(pool))
        self.render_page()

    def render_page(self) -> None:
        for child in self.grid_box.winfo_children():
            child.destroy()
        if self.campaign is None:
            return
        cards = self.pager.slice(self.campaign.market_pool)
        if not cards:
            tk.Label(self.grid_box, text="Профилей нет — нажмите «Сгенерировать профили».",
                     bg=theme.BG, fg=MUTED, font=self.t.fonts.body, anchor="w").pack(fill="x", pady=20)
            return
        columns = 4
        for index, char in enumerate(cards):
            self._card(self.grid_box, char, index // columns, index % columns)
        for col in range(columns):
            self.grid_box.columnconfigure(col, weight=1, uniform="market")

    def _card(self, parent: tk.Misc, char, row: int, column: int) -> None:
        t = self.t
        box = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        box.grid(row=row, column=column, padx=6, pady=6, sticky="nsew")

        avatar = Avatar(box, t, size=104, bg=CARD)
        avatar.pack(pady=(12, 6))
        avatar.set(getattr(char, "image", ""), char.name, getattr(char, "gender", "women"))

        name_row = tk.Frame(box, bg=CARD)
        name_row.pack(fill="x", padx=10)
        badge = tk.Label(name_row, text=KIND_LABEL.get(char.gender, char.gender), bg=PANEL_HI, fg=ACCENT,
                         font=t.fonts.micro_b, padx=5)
        badge.pack(side="right")
        tk.Label(name_row, text=char.name, bg=CARD, fg=TEXT, font=t.fonts.body_b,
                 anchor="w").pack(side="left", fill="x", expand=True)

        tk.Label(box, text=region_name(char.region), bg=CARD, fg=MUTED, font=t.fonts.micro,
                 anchor="w").pack(fill="x", padx=10)
        tk.Label(box, text=char.role or "—", bg=CARD, fg=DIM, font=t.fonts.micro, anchor="w").pack(fill="x", padx=10)

        stats = tk.Frame(box, bg=CARD)
        stats.pack(fill="x", padx=10, pady=(6, 2))
        for label, value in (
            ("Возраст", char.age),
            ("Навык", char.skill),
            ("Лояльность", f"{char.loyalty:.0f}"),
            ("Покорность", f"{char.submission:.0f}"),
        ):
            cell = tk.Frame(stats, bg=CARD)
            cell.pack(side="left", expand=True, fill="x")
            tk.Label(cell, text=label, bg=CARD, fg=DIM, font=t.fonts.micro, anchor="w").pack(fill="x")
            tk.Label(cell, text=str(value), bg=CARD, fg=TEXT, font=t.fonts.money_small, anchor="w").pack(fill="x")

        tk.Label(box, text=money(char.price), bg=CARD, fg=ACCENT_TEXT, font=t.fonts.money,
                 anchor="w").pack(fill="x", padx=10, pady=(4, 2))

        venue_key = self._venue_key()
        free = self.campaign.free_slots(venue_key)
        button = ttk.Button(box, text="Принять в «%s»" % VENUES[venue_key][0] if free else "Мест нет",
                            style="Primary.TButton", command=lambda c=char: self.buy(c))
        button.pack(fill="x", padx=10, pady=(2, 10))
        if not free:
            button.state(["disabled"])

    def buy(self, char) -> None:
        ok, message = self.app.service.hire(char.id, self._venue_key())
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        self.app.refresh_all()


class MaterialsStoreTab(TabView):
    """Магазин стройматериалов: bought goods go straight to the warehouse."""

    icon = "supply"

    def build(self) -> None:
        t = self.t
        head = tk.Frame(self, bg=theme.BG)
        head.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(head, text="Магазин стройматериалов", bg=theme.BG, fg=TEXT, font=t.fonts.h1).pack(side="left")
        self.stock_label = tk.Label(head, text="", bg=theme.BG, fg=MUTED, font=t.fonts.body)
        self.stock_label.pack(side="left", padx=14)
        tk.Label(head, text="Кол-во:", bg=theme.BG, fg=MUTED, font=t.fonts.micro).pack(side="right")
        self.qty_var = tk.StringVar(value="10")
        ttk.Spinbox(head, from_=1, to=9999, textvariable=self.qty_var, width=6,
                    font=t.fonts.body).pack(side="right", padx=(4, 10))

        board = Card(self, t, "Товары для строительства", scroll=True)
        board.pack(fill="both", expand=True, padx=18, pady=(0, 10))
        self.grid_box = tk.Frame(board.content, bg=theme.BG)
        self.grid_box.pack(fill="both", expand=True)
        self.pager = Pager(self, t, lambda _page: self.render_page(), per_page=8)
        self.pager.pack(anchor="center", pady=(0, 12))

    def _quantity(self) -> int:
        try:
            return max(1, int(float(self.qty_var.get())))
        except (TypeError, ValueError):
            return 1

    def refresh(self) -> None:
        units = self.app.service.warehouse_units()
        self.stock_label.configure(text=f"На складе: {units} ед.")
        self.pager.configure_pages(len(MATERIAL_CATALOG))
        self.render_page()

    def render_page(self) -> None:
        for child in self.grid_box.winfo_children():
            child.destroy()
        columns = 4
        for index, good in enumerate(self.pager.slice(list(MATERIAL_CATALOG))):
            self._card(self.grid_box, good, index // columns, index % columns)
        for col in range(columns):
            self.grid_box.columnconfigure(col, weight=1, uniform="store")

    def _card(self, parent: tk.Misc, good, row: int, column: int) -> None:
        t = self.t
        box = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        box.grid(row=row, column=column, padx=6, pady=6, sticky="nsew")
        name_row = tk.Frame(box, bg=CARD)
        name_row.pack(fill="x", padx=10, pady=(10, 0))
        badge = tk.Label(name_row, text=good.category, bg=PANEL_HI, fg=ACCENT, font=t.fonts.micro_b, padx=5)
        badge.pack(side="right")
        tk.Label(name_row, text=good.name, bg=CARD, fg=TEXT, font=t.fonts.body_b,
                 anchor="w").pack(side="left", fill="x", expand=True)
        tk.Label(box, text=good.description, bg=CARD, fg=MUTED, font=t.fonts.micro, anchor="w",
                 justify="left", wraplength=210).pack(fill="x", padx=10, pady=(2, 4))
        tk.Label(box, text=f"{money(good.price)} / {good.unit}", bg=CARD, fg=ACCENT_TEXT,
                 font=t.fonts.money_small, anchor="w").pack(fill="x", padx=10)
        have = int(self.campaign.warehouse.get(good.id, 0)) if self.campaign else 0
        tk.Label(box, text=f"На складе: {have} {good.unit}", bg=CARD, fg=DIM, font=t.fonts.micro,
                 anchor="w").pack(fill="x", padx=10, pady=(0, 4))
        ttk.Button(box, text="Купить на склад", style="Primary.TButton",
                   command=lambda g=good.id: self.buy(g)).pack(fill="x", padx=10, pady=(2, 10))

    def buy(self, material_id: str) -> None:
        ok, message = self.app.service.buy_materials(material_id, self._quantity())
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        self.app.refresh_all()


class WarehouseTab(TabView):
    """Склад: stock on hand and what each building needs."""

    icon = "buildings"

    def build(self) -> None:
        t = self.t
        head = tk.Frame(self, bg=theme.BG)
        head.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(head, text="Склад стройматериалов", bg=theme.BG, fg=TEXT, font=t.fonts.h1).pack(side="left")
        self.summary = tk.Label(head, text="", bg=theme.BG, fg=MUTED, font=t.fonts.body)
        self.summary.pack(side="left", padx=14)
        ttk.Button(head, text="В магазин", style="Ghost.TButton",
                   command=lambda: self.app.show_tab("materials_store")).pack(side="right")

        body = tk.Frame(self, bg=theme.BG)
        body.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        body.columnconfigure(0, weight=1, uniform="wh")
        body.columnconfigure(1, weight=1, uniform="wh")
        body.rowconfigure(0, weight=1)
        left = Card(body, t, "Остатки")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.stock_table = DataTable(left.content, t, [("item", "Товар", 220), ("qty", "Кол-во", 90),
                                                       ("unit", "Ед.", 80)], height=20)
        self.stock_table.pack(fill="both", expand=True)
        right = Card(body, t, "Строительство и склад")
        right.grid(row=0, column=1, sticky="nsew")
        self.build_table = DataTable(right.content, t, [("name", "Объект", 200), ("need", "Нужно", 300),
                                                        ("status", "Статус", 260)], height=13,
                                     on_select=self._select_building)
        self.build_table.pack(fill="both", expand=True)
        ttk.Button(right.content, text="Построить / улучшить", style="Primary.TButton",
                   command=self.build_selected).pack(anchor="w", pady=(8, 0))
        self._selected: str | None = None

    def _select_building(self, iid: str) -> None:
        try:
            index = int(iid.lstrip("r"))
        except ValueError:
            return
        self._selected = self._rows[index][0] if 0 <= index < len(self._rows) else None

    def refresh(self) -> None:
        campaign = self.campaign
        if campaign is None:
            return
        stock_rows = []
        for material_id, amount in sorted(campaign.warehouse.items(), key=lambda kv: -kv[1]):
            if amount <= 0:
                continue
            good = material_by_id(material_id)
            stock_rows.append((good.name if good else material_id, amount, good.unit if good else "ед."))
        self.stock_table.set_rows(stock_rows)

        self._rows: list[tuple[str, str, str]] = []
        for building_id, name in _BUILDINGS_ORDER:
            if building_id in EXEMPT_CONSTRUCTION_IDS:
                continue
            level = int(campaign.building_levels.get(building_id, 0))
            weeks = int(campaign.building_work_weeks.get(building_id, 0))
            need = required_materials(building_id, level + 1)
            if weeks > 0:
                status = f"Строится: {weeks} нед."
            elif _max_level(building_id) and level >= _max_level(building_id):
                status = "Максимальный уровень"
            else:
                allowed, reason = self.app.service.building_ready(building_id)
                status = ("Можно строить" if allowed else "Заблокировано") + f" · {reason}"
            self._rows.append((name, format_requirements(need), status))
        self.build_table.set_rows(self._rows)

        units = self.app.service.warehouse_units()
        self.summary.configure(
            text=f"остаток: {units} ед. · без материалов строятся только дом удовольствий, салон красоты и стрип-клуб"
        )

    def build_selected(self) -> None:
        if not self._selected:
            self.app.toast.show("Выберите объект в списке", theme.RED)
            return
        building_id = next((bid for bid, name in _BUILDINGS_ORDER if name == self._selected), None)
        if not building_id:
            return
        ok, message = self.app.service.build(building_id)
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        self._selected = None
        self.app.refresh_all()


# --- venues --------------------------------------------------------------------


class VenueTab(TabView):
    icon = "venue"

    def __init__(self, master: tk.Misc, app: EmporiumApp, venue: str) -> None:
        self.venue = venue
        super().__init__(master, app)

    @property
    def title(self) -> str:
        return VENUES[self.venue][0]

    def build(self) -> None:
        t = self.t
        head = tk.Frame(self, bg=theme.BG)
        head.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(head, text=self.title, bg=theme.BG, fg=TEXT, font=t.fonts.h1).pack(side="left")
        self.capacity_label = tk.Label(head, text="", bg=theme.BG, fg=MUTED, font=t.fonts.body)
        self.capacity_label.pack(side="left", padx=14)
        ttk.Button(head, text="← Отозвать в кадры", style="Ghost.TButton",
                   command=self.recall_selected).pack(side="right")

        board = Card(self, t, "Персонал", scroll=True)
        board.pack(fill="both", expand=True, padx=18, pady=(0, 10))
        self.grid_box = tk.Frame(board.content, bg=theme.BG)
        self.grid_box.pack(fill="both", expand=True)
        self.pager = Pager(self, t, lambda _p: self.render_page(), per_page=8)
        self.pager.pack(pady=(0, 12))
        self._selected: str | None = None

    def refresh(self) -> None:
        campaign = self.campaign
        if campaign is None:
            return
        members = campaign.venue_members(self.venue)
        self.capacity_label.configure(text=f"{len(members)} / {campaign.capacity(self.venue)}")
        self.pager.configure_pages(len(members))
        self.render_page()

    def render_page(self) -> None:
        for child in self.grid_box.winfo_children():
            child.destroy()
        if self.campaign is None:
            return
        members = self.campaign.venue_members(self.venue)
        if not members:
            tk.Label(self.grid_box, text="Пока никого. Примите профиль из «Глобального рынка».",
                     bg=theme.BG, fg=MUTED, font=self.t.fonts.body, anchor="w").pack(fill="x", pady=12)
            return
        for index, char in enumerate(self.pager.slice(members)):
            self._row(self.grid_box, char, index)
        for col in range(4):
            self.grid_box.columnconfigure(col, weight=1, uniform="venue")

    def _row(self, parent: tk.Misc, char, index: int) -> None:
        t = self.t
        box = tk.Frame(parent, bg=CARD if index % 2 == 0 else PANEL, highlightthickness=1,
                       highlightbackground=BORDER)
        box.grid(row=index // 4, column=index % 4, padx=6, pady=6, sticky="nsew")
        parent.columnconfigure(index % 4, weight=1)
        avatar = Avatar(box, t, size=112, bg=CARD if index % 2 == 0 else PANEL)
        avatar.pack(padx=10, pady=(10, 6))
        avatar.set(getattr(char, "image", ""), char.name, getattr(char, "gender", "women"))
        tk.Label(box, text=char.name, bg=box["bg"], fg=TEXT, font=t.fonts.body_b, anchor="w").pack(fill="x", padx=10)
        tk.Label(box, text=f"{region_name(char.region)} · {char.age}",
                 bg=box["bg"], fg=MUTED, font=t.fonts.micro, anchor="w").pack(fill="x", padx=10)
        bars = tk.Frame(box, bg=box["bg"])
        bars.pack(fill="x", padx=10, pady=(6, 4))
        for label, value, colour in (
            ("навык", float(char.skill), theme.BLUE),
            ("лояльность", float(char.loyalty), theme.VIOLET),
            ("здоровье", float(char.exactHealth), health_colour(char.healthLevel)),
        ):
            line = tk.Frame(bars, bg=box["bg"])
            line.pack(fill="x", pady=1)
            tk.Label(line, text=label, bg=box["bg"], fg=DIM, font=t.fonts.micro, width=10, anchor="w").pack(side="left")
            progress_bar(line, t, value, 100, colour).pack(side="left", fill="x", expand=True)
        btn = ttk.Button(box, text="Отозвать", style="Ghost.TButton", command=lambda c=char: self.recall(c))
        btn.pack(fill="x", padx=10, pady=(2, 10))

    def recall(self, char) -> None:
        ok, message = self.app.service.dismiss(char.id)
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        self.app.refresh_all()

    def recall_selected(self) -> None:
        if not self.campaign:
            return
        members = self.campaign.venue_members(self.venue)
        if not members:
            self.app.toast.show("В заведении никого нет", theme.RED)
            return

        modal = Modal(self.app, self.t, "Отозвать в кадры", "Выберите профиль на карточках и нажмите «Отозвать».")
        return modal


# --- staff ---------------------------------------------------------------------


class StaffTab(TabView):
    icon = "staff"

    def build(self) -> None:
        t = self.t
        head = tk.Frame(self, bg=theme.BG)
        head.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(head, text="Сотрудники", bg=theme.BG, fg=TEXT, font=t.fonts.h1).pack(side="left")
        self.slots_label = tk.Label(head, text="", bg=theme.BG, fg=MUTED, font=t.fonts.body)
        self.slots_label.pack(side="left", padx=14)
        ttk.Button(head, text="Купить место найма", style="Primary.TButton",
                   command=self.buy_slot).pack(side="right")

        body = tk.Frame(self, bg=theme.BG)
        body.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        body.columnconfigure(0, weight=1, uniform="staff")
        body.columnconfigure(1, weight=1, uniform="staff")
        body.rowconfigure(0, weight=1)
        left = Card(body, t, "В штате")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.team = DataTable(left.content, t, [("name", "Имя", 180), ("specialty", "Специальность", 160),
                                               ("skill", "Навык", 70), ("wage", "Оклад/нед", 110)], height=16)
        self.team.pack(fill="both", expand=True)

        right = Card(body, t, "Кандидаты")
        right.grid(row=0, column=1, sticky="nsew")
        self.candidates = DataTable(right.content, t, [("name", "Имя", 180), ("specialty", "Специальность", 160),
                                                      ("skill", "Навык", 70), ("wage", "Оклад/нед", 110)],
                                    height=16, on_select=self._select_candidate)
        self.candidates.pack(fill="both", expand=True)
        ttk.Button(right.content, text="Нанять выбранного", style="Primary.TButton",
                   command=self.hire_selected).pack(anchor="w", pady=(8, 0))
        self._selected_index: int | None = None

    def refresh(self) -> None:
        campaign = self.campaign
        if campaign is None:
            return
        self.slots_label.configure(text=f"занято {len(campaign.employees)} / {campaign.hiring_slots} мест")
        self.team.set_rows(
            [
                (_f(e, "name"), _f(e, "specialty"), _f(e, "skill"), money(_f(e, "weekly_wage", 0)))
                for e in campaign.employees
            ]
        )
        self.candidates.set_rows(
            [
                (_f(e, "name"), _f(e, "specialty"), _f(e, "skill"), money(_f(e, "weekly_wage", 0)))
                for e in campaign.employee_candidates
            ]
        )

    def _select_candidate(self, iid: str) -> None:
        self._selected_index = int(iid.lstrip("r")) if iid.startswith("r") else None

    def hire_selected(self) -> None:
        if self._selected_index is None:
            self.app.toast.show("Выберите кандидата в списке", theme.RED)
            return
        ok, message = self.app.service.hire_employee(self._selected_index)
        self._selected_index = None
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        self.app.refresh_all()

    def buy_slot(self) -> None:
        ok, message = self.app.service.buy_hiring_slot()
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        self.app.refresh_all()


# --- pool ----------------------------------------------------------------------


class PoolTab(TabView):
    icon = "pool"

    def build(self) -> None:
        t = self.t
        head = tk.Frame(self, bg=theme.BG)
        head.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(head, text="Кадры", bg=theme.BG, fg=TEXT, font=t.fonts.h1).pack(side="left")
        self.count = tk.Label(head, text="", bg=theme.BG, fg=MUTED, font=t.fonts.body)
        self.count.pack(side="left", padx=14)
        ttk.Button(head, text="Сгенерировать 8", style="Ghost.TButton",
                   command=self.generate).pack(side="right")

        self.table_card = Card(self, t, "Все профили")
        self.table_card.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        self.table = DataTable(
            self.table_card.content,
            t,
            [
                ("name", "Имя", 200),
                ("gender", "Пол", 60),
                ("region", "Регион", 230),
                ("age", "Возраст", 80),
                ("skill", "Навык", 70),
                ("loyalty", "Лояльность", 90),
                ("price", "Цена", 110),
            ],
            height=20,
        )
        self.table.pack(fill="both", expand=True)

    def generate(self) -> None:
        self.app.service.regenerate_pool(8)
        self.app.refresh_all()
        self.app.toast.show("Добавлено 8 профилей", theme.GREEN)

    def refresh(self) -> None:
        if not self.campaign:
            return
        rows = [
            (
                c.name,
                KIND_LABEL.get(c.gender, c.gender),
                region_name(c.region),
                c.age,
                c.skill,
                f"{c.loyalty:.0f}",
                money(c.price),
            )
            for c in self.campaign.market_pool
        ]
        self.count.configure(text=f"профилей: {len(rows)}")
        self.table.set_rows(rows)


# --- generic data tabs ---------------------------------------------------------


class FinancesTab(TabView):
    icon = "finance"

    def build(self) -> None:
        t = self.t
        tk.Label(self, text="Финансы", bg=theme.BG, fg=TEXT, font=t.fonts.h1, anchor="w").pack(
            fill="x", padx=18, pady=(16, 8)
        )
        tiles = tk.Frame(self, bg=theme.BG)
        tiles.pack(fill="x", padx=18)
        self.tiles: dict[str, StatTile] = {}
        for index, key in enumerate(("funds", "net", "week", "difficulty")):
            tile = StatTile(tiles, t, {"funds": "Казна", "net": "Последний итог", "week": "Неделя",
                                       "difficulty": "Сложность"}[key], "—")
            tile.grid(row=0, column=index, sticky="nsew", padx=(0, 10))
            tiles.columnconfigure(index, weight=1)
            self.tiles[key] = tile
        card = Card(self, t, "История недель", scroll=True)
        card.pack(fill="both", expand=True, padx=18, pady=16)
        self.table = DataTable(card.content, t, [("week", "Неделя", 80), ("income", "Доход", 120),
                                                 ("expenses", "Расходы", 120), ("net", "Итог", 120),
                                                 ("treasury", "Казна", 130)], height=14)
        self.table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        if not self.campaign:
            return
        c = self.campaign
        self.tiles["funds"].update_value(money(c.funds))
        report = c.last_report()
        self.tiles["net"].update_value(
            f"{'+' if report and report.net >= 0 else '−'}{money(abs(report.net))}" if report else "—"
        )
        self.tiles["week"].update_value(str(c.week))
        self.tiles["difficulty"].update_value(DIFFICULTIES.get(c.difficulty, ("—", 0))[0])
        self.table.set_rows(
            [
                (r.week, money(sum(r.revenue.values())), money(sum(r.expenses.values())),
                 f"{'+' if r.net >= 0 else '−'}{money(abs(r.net))}", money(r.treasury_after))
                for r in reversed(c.reports)
            ]
        )


class RegionsTab(TabView):
    icon = "regions"

    def build(self) -> None:
        tk.Label(self, text="Глобальные регионы", bg=theme.BG, fg=TEXT, font=self.t.fonts.h1,
                 anchor="w").pack(fill="x", padx=18, pady=(16, 8))
        card = Card(self, self.t, "Спрос, рейтинг и цена")
        card.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        self.table = DataTable(card.content, self.t, [("region", "Регион", 280), ("demand", "Спрос", 90),
                                                     ("standing", "Рейтинг", 90), ("price", "Цена за 10 000", 140)],
                               height=18)
        self.table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        if not self.campaign:
            return
        rows = [
            (region_name(key), f"{value:.2f}", f"{self.campaign.market_standing.get(key, 50):.0f}",
             money(self.campaign.market_price(10_000, key)))
            for key, value in sorted(self.campaign.market_demand.items())
        ]
        self.table.set_rows(rows)


class SavesTab(TabView):
    icon = "saves"
    requires_campaign = False

    def build(self) -> None:
        t = self.t
        head = tk.Frame(self, bg=theme.BG)
        head.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(head, text="Сохранения", bg=theme.BG, fg=TEXT, font=t.fonts.h1).pack(side="left")
        tk.Label(head, text="10 слотов · автосейв в слот 1", bg=theme.BG, fg=MUTED,
                 font=t.fonts.micro).pack(side="left", padx=14)
        # Import/export work with files, not slots: the ten slots stay untouched.
        ttk.Button(head, text="Загрузить из файла…", style="Ghost.TButton",
                   command=self.import_campaign).pack(side="right")
        ttk.Button(head, text="Выгрузить в файл…", style="Ghost.TButton",
                   command=self.export_campaign).pack(side="right", padx=8)
        card = Card(self, t, "Слоты")
        card.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        self.list = tk.Frame(card.content, bg=theme.BG)
        self.list.pack(fill="both", expand=True)

    def refresh(self) -> None:
        for child in self.list.winfo_children():
            child.destroy()
        for info in self.app.service.slots():
            row = tk.Frame(self.list, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
            row.pack(fill="x", pady=3)
            title = f"Слот {info['slot']:02d}"
            detail = (
                f"{info.get('name', '—')} · неделя {info.get('week', 0)} · "
                f"{money(info.get('funds', 0))} · {time.strftime('%d.%m %H:%M', time.localtime(info.get('saved_at', 0)))}"
                if not info.get("empty")
                else "пусто"
            )
            box = tk.Frame(row, bg=CARD)
            box.pack(side="left", fill="x", expand=True, padx=12, pady=8)
            tk.Label(box, text=title, bg=CARD, fg=TEXT, font=self.t.fonts.body_b, anchor="w").pack(fill="x")
            tk.Label(box, text=detail, bg=CARD, fg=MUTED, font=self.t.fonts.micro, anchor="w").pack(fill="x")
            ttk.Button(row, text="Загрузить", style="Primary.TButton",
                       command=lambda s=info["slot"]: self.load(s)).pack(side="right", padx=(0, 10))
            ttk.Button(row, text="Сохранить", style="Ghost.TButton",
                       command=lambda s=info["slot"]: self.save(s)).pack(side="right", padx=6)
            if not info.get("empty"):
                ttk.Button(row, text="Удалить", style="Danger.TButton",
                           command=lambda s=info["slot"]: self.delete(s)).pack(side="right", padx=6)

    def save(self, slot: int) -> None:
        if self.app.service.campaign is None:
            self.app.toast.show("Нет активной кампании", theme.RED)
            return
        ok, message = self.app.service.save(slot)
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        self.app.refresh_all()

    # -- import / export ------------------------------------------------------
    def export_campaign(self) -> None:
        """Write the running campaign to a file the player picks."""
        from tkinter import filedialog

        if self.app.service.campaign is None:
            self.app.toast.show("Нет активной кампании", theme.RED)
            return
        name = self.app.service.campaign.name.replace(" ", "_")
        target = filedialog.asksaveasfilename(
            parent=self.app,
            title="Выгрузить кампанию",
            defaultextension=".json",
            initialfile=f"{name}.emporium.json",
            filetypes=[("Кампания Эмпориума", "*.json"), ("Все файлы", "*.*")],
        )
        if not target:
            return
        ok, message = self.app.service.export_campaign(target)
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)

    def import_campaign(self) -> None:
        """Open a campaign file without touching the ten slots."""
        from tkinter import filedialog

        source = filedialog.askopenfilename(
            parent=self.app,
            title="Загрузить кампанию из файла",
            filetypes=[("Кампания Эмпориума", "*.json"), ("Все файлы", "*.*")],
        )
        if not source:
            return
        ok, message = self.app.service.import_campaign(source)
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        if ok:
            self.app.views.clear()
            self.app.active_tab = None
            self.app.show_tab("dashboard")
        self.app.refresh_all()

    def load(self, slot: int) -> None:
        ok, message = self.app.service.load(slot)
        if ok:
            self.app.views.clear()
            self.app.active_tab = None
            self.app.show_tab("dashboard")
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        self.app.refresh_all()

    def delete(self, slot: int) -> None:
        Modal.confirm(
            self.app,
            self.t,
            "Удалить сохранение?",
            f"Слот {slot:02d} будет удалён без возможности восстановления.",
            lambda: (self.app.service.delete(slot), self.app.refresh_all()),
        )


class SettingsTab(TabView):
    icon = "settings"
    requires_campaign = False

    def build(self) -> None:
        t = self.t
        tk.Label(self, text="Настройки", bg=theme.BG, fg=TEXT, font=t.fonts.h1, anchor="w").pack(
            fill="x", padx=18, pady=(16, 8)
        )
        card = Card(self, t, "Приложение")
        card.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        self.autosave = tk.BooleanVar(value=self.app.autosave)
        ttk.Checkbutton(card.content, text="Автосохранение после каждых N недель (слот 1)",
                        variable=self.autosave, command=self._toggle).pack(anchor="w", pady=4)

        # Autosave interval: stored in settings.json, applied without a restart.
        interval = tk.Frame(card.content, bg=theme.BG)
        interval.pack(anchor="w", pady=(2, 8))
        tk.Label(interval, text="Интервал автосейва (недель):", bg=theme.BG, fg=MUTED,
                 font=t.fonts.body).pack(side="left")
        self.interval = tk.StringVar(value=str(self.app.settings.autosave_every_weeks))
        ttk.Spinbox(interval, from_=1, to=52, width=4, textvariable=self.interval,
                    command=self._apply).pack(side="left", padx=(6, 0))

        quality = tk.Frame(card.content, bg=theme.BG)
        quality.pack(anchor="w", pady=(2, 8))
        tk.Label(quality, text="Качество портретов:", bg=theme.BG, fg=MUTED, font=t.fonts.body).pack(side="left")
        self.quality = tk.StringVar(value=self.app.settings.portrait_quality)
        box = ttk.Combobox(quality, textvariable=self.quality, state="readonly", width=10,
                           values=list(preferences.PORTRAIT_QUALITIES))
        box.pack(side="left", padx=(6, 0))
        box.bind("<<ComboboxSelected>>", lambda _e: self._apply())

        tk.Label(card.content, text=f"Масштаб Windows: {self.app.theme.scale * 100:.0f}%",
                 bg=theme.BG, fg=MUTED, font=t.fonts.body).pack(anchor="w", pady=(12, 2))
        tk.Label(card.content, text="Шрифты: Segoe UI Variable · числа: Cascadia Mono",
                 bg=theme.BG, fg=MUTED, font=t.fonts.micro).pack(anchor="w")
        tk.Label(card.content, text="Портреты: assets/portraits (JPEG baseline)",
                 bg=theme.BG, fg=MUTED, font=t.fonts.micro).pack(anchor="w", pady=(2, 2))
        tk.Label(card.content, text=f"Настройки: {preferences.settings_path()}",
                 bg=theme.BG, fg=DIM, font=t.fonts.micro).pack(anchor="w", pady=(0, 12))
        ttk.Button(card.content, text="Новая кампания", style="Primary.TButton",
                   command=self.app.open_new_game).pack(anchor="w")

    def refresh(self) -> None:
        """Pick up settings changed elsewhere (window restore sets autosave)."""
        self.autosave.set(bool(self.app.autosave))
        self.interval.set(str(self.app.settings.autosave_every_weeks))
        self.quality.set(self.app.settings.portrait_quality)

    def _toggle(self) -> None:
        self.app.autosave = bool(self.autosave.get())
        self._apply()

    def _apply(self) -> None:
        """Persist what the form shows; the shell keeps the same `Settings` object."""
        settings = self.app.settings
        settings.autosave = bool(self.autosave.get())
        try:
            settings.autosave_every_weeks = max(1, min(52, int(float(self.interval.get()))))
        except (TypeError, ValueError):
            settings.autosave_every_weeks = 1
        settings.portrait_quality = self.quality.get()
        ok = preferences.save_settings(settings)
        self.app.toast.show(
            "Настройки сохранены" if ok else "Не удалось записать настройки",
            theme.GREEN if ok else theme.RED,
        )


class LogTab(TabView):
    icon = "log"

    def build(self) -> None:
        tk.Label(self, text="Журнал", bg=theme.BG, fg=TEXT, font=self.t.fonts.h1, anchor="w").pack(
            fill="x", padx=18, pady=(16, 8)
        )
        card = Card(self, self.t, "События кампании", scroll=True)
        card.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        self.text = tk.Text(card.content, bg=CARD, fg=TEXT, insertbackground=ACCENT, relief="flat",
                            font=self.t.fonts.body, wrap="word", height=20)
        self.text.pack(fill="both", expand=True)
        self.text.configure(state="disabled")

    def refresh(self) -> None:
        if not self.campaign:
            return
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for line in reversed(self.campaign.log[-200:]):
            self.text.insert("end", line + "\n")
        self.text.configure(state="disabled")


class HospitalTab(TabView):
    icon = "hospital"

    def build(self) -> None:
        t = self.t
        tk.Label(self, text="Больница", bg=theme.BG, fg=TEXT, font=t.fonts.h1, anchor="w").pack(
            fill="x", padx=18, pady=(16, 8)
        )
        card = Card(self, t, "Профили, которым нужна помощь")
        card.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        self.table = DataTable(card.content, t, [("name", "Имя", 220), ("health", "Здоровье", 100),
                                                 ("level", "Состояние", 120), ("exhaustion", "Усталость", 100)],
                               height=18)
        self.table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        if not self.campaign:
            return
        rows = [
            (c.name, f"{c.exactHealth:.0f}%", c.healthLevel, f"{c.exactExhaustion:.0f}%")
            for c in sorted(self.campaign.roster, key=lambda c: c.exactHealth)
            if c.exactHealth < 80 or c.exactExhaustion > 40
        ]
        if not rows:
            rows = [("Все в порядке", "—", "здоровье 80%+", "усталость 40%-")]
        self.table.set_rows(rows)


class CalendarTab(TabView):
    icon = "calendar"

    def build(self) -> None:
        t = self.t
        tk.Label(self, text="Календарь", bg=theme.BG, fg=TEXT, font=t.fonts.h1, anchor="w").pack(
            fill="x", padx=18, pady=(16, 8)
        )
        self.card = Card(self, t, "Журнал недель")
        self.card.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        self.list = tk.Frame(self.card.content, bg=theme.BG)
        self.list.pack(fill="both", expand=True)

    def refresh(self) -> None:
        for child in self.list.winfo_children():
            child.destroy()
        if not self.campaign:
            return
        for report in reversed(self.campaign.reports[-12:]):
            row = tk.Frame(self.list, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=f"Неделя {report.week}", bg=CARD, fg=ACCENT_TEXT,
                     font=self.t.fonts.money, width=12, anchor="w").pack(side="left", padx=10, pady=6)
            colour = theme.GREEN if report.net >= 0 else theme.RED
            tk.Label(row, text=f"{'+' if report.net >= 0 else '−'}{money(abs(report.net))}",
                     bg=CARD, fg=colour, font=self.t.fonts.money).pack(side="right", padx=10)
            tk.Label(row, text="; ".join(report.log) or "—", bg=CARD, fg=MUTED, font=self.t.fonts.micro,
                     anchor="w").pack(side="left", fill="x", expand=True)


# --- policy --------------------------------------------------------------------


POLICIES: list[tuple[str, str, str, bool]] = [
    ("no_fun_outside", "Без утех вне брака", "Утехи только с супругом; неженатые теряют доход.", False),
    ("min_age", "Минимальный возраст 18+", "Всегда включено, снизить нельзя.", True),
    ("milk_barn_cheese", "Сыроварня в доильне", "Перерабатывает часть молока в сыр.", False),
    ("public_punishment", "Публичные наказания", "Поднимают дисциплину и доход, если есть аудитория.", False),
    ("hire_outsiders", "Наём чужаков", "Разрешает брать сотрудников из кастрюли на рынке.", True),
    ("night_curfew", "Комендантский час", "Гости не покидают базу после полуночи, -1 доверие.", False),
]


class PolicyTab(TabView):
    icon = "policies"

    def build(self) -> None:
        t = self.t
        tk.Label(self, text="Политики базы", bg=theme.BG, fg=TEXT, font=t.fonts.h1, anchor="w").pack(
            fill="x", padx=18, pady=(16, 4)
        )
        tk.Label(self, text="Действуют со следующей недели и сохраняются в кампании.", bg=theme.BG, fg=MUTED,
                 font=t.fonts.micro, anchor="w").pack(fill="x", padx=18)
        card = Card(self, t, "Правила")
        card.pack(fill="both", expand=True, padx=18, pady=(10, 16))
        self.vars: dict[str, tk.BooleanVar] = {}
        for key, title, description, locked in POLICIES:
            row = tk.Frame(card.content, bg=theme.BG, highlightthickness=1, highlightbackground=BORDER)
            row.pack(fill="x", pady=3)
            var = tk.BooleanVar(value=locked or key in self._active())
            self.vars[key] = var
            check = ttk.Checkbutton(row, text=title, variable=var, command=self._save)
            check.pack(side="left", padx=10, pady=8)
            if locked:
                check.state(["disabled"])
            tk.Label(row, text=description, bg=theme.BG, fg=MUTED, font=t.fonts.micro, anchor="w").pack(
                side="left", padx=8, fill="x", expand=True
            )

    def _active(self) -> set[str]:
        if not self.campaign:
            return set()
        return set(getattr(self.app, "policies", []))

    def _save(self) -> None:
        self.app.policies = [key for key, var in self.vars.items() if var.get()]
        self.app.toast.show("Политика сохранена", theme.GREEN)


# --- help ----------------------------------------------------------------------


class HelpTab(TabView):
    icon = "help"
    requires_campaign = False

    SHORTCUTS = [
        ("Ctrl+N", "Новая кампания"),
        ("Ctrl+S", "Сохранить в текущий слот"),
        ("Ctrl+Enter", "Следующая неделя"),
        ("Ctrl+B", "Свернуть сайдбар"),
        ("F5", "Обновить экран"),
        ("Esc", "Закрыть диалог"),
    ]

    def build(self) -> None:
        t = self.t
        tk.Label(self, text="Справка", bg=theme.BG, fg=TEXT, font=t.fonts.h1, anchor="w").pack(
            fill="x", padx=18, pady=(16, 8)
        )
        wrap = tk.Frame(self, bg=theme.BG)
        wrap.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        wrap.columnconfigure(0, weight=1, uniform="help")
        wrap.columnconfigure(1, weight=1, uniform="help")
        wrap.rowconfigure(0, weight=1)

        left = Card(wrap, t, "Как играть")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        steps = (
            "1. Кампания начинается на «Командном центре»: казна, ростстер, отчёт недели.",
            "2. На «Глобальном рынке» принимайте профили в заведения за деньги.",
            "3. В заведении видно навык и здоровье — отдавайте «Отозвать», если плохо.",
            "4. «Сотрудники» дают пассивные бонусы — преподаватель, охрана, врач.",
            "5. Кнопка «Следующая неделя →» считает доходы, зарплаты и затухание рынка.",
            "6. Сохранения — 10 слотов, автосейв в слот 1 после каждой недели.",
            "7. Портреты — из встроенного набора; профиль без картинки показывается инициалами.",
            "8. Служебные папки не трогайте: сохранения в %APPDATA%\\Emporium.",
        )
        for line in steps:
            tk.Label(left.content, text=line, bg=theme.BG, fg=TEXT, font=t.fonts.body, anchor="w",
                     justify="left", wraplength=380).pack(fill="x", pady=3)

        right = Card(wrap, t, "Горячие клавиши")
        right.grid(row=0, column=1, sticky="nsew")
        for keys, action in self.SHORTCUTS:
            row = tk.Frame(right.content, bg=theme.BG)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=keys, bg=PANEL_HI, fg=ACCENT_TEXT, font=t.fonts.money_small, padx=8,
                     pady=2).pack(side="left")
            tk.Label(row, text=action, bg=theme.BG, fg=MUTED, font=t.fonts.body, anchor="w").pack(
                side="left", padx=10, fill="x", expand=True
            )


# --- school -------------------------------------------------------------------


class SchoolTab(TabView):
    """Школа обучения: enroll roster members on a course and watch the weeks count.

    The engine (`emporium_core.engines.school`) owns the course catalogue, the
    enrolment rules and the weekly tick; the screen only shows them and asks the
    service to start or cancel a course.
    """

    icon = "school"

    def build(self) -> None:
        t = self.t
        head = tk.Frame(self, bg=theme.BG)
        head.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(head, text="Школа обучения", bg=theme.BG, fg=TEXT, font=t.fonts.h1).pack(side="left")
        self.summary = tk.Label(head, text="", bg=theme.BG, fg=MUTED, font=t.fonts.body)
        self.summary.pack(side="left", padx=14)

        body = tk.Frame(self, bg=theme.BG)
        body.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        body.columnconfigure(0, weight=1, uniform="school")
        body.columnconfigure(1, weight=1, uniform="school")
        body.rowconfigure(0, weight=1)

        courses = Card(body, t, "Курсы")
        courses.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.course_table = DataTable(
            courses.content, t,
            [("name", "Курс", 200), ("weeks", "Недель", 70), ("fee", "Взнос/нед", 110)],
            height=8, on_select=lambda _iid: None,
        )
        self.course_table.pack(fill="x", expand=False)
        for course in SCHOOL_COURSES:
            card = tk.Frame(courses.content, bg=theme.BG)
            card.pack(fill="x", pady=(8, 0))
            tk.Label(card, text=course.name, bg=theme.BG, fg=TEXT, font=t.fonts.body_b,
                     anchor="w").pack(fill="x")
            tk.Label(card, text=course.short_description, bg=theme.BG, fg=MUTED, font=t.fonts.micro,
                     anchor="w", justify="left", wraplength=320).pack(fill="x")
            tk.Label(card, text=f"{course.duration_weeks} нед · взнос {money(course.weekly_fee)}/нед · "
                                f"навык +{course.skill_reward}", bg=theme.BG, fg=DIM,
                     font=t.fonts.micro, anchor="w").pack(fill="x")

        enrolled = Card(body, t, "Учатся")
        enrolled.grid(row=0, column=1, sticky="nsew")
        self.enrol_table = DataTable(
            enrolled.content, t,
            [("name", "Ученик", 170), ("course", "Курс", 150), ("week", "Неделя", 70),
             ("left", "Осталось", 90)],
            height=12, on_select=self._select_enrolment,
        )
        self.enrol_table.pack(fill="both", expand=True)
        actions = tk.Frame(enrolled.content, bg=theme.BG)
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="Записать", style="Primary.TButton",
                   command=self._enroll).pack(side="left")
        ttk.Button(actions, text="Отчислить", style="Ghost.TButton",
                   command=self._cancel).pack(side="left", padx=8)
        self._selected: str | None = None

    def refresh(self) -> None:
        campaign = self.campaign
        if campaign is None:
            return
        self.course_table.set_rows(
            [(c.name, c.duration_weeks, money(c.weekly_fee)) for c in SCHOOL_COURSES]
        )
        enrolments = self.app.service.school_enrolments()
        by_id = {c.id: c for c in campaign.roster}
        rows = []
        for enrolment in enrolments:
            character = by_id.get(enrolment.characterId)
            course = SCHOOL_COURSE_BY_ID.get(enrolment.courseId)
            rows.append(
                (
                    character.name if character else "—",
                    course.name if course else enrolment.courseId,
                    enrolment.weeksAttended,
                    max(0, (course.duration_weeks if course else 0) - enrolment.weeksAttended),
                )
            )
        self.enrol_table.set_rows(rows)
        self._enrolment_ids = [e.characterId for e in enrolments]
        self.summary.configure(
            text=f"учатся {len(enrolments)} · сотрудников {len(campaign.employees)} · "
                 f"ростер {len(campaign.roster)}"
        )

    def _select_enrolment(self, iid: str) -> None:
        try:
            index = int(iid.lstrip("r"))
        except ValueError:
            self._selected = None
            return
        ids = getattr(self, "_enrolment_ids", [])
        self._selected = ids[index] if 0 <= index < len(ids) else None

    def _enroll(self) -> None:
        """Enroll the first idle roster member on the basic course."""
        ok, message = self.app.service.enroll_in_school(SCHOOL_COURSES[0].id)
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        self.app.refresh_all()

    def _cancel(self) -> None:
        if not self._selected:
            self.app.toast.show("Выберите ученика в списке", theme.RED)
            return
        ok, message = self.app.service.cancel_school_enrolment(self._selected)
        self.app.toast.show(message, theme.GREEN if ok else theme.RED)
        self._selected = None
        self.app.refresh_all()


# --- registry ------------------------------------------------------------------


def _f(item, name: str, default: str = "—"):
    if isinstance(item, dict):
        return item.get(name, item.get(name.replace("_", ""), default))
    return getattr(item, name, default)


def _max_level(building_id: str) -> int:
    from emporium_core.engines.buildings import get_building_definition

    try:
        return int(get_building_definition(building_id).max_level)  # type: ignore[arg-type]
    except ValueError:
        return 0


def _building_rows() -> list[tuple[str, str]]:
    from emporium_core.engines.buildings import BUILDING_DEFINITIONS

    rows = [(d.id, d.name) for d in BUILDING_DEFINITIONS]
    rows.extend((venue_id, VENUES[venue_id][0]) for venue_id in EXEMPT_CONSTRUCTION_IDS if venue_id in VENUES)
    return rows


_BUILDINGS_ORDER: list[tuple[str, str]] = _building_rows()


def _venue_factory(venue: str) -> Callable[[tk.Misc, EmporiumApp], TabView]:
    return lambda master, app: VenueTab(master, app, venue)


REGISTRY: dict[str, Callable[[tk.Misc, EmporiumApp], TabView]] = {
    "dashboard": lambda m, a: DashboardTab(m, a),
    "market": lambda m, a: MarketTab(m, a),
    # Web ids (seganedurov2.github.io) with the Flask-era names kept as aliases by
    # `emporium_core.project.ui.navigation.LEGACY_ALIASES`.
    "roster": _venue_factory("pleasure_house"),
    "strip_club": _venue_factory("strip_club"),
    "salon": _venue_factory("beauty_salon"),
    "buildings": lambda m, a: WarehouseTab(m, a),
    "hiring": lambda m, a: PoolTab(m, a),
    "staff": lambda m, a: StaffTab(m, a),
    "finances": lambda m, a: FinancesTab(m, a),
    "regions": lambda m, a: RegionsTab(m, a),
    "hospital": lambda m, a: HospitalTab(m, a),
    "school": lambda m, a: SchoolTab(m, a),
    "saves": lambda m, a: SavesTab(m, a),
    "settings": lambda m, a: SettingsTab(m, a),
    "log": lambda m, a: LogTab(m, a),
    "decrees": lambda m, a: PolicyTab(m, a),
    "help": lambda m, a: HelpTab(m, a),
}

# One entry per web tab that still has no screen. Every ported engine gets a screen;
# this table names what is missing for the rest, by web id.
REASONS: dict[str, str] = {
    "global_market": "Глобальный рынок: нужен экран спроса/рейтинга по регионам поверх market_economy.",
    "region_profiles": "Профили регионов: карточки регионов (население, цена, опасность) в работе.",
    "pleasure_house_prisoners": "Пленники ДУ: нужен экран поверх prisoner_narrative.",
    "trait_chats": "Чаты по чертам: экран поверх prisoner_narrative и trait-событий.",
    "school_kindergarten": "Школа и детский сад: детский сад не имеет движка.",
    "correction_center": "Центр коррекции: движок correction есть, экран в работе.",
    "self_development": "Центр саморазвития: движок self_development есть, экран в работе.",
    "facilities_staff": "Отдел кадров: раздача по постам зданий в работе.",
    "auction_house": "Аукционный дом: движок auction_house есть, экран в работе.",
    "board": "Совет директоров: движки hierarchy/administrator есть, экран в работе.",
    "slave_market": "Рынок пленных: движок slave_contracts есть, экран в работе.",
    "supply_contracts": "Поставки пленных: движок slave_contracts + supply_risk есть, экран в работе.",
    "contracts": "VIP-контракты: движок contracts есть, экран в работе.",
    "caravans": "Караваны: движок caravan_raids есть, экран в работе.",
    "capture_ops": "Захват: движок capture_ops есть, экран в работе.",
    "rest_zone": "Зона отдыха: движок rest_zone есть, экран в работе.",
    "security_service": "Служба безопасности: движок threat_analysis есть, экран в работе.",
    "bdsm_room": "БДСМ-комната: экран поверх arena.match и prisoner_narrative.",
    "race": "Ипподром: движок race есть (golden-фикстуры зелёные), экран в работе.",
    "wasteland": "Пустошь: экран поверх events/expansion_events.",
    "meta": "Достижения: движок meta_progress есть, экран в работе.",
    "bondage_arena": "Bondage Arena: движок match_scoreboard/weapons есть, экран в работе.",
    "arena_career": "Карьера на арене: движок arena.career есть, экран в работе.",
    "arena_management": "Управление ареной: движок arena.career есть, экран в работе.",
    "training_grounds": "Тренировочные площадки: движок arena.weapons есть, экран в работе.",
    "arena_spectator": "Зритель / Реплеи: движок arena.replay_store есть, экран в работе.",
}
