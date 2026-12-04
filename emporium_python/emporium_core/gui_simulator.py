"""Tkinter GUI for the headless Emporium core.

A dependency-free desktop window (standard library only) that drives the ported
engines: set a seed / horizon / treasury, press Run, and watch a deterministic
multi-week simulation.

Layout:
  * a **form** bar (seed, weeks, treasury, reputation) plus scenario buttons
    that pre-fill the form;
  * a **metric strip** with six cards (treasury, net total, reputation, goal,
    market pool, achievements);
  * a **chart** with net-income bars, a treasury line and a hover/click tooltip;
  * three **tabs** (forms): "График", "Недели" (table) and "Журнал" (log).

Run with:  python -m emporium_core.gui
"""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass, field
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from typing import Any

from emporium_core.currency import format_money
from emporium_core.engines import buildings as bld
from emporium_core.engines import market_improvements as mi
from emporium_core.engines import meta_progress as mp
from emporium_core.engines import rest_zone as rz
from emporium_core.engines import slave_contracts as sc
from emporium_core.engines.game import refreshMarketPool
from emporium_core.game_types import WeeklyFinanceReport
from emporium_core.rng import create_seeded_random

DEFAULT_SEED = 20261128
DEFAULT_WEEKS = 8
DEFAULT_TREASURY = 120_000.0
DEFAULT_REPUTATION = 50.0

MAX_WEEKS = 52

# Palette shared by the chart, the cards and the log tags.
BG = "#0b1120"
PANEL = "#111c33"
GRID = "#243b60"
TEXT = "#e2e8f0"
MUTED = "#94a3b8"
POSITIVE = "#22c55e"
NEGATIVE = "#ef4444"
ACCENT = "#38bdf8"
GOLD = "#fbbf24"

# (label, seed, weeks, treasury, reputation) — one-click scenarios.
SCENARIOS: list[tuple[str, int, int, float, float]] = [
    ("Старт", 20261128, 8, 120_000, 50),
    ("Банкротство", 7, 12, 4_000, 20),
    ("Долгий забег", 42, 52, 250_000, 60),
    ("Империя", 2027, 40, 1_000_000, 85),
]


@dataclass(slots=True)
class WeekResult:
    week: int
    contract_title: str
    quantity: int
    price_per_head: float
    revenue: float
    expenses: float
    net: float
    market: str | None
    priority: str | None
    treasury_after: float = 0.0
    newly: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Simulation:
    weeks: list[WeekResult]
    treasury: float
    reputation: float
    goal: str
    market_pool: int
    buildings: int
    rest_seats: int

    @property
    def net_total(self) -> float:
        return sum(week.net for week in self.weeks)

    @property
    def achievements(self) -> list[str]:
        seen: list[str] = []
        for week in self.weeks:
            for achievement in week.newly:
                if achievement not in seen:
                    seen.append(achievement)
        return seen


def simulate(seed: int, weeks: int, treasury: float, reputation: float) -> Simulation:
    rng = create_seeded_random(seed).random
    meta = mp.create_initial_meta_progress()
    buildings = bld.create_initial_buildings()
    rest = rz.create_rest_zone_state()
    pool = refreshMarketPool([], random=rng)

    results: list[WeekResult] = []
    for week in range(1, weeks + 1):
        contract = sc.generateSlaveContract("market", week=week, random=rng)
        offer = mi.generateMarketImprovementRequest(
            mi.MarketImprovementContext(week=week, funds=treasury, marketImprovements={}, lastWeeklyReport=None)
        )
        revenue = round(contract.pricePerHead * contract.quantityWanted * 0.4)
        expenses = round(contract.pricePerHead * 0.1 + 500)
        net = revenue - expenses
        treasury += net
        reputation = min(100.0, reputation + 1)

        report = WeeklyFinanceReport(
            week=week,
            revenue={"contracts": float(revenue)},
            expenses={"wages": float(expenses)},
            netIncome=float(net),
            treasuryAfter=treasury,
        )
        meta = mp.apply_weekly_stats(
            meta, report,
            mp.WeeklyStatsDelta(caravansDispatched=1, caravansCompleted=1, slavesAcquired=contract.quantityWanted),
        )
        snapshot = mp.build_snapshot(mp.CampaignBuildInput(
            week=week, funds=treasury, reputation=reputation, isBankrupt=treasury < 0,
            roster=[], employees=[], auxiliaryBuildings=list(buildings), dependents=[],
        ))
        _, newly = mp.evaluate_achievements(meta, snapshot)
        results.append(WeekResult(
            week=week, contract_title=contract.title, quantity=contract.quantityWanted,
            price_per_head=contract.pricePerHead, revenue=revenue, expenses=expenses, net=net,
            market=offer.description if offer else None,
            priority=offer.priority if offer else None,
            treasury_after=treasury,
            newly=list(newly),
        ))

    final_snapshot = mp.build_snapshot(mp.CampaignBuildInput(
        week=weeks, funds=treasury, reputation=reputation, isBankrupt=treasury < 0,
        roster=[], employees=[], auxiliaryBuildings=list(buildings), dependents=[],
    ))
    goal = mp.check_campaign_goal(final_snapshot, meta)
    return Simulation(results, treasury, reputation, goal, len(pool), len(buildings), rest.seats)


# ---------------------------------------------------------------------------
# Pure drawing helpers (no Tk state) — unit-testable without a display.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Bar:
    x0: float
    y0: float
    x1: float
    y1: float
    positive: bool


def chart_bars(nets: list[float], width: float, height: float, pad: float = 10.0) -> list[Bar]:
    """Bar rectangles for the net-income chart, in canvas coordinates."""
    if not nets or width <= 0 or height <= 0:
        return []
    max_abs = max(1.0, max(abs(value) for value in nets))
    zero = height / 2
    span = max(1.0, zero - pad)
    slot = width / len(nets)
    bar_w = max(4.0, slot * 0.6)
    bars: list[Bar] = []
    for index, value in enumerate(nets):
        cx = slot * index + slot / 2
        bar_h = (abs(value) / max_abs) * span
        if value >= 0:
            bars.append(Bar(cx - bar_w / 2, zero - bar_h, cx + bar_w / 2, zero, True))
        else:
            bars.append(Bar(cx - bar_w / 2, zero, cx + bar_w / 2, zero + bar_h, False))
    return bars


def treasury_points(values: list[float], width: float, height: float, pad: float = 10.0) -> list[tuple[float, float]]:
    """(x, y) polyline for the treasury curve."""
    if len(values) < 2 or width <= 0 or height <= 0:
        return []
    low = min(values)
    high = max(values)
    spread = (high - low) or 1.0
    slot = width / (len(values) - 1)
    usable = height - pad * 2
    return [
        (slot * index, height - pad - ((value - low) / spread) * usable)
        for index, value in enumerate(values)
    ]


def goal_label(goal: str) -> str:
    return {"victory": "Победа", "defeat": "Поражение", "ongoing": "Кампания идёт"}.get(goal, goal)


def summarize(sim: Simulation) -> tuple[tuple[str, str, str], ...]:
    """(title, value, tone) cards for the metric strip."""
    return (
        ("Казна", format_money(sim.treasury), "accent"),
        ("Чистый итог", _signed(sim.net_total), "positive" if sim.net_total >= 0 else "negative"),
        ("Репутация", f"{sim.reputation:.0f}", "accent"),
        ("Цель", goal_label(sim.goal), "positive" if sim.goal == "victory" else "muted"),
        ("Рынок", f"{sim.market_pool} лотов", "muted"),
        ("Достижения", str(len(sim.achievements)), "gold"),
    )


def _signed(value: float) -> str:
    sign = "+" if value > 0 else "-" if value < 0 else ""
    return f"{sign}{format_money(abs(value))}"


TONE_COLORS = {
    "accent": ACCENT,
    "positive": POSITIVE,
    "negative": NEGATIVE,
    "muted": MUTED,
    "gold": GOLD,
}


# ---------------------------------------------------------------------------
# Window
# ---------------------------------------------------------------------------


class EmporiumGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Emporium — Python Core")
        self.geometry("1100x760")
        self.minsize(860, 600)
        self.configure(background=BG)

        self.seed_var = tk.StringVar(value=str(DEFAULT_SEED))
        self.weeks_var = tk.StringVar(value=str(DEFAULT_WEEKS))
        self.treasury_var = tk.StringVar(value=str(int(DEFAULT_TREASURY)))
        self.reputation_var = tk.StringVar(value=str(int(DEFAULT_REPUTATION)))
        self.summary_var = tk.StringVar(value="Готово к запуску.")
        self.tooltip_var = tk.StringVar(value="")

        self._sim: Simulation | None = None
        self._bars: list[Bar] = []

        self._style()
        self._build_header()
        self._build_form()
        self._build_cards()
        self._build_tabs()
        self._build_status()

    # -- construction ----------------------------------------------------

    def _style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:  # pragma: no cover - theme not available
            pass
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=PANEL, relief="flat")
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("Card.TLabel", background=PANEL, foreground=TEXT)
        style.configure("CardTitle.TLabel", background=PANEL, foreground=MUTED)
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 16, "bold"))
        style.configure("Subtitle.TLabel", background=BG, foreground=MUTED)
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(14, 6))
        style.configure("TButton", padding=(10, 4))
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, borderwidth=0)
        style.configure("Treeview.Heading", background="#1c2b4a", foreground=TEXT)

    def _build_header(self) -> None:
        header = ttk.Frame(self, padding=(14, 12, 14, 4))
        header.pack(side=tk.TOP, fill=tk.X)
        left = ttk.Frame(header)
        left.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(left, text="Emporium", style="Title.TLabel").pack(side=tk.LEFT)
        ttk.Label(left, text="   детерминированное ядро · Python", style="Subtitle.TLabel").pack(side=tk.LEFT)
        legend = ttk.Frame(header)
        legend.pack(side=tk.RIGHT)
        for color, label in ((POSITIVE, "прибыль"), (NEGATIVE, "убыток"), (ACCENT, "казна")):
            chip = tk.Frame(legend, background=color, width=12, height=12)
            chip.pack(side=tk.LEFT, padx=(10, 4))
            ttk.Label(legend, text=label, style="Subtitle.TLabel").pack(side=tk.LEFT)

    def _build_form(self) -> None:
        bar = ttk.Frame(self, padding=(14, 4, 14, 8))
        bar.pack(side=tk.TOP, fill=tk.X)
        fields = (
            ("Seed", self.seed_var, 12),
            ("Недель", self.weeks_var, 6),
            ("Казна", self.treasury_var, 10),
            ("Репутация", self.reputation_var, 6),
        )
        for label, var, width in fields:
            ttk.Label(bar, text=f"{label}:").pack(side=tk.LEFT)
            entry = ttk.Entry(bar, textvariable=var, width=width)
            entry.pack(side=tk.LEFT, padx=(4, 12))
            entry.bind("<Return>", lambda _event: self.on_run())
        ttk.Button(bar, text="Запустить", command=self.on_run).pack(side=tk.LEFT, padx=(6, 0))
        ttk.Button(bar, text="Случайный seed", command=self.on_random_seed).pack(side=tk.LEFT, padx=(6, 0))
        scenarios = ttk.Frame(self, padding=(14, 0, 14, 8))
        scenarios.pack(side=tk.TOP, fill=tk.X)
        ttk.Label(scenarios, text="Сценарии:", style="Subtitle.TLabel").pack(side=tk.LEFT, padx=(0, 8))
        for name, seed, weeks, treasury, reputation in SCENARIOS:
            ttk.Button(
                scenarios,
                text=name,
                command=lambda s=seed, w=weeks, t=treasury, r=reputation: self._load_scenario(int(s), int(w), float(t), float(r)),  # type: ignore[misc]
            ).pack(side=tk.LEFT, padx=(0, 6))

    def _build_cards(self) -> None:
        strip = ttk.Frame(self, padding=(14, 0, 14, 8))
        strip.pack(side=tk.TOP, fill=tk.X)
        self.card_values: list[tk.Label] = []
        for index, (title, _value, _tone) in enumerate(summarize(_empty_simulation())):
            card = ttk.Frame(strip, style="Card.TFrame", padding=(10, 8))
            card.grid(row=0, column=index, sticky="nsew", padx=(0, 8))
            strip.columnconfigure(index, weight=1, uniform="card")
            ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor=tk.W)
            value = tk.Label(
                card, text="—", background=PANEL, foreground=TEXT,
                font=("Segoe UI", 13, "bold"), anchor="w",
            )
            value.pack(anchor=tk.W, fill=tk.X)
            self.card_values.append(value)

    def _build_tabs(self) -> None:
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=14, pady=(0, 8))

        chart_tab = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(chart_tab, text="График")
        self.canvas = tk.Canvas(chart_tab, height=300, background=PANEL, highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda _event: self._redraw())
        self.canvas.bind("<Motion>", self._on_hover)
        self.canvas.bind("<Button-1>", self._on_hover)
        ttk.Label(chart_tab, textvariable=self.tooltip_var, style="Subtitle.TLabel").pack(anchor=tk.W, pady=(6, 0))

        table_tab = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(table_tab, text="Недели")
        columns = ("week", "contract", "people", "revenue", "expenses", "net", "treasury")
        self.table = ttk.Treeview(table_tab, columns=columns, show="headings", height=12)
        headings = {
            "week": ("#", 44),
            "contract": ("Контракт", 300),
            "people": ("Чел.", 60),
            "revenue": ("Доход", 120),
            "expenses": ("Расход", 120),
            "net": ("Итог", 120),
            "treasury": ("Казна", 140),
        }
        for key, (title, width) in headings.items():
            self.table.heading(key, text=title)
            self.table.column(key, width=width, anchor=tk.W if key == "contract" else tk.E)
        self.table.tag_configure("positive", foreground=POSITIVE)
        self.table.tag_configure("negative", foreground=NEGATIVE)
        self.table.pack(fill=tk.BOTH, expand=True)

        log_tab = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(log_tab, text="Журнал")
        self.log = ScrolledText(
            log_tab, height=14, wrap=tk.WORD, font=("Consolas", 9),
            background=PANEL, foreground=TEXT, insertbackground=TEXT, borderwidth=0,
        )
        self.log.pack(fill=tk.BOTH, expand=True)
        self.log.tag_configure("week", foreground=ACCENT, font=("Consolas", 10, "bold"))
        self.log.tag_configure("market", foreground=GOLD)
        self.log.tag_configure("achievement", foreground=POSITIVE)
        self.log.tag_configure("money", foreground=TEXT)
        self.log.configure(state=tk.DISABLED)

    def _build_status(self) -> None:
        ttk.Label(
            self, textvariable=self.summary_var, padding=(14, 6), anchor=tk.W, style="Subtitle.TLabel",
        ).pack(side=tk.BOTTOM, fill=tk.X)

    # -- actions ---------------------------------------------------------

    def on_random_seed(self) -> None:
        import random

        self.seed_var.set(str(random.randint(1, 999_999)))

    def _load_scenario(self, seed: int, weeks: int, treasury: float, reputation: float) -> None:
        self.seed_var.set(str(seed))
        self.weeks_var.set(str(weeks))
        self.treasury_var.set(str(int(treasury)))
        self.reputation_var.set(str(int(reputation)))
        self.on_run()

    def on_run(self) -> None:
        try:
            seed = int(self.seed_var.get())
            weeks = int(self.weeks_var.get())
            treasury = float(self.treasury_var.get())
            reputation = float(self.reputation_var.get())
        except ValueError:
            messagebox.showerror("Ошибка", "Проверьте числовые поля (seed, недели, казна, репутация).")
            return
        weeks = max(1, min(MAX_WEEKS, weeks))
        self.weeks_var.set(str(weeks))
        self._sim = simulate(seed, weeks, treasury, reputation)
        self._refresh_cards()
        self._refresh_table()
        self._refresh_log()
        self._redraw()
        self.summary_var.set(
            f"Казна: {format_money(self._sim.treasury)} · Репутация: {self._sim.reputation:.0f} · "
            f"Цель: {goal_label(self._sim.goal)} · Рынок: {self._sim.market_pool} · "
            f"Зданий: {self._sim.buildings} · Мест отдыха: {self._sim.rest_seats}"
        )

    # -- rendering -------------------------------------------------------

    def _refresh_cards(self) -> None:
        assert self._sim is not None
        for label, (_title, value, tone) in zip(self.card_values, summarize(self._sim)):
            label.configure(text=value, foreground=TONE_COLORS.get(tone, TEXT))

    def _refresh_table(self) -> None:
        assert self._sim is not None
        self.table.delete(*self.table.get_children())
        for week in self._sim.weeks:
            self.table.insert(
                "", tk.END,
                values=(
                    week.week, week.contract_title, week.quantity,
                    format_money(week.revenue), format_money(week.expenses),
                    _signed(week.net), format_money(week.treasury_after),
                ),
                tags=("positive" if week.net >= 0 else "negative",),
            )

    def _refresh_log(self) -> None:
        assert self._sim is not None
        self.log.configure(state=tk.NORMAL)
        self.log.delete("1.0", tk.END)
        for week in self._sim.weeks:
            self.log.insert(tk.END, f"Неделя {week.week}: {week.contract_title}\n", "week")
            self.log.insert(tk.END, f"  {week.quantity} чел. @ {format_money(week.price_per_head)}\n", "money")
            self.log.insert(
                tk.END,
                f"  +{format_money(week.revenue)} / -{format_money(week.expenses)}  = {_signed(week.net)}\n",
                "money",
            )
            if week.market:
                self.log.insert(tk.END, f"  рынок: {week.market} [{week.priority}]\n", "market")
            if week.newly:
                self.log.insert(tk.END, f"  ачивки: {', '.join(week.newly)}\n", "achievement")
            self.log.insert(tk.END, "\n")
        self.log.configure(state=tk.DISABLED)

    def _redraw(self) -> None:
        c = self.canvas
        c.delete("all")
        width = c.winfo_width() or 1000
        height = c.winfo_height() or 300
        if self._sim is None or not self._sim.weeks:
            c.create_text(
                width / 2, height / 2, text="Нажмите «Запустить», чтобы увидеть недели",
                fill=MUTED, font=("Segoe UI", 11),
            )
            return

        nets = [week.net for week in self._sim.weeks]
        self._bars = chart_bars(nets, width, height)
        zero = height / 2
        c.create_line(0, zero, width, zero, fill=GRID)

        for index, bar in enumerate(self._bars):
            color = POSITIVE if bar.positive else NEGATIVE
            c.create_rectangle(bar.x0, bar.y0, bar.x1, bar.y1, fill=color, outline="")
            slot = width / len(self._bars)
            c.create_text(
                slot * index + slot / 2, height - 10, text=str(index + 1),
                fill=MUTED, font=("Consolas", 8),
            )

        points = treasury_points([week.treasury_after for week in self._sim.weeks], width, height)
        if len(points) >= 2:
            flat: list[float] = []
            for x, y in points:
                flat.extend((x, y))
            c.create_line(*flat, fill=ACCENT, width=2, smooth=True)

        c.create_text(8, 10, text="чистая прибыль (столбцы) · казна (линия)", anchor=tk.NW, fill=MUTED)

    def _on_hover(self, event: Any) -> None:
        if not self._bars or self._sim is None:
            return
        for index, bar in enumerate(self._bars):
            if bar.x0 - 4 <= event.x <= bar.x1 + 4:
                week = self._sim.weeks[index]
                self.tooltip_var.set(
                    f"Неделя {week.week}: {week.contract_title} · {week.quantity} чел. · "
                    f"итог {_signed(week.net)} · казна {format_money(week.treasury_after)}"
                )
                return
        self.tooltip_var.set("")


def _empty_simulation() -> Simulation:
    return Simulation([], 0.0, 0.0, "ongoing", 0, 0, 0)


def main() -> None:
    EmporiumGUI().mainloop()


if __name__ == "__main__":
    main()
