"""Emporium — desktop client that mirrors the web app (seganedurov2.github.io).

Layout follows the site:

    ┌──────────────────────────────────────────────────────────────┐
    │ ░ NASA starfield background (static, drawn on canvas)        │
    │ ┌ 320px sidebar ──┐ ┌ 1fr content ────────────────────────┐  │
    │ │ EMPORIUM        │ │ Неделя N · Пн, 1 января · [Следующий │  │
    │ │ Командный центр │ │ день]                               │  │
    │ │ ┌ группа ─────┐ │ │ ┌ 7 дней недели с событиями ──────┐ │  │
    │ │ │ ⬛ Раздел   │ │ │ └─────────────────────────────────┘ │  │
    │ │ └─────────────┘ │ │ ┌ содержимое вкладки ─────────────┐ │  │
    │ └─────────────────┘ └─────────────────────────────────────┘  │
    └──────────────────────────────────────────────────────────────┘

The palette, the thin borders, the uppercase micro-labels and the glass cards
are taken from ``src/index.css`` of the web build, so the desktop window reads
as the same product rather than a debug tool.

Everything driven by engines is deterministic; the day cursor and the seed are
the only inputs. ``simulate`` (same import path as before) is still exported by
``emporium_core.gui_simulator``.

Run with:  python -m emporium_core.gui
"""

from __future__ import annotations

import random
import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass, field
from tkinter import ttk
from typing import Any, Callable

from emporium_core.calendar.day_calendar import (
    DAYS_PER_WEEK,
    WEEKDAY_SHORT,
    DayEvent,
    buildDaySchedule,
    campaignDateForDay,
    firstDayIndexOfWeek,
    formatCampaignDate,
    formatDayHeading,
)
from emporium_core.calendar.day_calendar_tabs import GameTabId
from emporium_core.campaign.campaign_script import actForWeek, evaluateScript
from emporium_core.currency import format_money
from emporium_core.rng import create_seeded_random
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

def load_image(path, size=None):
    if not PIL_AVAILABLE:
        return None
    try:
        img = Image.open(path)
        if size:
            img = img.resize(size)
        return ImageTk.PhotoImage(img)
    except Exception:
        return None

BG = "#020617"          # slate-950
BG_DEEP = "#03060b"     # .nasa-starfield background-color
PANEL = "#0f172a"       # slate-900 — sidebar
PANEL_HI = "#1e293b"    # slate-800 — hovered rows (slate-800/80)
CARD = "#0b1220"        # slate-900/90 panels
BORDER = "#1e293b"      # slate-800 borders
HAIRLINE = "#334155"    # slate-700 inner dividers
TEXT = "#f8fafc"        # slate-100
MUTED = "#94a3b8"       # slate-400
DIM = "#64748b"         # slate-500
ACCENT = "#fbbf24"      # amber-400 — active nav / primary
ACCENT_TEXT = "#fcd34d" # amber-300 — active nav label
ACCENT_DIM = "#d97706"  # amber-600
ACCENT_BG = "#1c1408"   # amber-400/10 over slate-900
SKY = "#7dd3fc"
RED = "#f87171"         # red-400
GREEN = "#34d399"       # emerald-400
AMBER = "#fbbf24"
BLUE = "#38bdf8"        # sky-400
VIOLET = "#a78bfa"

MONO = ("Cascadia Mono", 9)
MONO_B = ("Cascadia Mono", 9, "bold")
UI = ("Segoe UI", 9)
UI_B = ("Segoe UI", 9, "bold")
H1 = ("Segoe UI Semibold", 18)
H2 = ("Segoe UI Semibold", 13)
MICRO = ("Segoe UI", 8)

# Money is Cyrillic-prefixed ("БИН49236"); Consolas has no Cyrillic glyphs, so
# Tk falls back per character and the advance widths stop matching — the amount
# in the KAZNA card was the one row that looked narrow. Cascadia Mono ships
# with Windows 10+ and covers Cyrillic; ``money_font`` verifies at runtime.

def money_font(size: int = 12, bold: bool = True) -> tuple[str, int, str]:
    """A monospace family that can render Cyrillic (fallback: Segoe UI)."""
    return (MONEY_FAMILY, size, "bold" if bold else "normal")


MONEY_FAMILY = "Cascadia Mono"


def _pick_mono_family(root: tk.Misc) -> str:
    """First installed family that is fixed-width and covers Cyrillic."""
    import tkinter.font as tkfont

    available = set(tkfont.families(root))
    for candidate in ("Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Courier New"):
        if candidate not in available:
            continue
        font = tkfont.Font(root=root, family=candidate, size=12, weight="bold")
        if font.measure("Б") > 3 and font.measure("А") > 3:
            return candidate
    return "Segoe UI"

# ---------------------------------------------------------------------------
# Navigation — mirrors APP_NAVIGATION from src/appNavigation.ts
# ---------------------------------------------------------------------------

NAV_GROUPS: list[tuple[str, list[tuple[GameTabId, str, str]]]] = [
    (
        "Ядро",
        [
            ("dashboard", "Командный центр", "◉"),
            ("finances", "Финансы и займы", "$"),
            ("board", "Совет директоров", "⌂"),
            ("decrees", "Указы и приказы", "✱"),
            ("meta", "Достижения", "★"),
        ],
    ),
    (
        "Персонал и пленные",
        [
            ("roster", "Дом удовольствия", "♥"),
            ("pleasure_house_prisoners", "Пленники ДУ", "◈"),
            ("trait_chats", "Чаты по чертам", "▢"),
            ("strip_club", "Стрип-клуб", "✧"),
             ("market", "Биржа труда", "⇄"),
             ("global_market", "Глобальный рынок", "⇄"),
            ("slave_market", "Рынок пленных", "◍"),
            ("hiring", "Найм сотрудников", "+"),
            ("staff", "Персонал", "☰"),
            ("facilities_staff", "Отдел кадров", "▤"),
        ],
    ),
    (
        "Обучение и развитие",
        [
            ("school_kindergarten", "Школа и детсад", "✎"),
            ("school", "Школа обучения", "✏"),
            ("correction_center", "Центр коррекции", "✱"),
            ("self_development", "Саморазвитие", "◆"),
        ],
    ),
    (
        "Операции",
        [
            ("caravans", "Торговые караваны", "▣"),
            ("capture_ops", "Захват", "✖"),
            ("contracts", "VIP-контракты", "✉"),
            ("supply_contracts", "Поставки рабов", "▼"),
            ("auction_house", "Аукционный дом", "⚖"),
             ("regions", "Глобальные регионы", "◎"),
             ("region_profiles", "Профили регионов", "◎"),
        ],
    ),
    (
        "Инфраструктура",
        [
            ("buildings", "Здания", "▤"),
            ("hospital", "Больница", "✚"),
            ("rest_zone", "Зона отдыха", "☾"),
            ("salon", "Салон красоты", "✿"),
            ("bdsm_room", "БДСМ-комната", "◐"),
            ("security_service", "Служба безопасности", "⛨"),
        ],
    ),
    (
        "Арена",
        [
            ("bondage_arena", "Bondage Arena", "⊕"),
            ("arena_career", "Карьера на арене", "★"),
            ("arena_management", "Управление ареной", "⚑"),
            ("training_grounds", "Тренировки", "▦"),
            ("arena_spectator", "Зритель / Реплеи", "▶"),
            ("race", "Ипподром", "♞"),
            ("wasteland", "Пустошь", "▚"),
        ],
    ),
]

TAB_TITLES: dict[str, str] = {
    tab_id: title for _group, items in NAV_GROUPS for tab_id, title, _icon in items
}

# Per-tab one-liners shown under the title (same tone as the web app's subtitles).
TAB_HINTS: dict[str, str] = {
    "dashboard": "Сводка недели, календарь и ключевые показатели.",
    "finances": "Касса, расходы и недельные отчёты.",
    "board": "Стратегические решения и повестка совета.",
    "decrees": "Изданные указы и их действие на компанию.",
    "meta": "Достижения, цель кампании и рекорды.",
    "roster": "Пленники, их состояние и назначения.",
    "pleasure_house_prisoners": "Пленники, закреплённые за домом удовольствий.",
    "trait_chats": "Переговоры по чертам характера.",
    "strip_club": "Смена, выручка и VIP-визиты.",
    "market": "Глобальный рынок кандидатов.",
    "global_market": "Глобальный рынок всех регионов.",
    "region_profiles": "Профили и статистика по всем регионам.",
    "slave_market": "Региональные партии пленных.",
    "hiring": "Свободные ставки и кандидаты.",
    "staff": "Сотрудники, мораль и контракты.",
    "facilities_staff": "Распределение постов и дежурства.",
    "school_kindergarten": "Дети сотрудников: сад и начальная школа.",
    "school": "Обучение сотрудников и пленных.",
    "correction_center": "Исправительная работа и дисциплина.",
    "self_development": "Повышение квалификации.",
    "caravans": "Маршруты, караваны и нападения.",
    "capture_ops": "Операции захвата и отряды.",
    "contracts": "VIP-заказы и сроки сдачи.",
    "supply_contracts": "Заказы на пленных и региональные поставки.",
    "auction_house": "Лоты, ставки и история продаж.",
    "regions": "Спрос, влияние и доступные регионы.",
    "buildings": "Вспомогательные здания и ремонты.",
    "hospital": "Палаты, выписки и роды.",
    "rest_zone": "Отдых, восстановление и возвращение в строй.",
    "salon": "Процедуры и расписание салона.",
    "bdsm_room": "Исправительный центр и сессии.",
    "security_service": "Угрозы, защита и аудит.",
    "bondage_arena": "Матчи, режимы и карты.",
    "arena_career": "Ранг, сезон и челленджи.",
    "arena_management": "Турниры и расписание арены.",
    "training_grounds": "Тренировки и снаряжение.",
    "arena_spectator": "Реплеи и трансляции.",
    "race": "Заезды ипподрома.",
    "wasteland": "Сценарий кампании: акты и цели.",
}

EVENT_ICON = {
    "arrival": "⇩", "departure": "⇧", "raid": "!", "contract": "✉",
    "supply": "↓", "hospital": "+", "rest": "☾", "salon": "✿",
    "building": "▤", "wages": "$", "report": "▦", "deadline": "!",
}
EVENT_COLOR = {
    "info": MUTED, "success": GREEN, "warning": AMBER, "danger": RED,
}


# ---------------------------------------------------------------------------
# Demo campaign — a small deterministic state the tabs can render.
# ---------------------------------------------------------------------------

@dataclass
class Campaign:
    seed: int = 20261128
    week: int = 12
    day: int = 0                 # 0..6 inside the week
    funds: float = 120_000.0
    reputation: float = 50.0
    employees: int = 6
    roster: int = 3
    venues: int = 2
    deals: int = 18
    caravans: int = 1
    log: list[str] = field(default_factory=list)

    @property
    def day_index(self) -> int:
        return firstDayIndexOfWeek(self.week) + self.day

    @property
    def date(self):
        return campaignDateForDay(self.day_index)

    def snapshot(self) -> dict[str, Any]:
        """State shape ``buildDaySchedule`` reads."""
        return {
            "week": self.week,
            "funds": self.funds,
            "reputation": self.reputation,
            "employees": [],
            "roster": [],
            "caravans": [],
            "contracts": [],
            "hospital": {"patients": []},
            "restZone": {"placements": []},
        }


def advance_day(campaign: Campaign) -> Campaign:
    """Next day; rolls the week over after Sunday and runs a small tick."""
    if campaign.day + 1 >= DAYS_PER_WEEK:
        rng = create_seeded_random(campaign.seed + campaign.week)
        # SeededRandom only exposes one draw; scale it to [4000, 10000).
        income = 4_000 + int(rng() * 6_000)
        campaign.week += 1
        campaign.day = 0
        campaign.funds += income
        campaign.reputation = min(100.0, campaign.reputation + 1)
        campaign.log.append(f"Неделя {campaign.week}: +{format_money(income)} · репутация {campaign.reputation:.0f}")
    else:
        campaign.day += 1
    return campaign


# ---------------------------------------------------------------------------
# Widgets
# ---------------------------------------------------------------------------

class ThinScroll(tk.Canvas):
    """Slim custom scrollbar: a 3px thumb on a transparent track.

    ttk's scrollbar cannot be made to look like the site's hairline indicator:
    on the ``clam`` theme it paints a light trough and arrow buttons no style
    option removes. A canvas is 12 lines and looks right.
    """

    WIDTH = 8

    def __init__(self, master: Any, command: Callable[..., Any], **kw: Any) -> None:
        super().__init__(master, width=self.WIDTH, background=BG, highlightthickness=0, borderwidth=0, **kw)
        self._command = command
        self._first = 0.0
        self._last = 1.0
        self.bind("<Configure>", lambda _e: self._redraw())
        self.bind("<Button-1>", self._jump)
        self.bind("<B1-Motion>", self._jump)

    def set(self, first: Any, last: Any) -> None:
        self._first, self._last = float(first), float(last)
        self._redraw()

    def _redraw(self) -> None:
        self.delete("all")
        height = self.winfo_height() or 1
        if self._last - self._first >= 0.999:
            return  # everything fits: no thumb, exactly like the site
        top = self._first * height
        bottom = max(self._last * height, top + 18)
        self.create_rectangle(self.WIDTH - 3, top, self.WIDTH, bottom, fill=BORDER, outline="")

    def _jump(self, event: Any) -> None:
        height = self.winfo_height() or 1
        self._command("moveto", max(0.0, min(1.0, event.y / height - 0.05)))


class _Canvas(tk.Canvas):
    def __init__(self, master: Any, **kw: Any) -> None:
        kw.setdefault("background", BG)
        kw.setdefault("highlightthickness", 0)
        kw.setdefault("borderwidth", 0)
        super().__init__(master, **kw)


def _starfield(canvas: tk.Canvas, width: int, height: int) -> None:
    """Deterministic starfield — the site's .nasa-starfield layers."""
    canvas.create_rectangle(0, 0, width, height, fill=BG_DEEP, outline="")
    canvas.create_oval(
        -width * 0.25, height * 0.80, width * 0.85, height * 1.9,
        fill="#0b1a3d", outline="",
    )
    canvas.create_oval(
        width * 0.62, -height * 0.55, width * 1.45, height * 0.35,
        fill="#160f06", outline="",
    )
    rng = random.Random(7)
    for _ in range(260):
        x = rng.uniform(0, width)
        y = rng.uniform(0, height)
        size = rng.choice((1.0, 1.0, 1.0, 1.5, 2.0))
        shade = rng.choice(("#334155", "#475569", "#64748b", "#94a3b8", "#cbd5e1"))
        canvas.create_oval(x, y, x + size, y + size, fill=shade, outline="")
    for _ in range(16):
        x = rng.uniform(0, width)
        y = rng.uniform(0, height)
        canvas.create_oval(x, y, x + 1.6, y + 1.6, fill="#f1f5f9", outline="")


def _dark_titlebar(window: tk.Tk) -> None:
    """Dark caption bar on Windows 10/11 (kept for the native frame path)."""
    try:
        import ctypes

        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi
        hwnd = user32.GetParent(window.winfo_id()) or window.winfo_id()
        enabled = ctypes.c_int(1)
        for attribute in (20, 19):
            if dwmapi.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(enabled), ctypes.sizeof(enabled)
            ) == 0:
                break
        # COLORREF is 0x00BBGGRR.
        border = ctypes.c_uint32(0x1E2A44)
        dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(border), ctypes.sizeof(border))
        user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0027)  # NOMOVE|NOSIZE|NOZORDER|FRAMECHANGED
    except Exception:
        pass


def _card(parent: Any, *, pad: tuple[int, int] = (14, 12)) -> tk.Frame:
    frame = tk.Frame(parent, background=PANEL, highlightbackground=BORDER, highlightthickness=1)
    inner = tk.Frame(frame, background=PANEL)
    inner.pack(fill=tk.BOTH, expand=True, padx=pad[0], pady=pad[1])
    return inner


def _micro(parent: Any, text: str, color: str = MUTED) -> tk.Label:
    return tk.Label(
        parent, text=text.upper(), background=PANEL, foreground=color,
        font=MICRO, anchor="w",
    )


def _stat_frame(parent: Any, label: str, value: str, color: str = TEXT) -> tk.Frame:
    row = tk.Frame(parent, background=PANEL)
    tk.Label(row, text=label, background=PANEL, foreground=MUTED, font=UI, anchor="w").pack(anchor="w")
    tk.Label(row, text=value, background=PANEL, foreground=color, font=("Consolas", 11, "bold"), anchor="w").pack(anchor="w")
    return row


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

class EmporiumApp(tk.Tk):
    SIDEBAR_W = 286
    EDGE = 6  # drag margin of the custom frame

    def __init__(self, campaign: Campaign | None = None) -> None:
        super().__init__()
        self.campaign = campaign or Campaign()
        self.active_tab: str = "dashboard"
        self._nav_rows: dict[str, tk.Frame] = {}
        self._day_buttons: list[tk.Frame] = []
        self._per_row: int = 7
        self._panel_min_height = 280
        # ``space`` reserves pixels for the tab panel; without it the panel
        # collapses to zero height inside the canvas window.
        self._panel_space = 280
        self._drag: tuple[int, int] | None = None

        self.title("Emporium — Python Core")
        self.geometry("1360x860")
        self.minsize(1080, 680)
        self.configure(background=BG)
        self._init_style()
        # Pick a monospace family that actually has Cyrillic glyphs.
        global MONEY_FAMILY
        MONEY_FAMILY = _pick_mono_family(self)
        # DWM's dark caption is honoured only on newer Windows builds and only
        # for themed frames; on this machine it silently keeps the light
        # caption. A borderless window with our own title bar matches the site
        # on every build, so that is what we use.
        self.overrideredirect(True)
        self.after(50, lambda: _dark_titlebar(self))

        self._background = tk.Canvas(
            self, background=BG, highlightthickness=0, borderwidth=0,
        )
        self._background.place(x=0, y=0, relwidth=1, relheight=1)

        outer = tk.Frame(self, background=BORDER)  # 1px window frame
        outer.place(x=0, y=0, relwidth=1, relheight=1)
        shell = tk.Frame(outer, background=BG)
        shell.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        self._build_titlebar(shell)

        workspace = tk.Frame(shell, background=BG)
        workspace.pack(fill=tk.BOTH, expand=True)

        self.sidebar = tk.Frame(workspace, background=PANEL, width=self.SIDEBAR_W)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        tk.Frame(workspace, background=BORDER, width=1).pack(side=tk.LEFT, fill=tk.Y)

        # Keep the starfield *under* the shell: a canvas created first is the
        # bottom stacking sibling, and an explicit lower() would push it behind
        # the toplevel background, leaving flat black margins.
        self._background.tk.call("lower", self._background._w)

        self.content = tk.Frame(workspace, background=BG)
        self.content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._build_sidebar()
        self._build_topbar()
        self._build_body()
        self.render()

        self.bind("<Configure>", self._on_resize)
        self.bind_all("<MouseWheel>", self._on_wheel)

    def _init_style(self) -> None:
        """Dark ttk theme + scrollbar.

        Must run before any ttk widget is created: ttk reads the style at
        construction, and a later configure leaves the built widget with the
        default light colours (the light bars in the first screenshots).
        """
        style = ttk.Style(self)
        try:
            style.theme_use("clam")  # the only built-in theme that honours colours
        except tk.TclError:
            pass
        style.configure(
            "Dark.Vertical.TScrollbar",
            background=BORDER, troughcolor=BG, bordercolor=BG,
            arrowcolor=BG, lightcolor=BORDER, darkcolor=BORDER,
            relief="flat", arrowsize=1, width=8, gripcount=0,
        )
        style.map(
            "Dark.Vertical.TScrollbar",
            background=[("active", ACCENT_DIM), ("pressed", ACCENT)],
            arrowcolor=[("active", BG)],
        )

    def _build_titlebar(self, parent: Any) -> None:
        """Own caption bar: drag, minimise, maximise, close."""
        bar = tk.Frame(parent, background=BG_DEEP, height=38)
        bar.pack(fill=tk.X)
        bar.pack_propagate(False)

        dot = tk.Canvas(bar, width=22, height=22, background=BG_DEEP, highlightthickness=0)
        dot.pack(side=tk.LEFT, padx=(14, 8))
        dot.create_oval(6, 6, 16, 16, fill=ACCENT, outline="")
        tk.Label(bar, text="Emporium", background=BG_DEEP, foreground=TEXT,
                 font=("Segoe UI Semibold", 10)).pack(side=tk.LEFT)
        tk.Label(bar, text="python core", background=BG_DEEP, foreground=DIM,
                 font=MICRO).pack(side=tk.LEFT, padx=(8, 0))

        buttons = tk.Frame(bar, background=BG_DEEP)
        buttons.pack(side=tk.RIGHT, fill=tk.Y)
        for glyph, command, hover in (
            ("–", self._minimize, PANEL_HI),
            ("□", self._toggle_zoom, PANEL_HI),
            ("✕", self.destroy, "#b91c1c"),
        ):
            button = tk.Label(
                buttons, text=glyph, background=BG_DEEP, foreground=MUTED,
                font=("Segoe UI", 10), width=4, cursor="hand2",
            )
            button.pack(side=tk.LEFT, fill=tk.Y)
            button.bind("<Button-1>", lambda _e, c=command: c())
            button.bind("<Enter>", lambda _e, b=button, h=hover: b.configure(background=h, foreground=TEXT))
            button.bind("<Leave>", lambda _e, b=button: b.configure(background=BG_DEEP, foreground=MUTED))

        # Dragging: the caption moves the window, resizing happens from the
        # edges of the borderless frame.
        for widget in (bar,):
            widget.bind("<ButtonPress-1>", self._drag_start)
            widget.bind("<B1-Motion>", self._drag_move)
            widget.bind("<ButtonRelease-1>", self._drag_end)
        self._titlebar = bar
        self.bind("<Motion>", self._edge_cursor, add="+")
        self.bind("<ButtonPress-1>", self._edge_grip, add="+")
        self.bind("<B1-Motion>", self._edge_resize, add="+")
        self.bind("<ButtonRelease-1>", lambda _e: setattr(self, "_resize_edge", None), add="+")
        self._resize_edge: str | None = None

    # -- window controls -------------------------------------------------

    def _minimize(self) -> None:
        self.overrideredirect(False)
        self.iconify()
        self.bind("<Map>", lambda _e: self._restore_frame(), add="+")

    def _restore_frame(self) -> None:
        self.after(10, lambda: self.overrideredirect(True))

    def _toggle_zoom(self) -> None:
        self.attributes("-zoomed", not bool(self.attributes("-zoomed")))

    def _drag_start(self, event: Any) -> None:
        self._drag = (event.x_root - self.winfo_x(), event.y_root - self.winfo_y())

    def _drag_move(self, event: Any) -> None:
        if self._drag:
            self.geometry(f"+{event.x_root - self._drag[0]}+{event.y_root - self._drag[1]}")

    def _drag_end(self, _event: Any) -> None:
        self._drag = None

    def _edge_of(self, event: Any) -> str | None:
        x, y, w, h = event.x, event.y, self.winfo_width(), self.winfo_height()
        edges: list[str] = []
        if y <= self.EDGE:
            edges.append("n")
        if y >= h - self.EDGE:
            edges.append("s")
        if x <= self.EDGE:
            edges.append("w")
        if x >= w - self.EDGE:
            edges.append("e")
        return "".join(edges) or None

    def _edge_cursor(self, event: Any) -> None:
        edge = self._edge_of(event)
        cursors = {"n": "size_ns", "s": "size_ns", "e": "size_we", "w": "size_we",
                   "ne": "size_ne_sw", "sw": "size_ne_sw", "nw": "size_nw_se", "se": "size_nw_se"}
        self.configure(cursor=cursors.get(edge or "", ""))

    def _edge_grip(self, event: Any) -> None:
        self._resize_edge = self._edge_of(event)
        if self._resize_edge:
            self._resize_origin = (event.x_root, event.y_root, self.winfo_width(), self.winfo_height(),
                                   self.winfo_x(), self.winfo_y())

    def _edge_resize(self, event: Any) -> None:
        edge = getattr(self, "_resize_edge", None)
        if not edge:
            return
        x0, y0, w0, h0, wx, wy = self._resize_origin  # type: ignore[misc]
        dx, dy = event.x_root - x0, event.y_root - y0
        width = max(self.minsize()[0], w0 + (dx if "e" in edge else -dx if "w" in edge else 0))
        height = max(self.minsize()[1], h0 + (dy if "s" in edge else -dy if "n" in edge else 0))
        x = wx + (dx if "w" in edge else 0)
        y = wy + (dy if "n" in edge else 0)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_sidebar(self) -> None:
        brand = tk.Frame(self.sidebar, background=PANEL)
        brand.pack(fill=tk.X, padx=18, pady=(18, 12))
        tk.Label(brand, text="EMPORIUM", background=PANEL, foreground=TEXT, font=("Segoe UI Semibold", 15)).pack(anchor="w")
        tk.Label(brand, text="синдикат · недельный цикл", background=PANEL, foreground=DIM, font=MICRO).pack(anchor="w")
        tk.Frame(self.sidebar, background=BORDER, height=1).pack(fill=tk.X, padx=14, pady=(0, 8))

        holder = tk.Frame(self.sidebar, background=PANEL)
        holder.pack(fill=tk.BOTH, expand=True)
        self._nav_canvas = tk.Canvas(holder, background=PANEL, highlightthickness=0, borderwidth=0)
        bar = ThinScroll(holder, self._nav_canvas.yview)
        self._nav_canvas.configure(yscrollcommand=bar.set)
        bar.pack(side=tk.RIGHT, fill=tk.Y)
        self._nav_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        inner = tk.Frame(self._nav_canvas, background=PANEL)
        self._nav_canvas.create_window((0, 0), window=inner, anchor="nw", tags="nav")
        inner.bind("<Configure>", lambda _e: self._nav_canvas.configure(scrollregion=self._nav_canvas.bbox("all")))
        self._nav_canvas.bind("<Configure>", lambda e: self._nav_canvas.itemconfigure("nav", width=e.width))

        for group, items in NAV_GROUPS:
            tk.Label(
                inner, text=group.upper(), background=PANEL, foreground=DIM,
                font=("Segoe UI", 8, "bold"), anchor="w",
            ).pack(fill=tk.X, padx=18, pady=(14, 5))
            for tab_id, title, icon in items:
                self._nav_rows[tab_id] = self._nav_row(inner, tab_id, title, icon)

        footer = tk.Frame(self.sidebar, background=PANEL)
        footer.pack(fill=tk.X, padx=14, pady=12)
        tk.Frame(footer, background=BORDER, height=1).pack(fill=tk.X, pady=(0, 10))
        self.seed_label = tk.Label(footer, text="", background=PANEL, foreground=DIM, font=MICRO, anchor="w")
        self.seed_label.pack(anchor="w")

    def _nav_row(self, parent: Any, tab_id: str, title: str, icon: str) -> tk.Frame:
        row = tk.Frame(parent, background=PANEL, cursor="hand2")
        row.pack(fill=tk.X, padx=8, pady=1)
        marker = tk.Frame(row, background=PANEL, width=2)
        marker.pack(side=tk.LEFT, fill=tk.Y)
        icon_label = tk.Label(
            row, text=icon, background=PANEL, foreground=MUTED,
            font=("Segoe UI Symbol", 9), width=2, anchor="center",
        )
        icon_label.pack(side=tk.LEFT, padx=(6, 2))
        text_label = tk.Label(row, text=title, background=PANEL, foreground=MUTED, font=UI, anchor="w")
        text_label.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=6, padx=(0, 6))
        widgets = (row, icon_label, text_label)
        for widget in widgets:
            widget.bind("<Button-1>", lambda _e, t=tab_id: self.select_tab(t))
            widget.bind("<Enter>", lambda _e, t=tab_id: self._hover(t, True))
            widget.bind("<Leave>", lambda _e, t=tab_id: self._hover(t, False))
        row.marker = marker  # type: ignore[attr-defined]
        row.icon_label = icon_label  # type: ignore[attr-defined]
        row.text_label = text_label  # type: ignore[attr-defined]
        return row

    def _hover(self, tab_id: str, on: bool) -> None:
        if tab_id == self.active_tab:
            return
        color = PANEL_HI if on else PANEL
        row = self._nav_rows[tab_id]
        row.configure(background=color)
        row.icon_label.configure(  # type: ignore[attr-defined]
            background=color, foreground=MUTED if on else DIM
        )
        row.text_label.configure(  # type: ignore[attr-defined]
            background=color, foreground=TEXT if on else MUTED
        )

    def _paint_nav(self) -> None:
        """Active row = ``border-l-2 border-amber-400 bg-amber-400/10 text-amber-300``.

        The row keeps direct references to its two labels: matching by the
        label text breaks as soon as a title repeats or is reformatted.
        """
        for tab_id, row in self._nav_rows.items():
            active = tab_id == self.active_tab
            bg = ACCENT_BG if active else PANEL
            row.configure(background=bg)
            row.marker.configure(background=ACCENT if active else bg)  # type: ignore[attr-defined]
            row.icon_label.configure(  # type: ignore[attr-defined]
                background=bg, foreground=ACCENT if active else DIM
            )
            row.text_label.configure(  # type: ignore[attr-defined]
                background=bg, foreground=ACCENT_TEXT if active else MUTED
            )

    def _build_topbar(self) -> None:
        bar = tk.Frame(self.content, background=BG)
        bar.pack(fill=tk.X, padx=26, pady=(18, 6))

        left = tk.Frame(bar, background=BG)
        left.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.title_label = tk.Label(left, text="", background=BG, foreground=TEXT, font=H1, anchor="w")
        self.title_label.pack(anchor="w")
        self.subtitle_label = tk.Label(left, text="", background=BG, foreground=MUTED, font=UI, anchor="w")
        self.subtitle_label.pack(anchor="w")

        right = tk.Frame(bar, background=BG)
        right.pack(side=tk.RIGHT)
        self.week_label = tk.Label(right, text="", background=BG, foreground=ACCENT, font=MONO_B)
        self.week_label.pack(side=tk.LEFT, padx=(0, 12))
        self.date_label = tk.Label(right, text="", background=BG, foreground=MUTED, font=MONO)
        self.date_label.pack(side=tk.LEFT, padx=(0, 12))

        self.next_button = tk.Label(
            right, text="  Следующий день  →  ", background=ACCENT, foreground="#0b1220",
            font=UI_B, cursor="hand2", padx=8, pady=7,
        )
        self.next_button.pack(side=tk.LEFT)
        self.next_button.bind("<Button-1>", lambda _e: self.on_next_day())
        self.next_button.bind("<Enter>", lambda _e: self.next_button.configure(background=ACCENT_DIM))
        self.next_button.bind("<Leave>", lambda _e: self.next_button.configure(background=ACCENT))

    def _build_body(self) -> None:
        # Scrollable content, like the web app's main column.
        holder = tk.Frame(self.content, background=BG)
        holder.pack(fill=tk.BOTH, expand=True, padx=(26, 12), pady=(6, 12))
        self._scroll = tk.Canvas(
            holder, background=BG, highlightthickness=0, borderwidth=0,
        )
        scrollbar = ThinScroll(holder, self._scroll.yview)
        self._scroll.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._scroll.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.body = tk.Frame(self._scroll, background=BG)
        self._body_window = self._scroll.create_window((0, 0), window=self.body, anchor="nw", tags="body")
        # The scrollregion comes from the canvas (viewport-sized body), not
        # from the body's own request: a taller child would otherwise stop the
        # canvas from ever reporting less than that height.
        self._scroll.bind("<Configure>", self._on_scroll_resize)

        self.stats_row = tk.Frame(self.body, background=BG)
        self.stats_row.pack(fill=tk.X, pady=(0, 12))

        calendar_wrap = tk.Frame(self.body, background=BG)
        calendar_wrap.pack(fill=tk.X, pady=(0, 12))
        self.calendar_wrap = calendar_wrap
        header = tk.Frame(calendar_wrap, background=BG)
        header.pack(fill=tk.X, pady=(0, 6))
        tk.Label(header, text="НЕДЕЛЯ", background=BG, foreground=MUTED, font=("Segoe UI", 8)).pack(side=tk.LEFT)
        self.calendar_caption = tk.Label(header, text="", background=BG, foreground=MUTED, font=MICRO)
        self.calendar_caption.pack(side=tk.LEFT, padx=(10, 0))
        self.days_row = tk.Frame(calendar_wrap, background=BG)
        self.days_row.pack(fill=tk.X)

        self.panel = tk.Frame(self.body, background=CARD, highlightbackground=BORDER, highlightthickness=1)
        # The panel fills the space left below the week strip (see
        # ``_fit_panel_to_viewport``), so the main column always reaches the
        # bottom edge the way it does on the site.
        self.panel.pack(fill=tk.X)
        self.panel.pack_propagate(False)
        self.panel_inner = tk.Frame(self.panel, background=PANEL)
        self.panel_inner.pack(fill=tk.BOTH, expand=True, padx=16, pady=14)

    def _fit_panel_to_viewport(self) -> None:
        """Stretches the tab panel to the bottom of the visible area.

        The canvas body is exactly as tall as the viewport when the content is
        short, so the panel gets *all* the space left after the stat cards and
        the week strip. Without it the card ends mid-screen and leaves a dead
        area, which the site never has.
        """
        if not hasattr(self, "_scroll"):
            return
        self._scroll.update_idletasks()
        viewport = self._scroll.winfo_height()
        if viewport <= 1:
            return
        used = self.stats_row.winfo_reqheight() + self.calendar_wrap.winfo_reqheight()
        used += 12 + 12  # the two section paddings
        self.panel.configure(height=max(self._panel_min_height, viewport - used))

    def _on_scroll_resize(self, event: Any) -> None:
        # The body is at least as tall as the viewport (so the panel can fill it)
        # and exactly as tall as the content when the content is taller.
        self._scroll.itemconfigure("body", width=event.width)
        self._fit_panel_to_viewport()
        needed = self.body.winfo_reqheight()
        height = max(event.height, needed)
        self._scroll.itemconfigure("body", height=height)
        self._scroll.configure(scrollregion=(0, 0, event.width, height))
        # 7 day columns need roughly 125px each; otherwise wrap 4 + 3. The
        # right-hand scrollbar takes ~12px, hence the margin.
        per_row = 7 if event.width >= 890 else 4
        if per_row != self._per_row:
            self._per_row = per_row
            self._render_calendar()

    # -- actions ---------------------------------------------------------

    def select_tab(self, tab_id: str) -> None:
        self.active_tab = tab_id
        self._paint_nav()
        self._scroll_nav_to(tab_id)
        self.render()

    def _scroll_nav_to(self, tab_id: str) -> None:
        """Brings the selected row into view in the sidebar.

        The 37-item list is taller than the window, so without this the active
        row can sit outside the viewport and the amber marker is never seen —
        which reads as "the highlight does not work".
        """
        row = self._nav_rows.get(tab_id)
        if row is None:
            return
        self._nav_canvas.update_idletasks()
        total = max(1, self._nav_canvas.bbox("all")[3] if self._nav_canvas.bbox("all") else 1)
        top = row.winfo_y()
        height = max(1, self._nav_canvas.winfo_height())
        if top < self._nav_canvas.canvasy(0) or top + row.winfo_height() > self._nav_canvas.canvasy(0) + height:
            self._nav_canvas.yview_moveto(max(0.0, (top - height / 3) / total))

    def on_next_day(self) -> None:
        advance_day(self.campaign)
        self.render()

    def on_random_seed(self) -> None:
        self.campaign.seed = random.randint(1, 999_999)
        self.render()

    # -- rendering -------------------------------------------------------

    def _on_resize(self, _event: Any) -> None:
        # Debounce: redrawing the 260-dot starfield on every Configure event
        # (fired continuously while dragging) freezes the window.
        if getattr(self, "_resize_after", None) is not None:
            self.after_cancel(self._resize_after)
        self._resize_after = self.after(80, self._redraw_starfield)

    def _redraw_starfield(self) -> None:
        self._resize_after = None
        width = self.winfo_width()
        height = self.winfo_height()
        self._background.delete("all")
        _starfield(self._background, width, height)

    def _on_wheel(self, event: Any) -> None:
        widget = self.winfo_containing(event.x_root, event.y_root)
        if widget is self._nav_canvas or getattr(widget, "master", None) is self._nav_canvas:
            self._nav_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return
        self._scroll.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def render(self) -> None:
        campaign = self.campaign
        title = TAB_TITLES.get(self.active_tab, self.active_tab)
        self.title_label.configure(text=title)
        self.subtitle_label.configure(text=TAB_HINTS.get(self.active_tab, ""))
        self.week_label.configure(text=f"Неделя {campaign.week}")
        self.date_label.configure(text=formatDayHeading(campaign.date))
        self.seed_label.configure(text=f"seed {campaign.seed}")

        self._paint_nav()
        self._render_stats()
        self._render_calendar()
        self._render_panel()

    def _render_stats(self) -> None:
        for child in self.stats_row.winfo_children():
            child.destroy()
        campaign = self.campaign
        act = actForWeek(campaign.week)
        progress = evaluateScript(
            _script_snapshot(campaign), campaign.week
        )
        stats = [
            ("КАЗНА", format_money(campaign.funds), ACCENT),
            ("РЕПУТАЦИЯ", f"{campaign.reputation:.0f} / 100", BLUE),
            ("АКТ", f"{act.number} · {act.title}", VIOLET),
            ("ЦЕЛИ АКТА", f"{len([o for o in progress.objectives if o.done])} / {len(progress.objectives)}", AMBER),
            ("ПЕРСОНАЛ", f"{campaign.employees}", TEXT),
            ("ПЛЕННИКИ", f"{campaign.roster}", TEXT),
        ]
        for index, (label, value, color) in enumerate(stats):
            cell = tk.Frame(self.stats_row, background=PANEL, highlightbackground=BORDER, highlightthickness=1)
            cell.grid(row=0, column=index, sticky="nsew", padx=(0, 8))
            self.stats_row.columnconfigure(index, weight=1, uniform="stat")
            # Keep the value inside the card: the amount ("БИН120000") is the
            # widest string and overflowed a 150px card at size 12.
            cell.pack_propagate(True)
            label_widget = tk.Label(
                cell, text=label, background=PANEL, foreground=DIM, font=("Segoe UI", 7), anchor="w",
            )
            label_widget.pack(fill=tk.X, padx=10, pady=(8, 0))
            value_widget = tk.Label(
                cell, text=value, background=PANEL, foreground=color, font=money_font(10), anchor="w",
            )
            value_widget.pack(fill=tk.X, padx=10, pady=(0, 9))

            def _fit(widget: tk.Label = value_widget, text: str = value) -> None:
                """Shrinks the font until the value fits the card width."""
                available = max(40, cell.winfo_width() - 20)
                if available <= 40:
                    return
                for size in range(10, 5, -1):
                    font = money_font(size)
                    if tkfont.Font(root=self, font=font).measure(text) <= available:
                        widget.configure(font=font)
                        return
                widget.configure(font=money_font(6))

            cell.after_idle(_fit)

    def _schedule(self) -> Any:
        """Day schedule built from the campaign, plus a few demo events."""
        state = _demo_state(self.campaign)
        return buildDaySchedule(state, week=self.campaign.week)

    def _render_calendar(self) -> None:
        for child in self.days_row.winfo_children():
            child.destroy()
        schedule = self._schedule()
        self.calendar_caption.configure(text=f"{formatCampaignDate(self.campaign.date)} · события по дням")
        per_row = self._per_row
        days = schedule.days

        for index, day in enumerate(days):
            row, column = divmod(index, per_row)
            column_frame = tk.Frame(self.days_row, background=BG)
            column_frame.grid(
                row=row, column=column, sticky="nsew",
                padx=(0 if column == 0 else 6, 0), pady=(0, 6),
            )
            # ``nsew`` equalises the cells of one row (the web grid does the
            # same); the card inside hugs its content, so a quiet day stays a
            # short card in a tall cell instead of an empty box.
            column_frame.columnconfigure(0, weight=1)
            self.days_row.rowconfigure(row, weight=0, uniform="weekrow")
            self.days_row.columnconfigure(column, weight=1, uniform="day")
            current = day.dayIndex == self.campaign.day_index

            card = tk.Frame(
                column_frame,
                background="#0c1a2c" if current else PANEL,
                highlightbackground=ACCENT if current else BORDER,
                highlightthickness=1,
            )
            # Card hugs its content and sits at the top of the cell.
            card.grid(row=0, column=0, sticky="new")
            head = tk.Frame(card, background=card["background"])
            head.pack(fill=tk.X, padx=7, pady=(5, 1))
            tk.Label(
                head, text=WEEKDAY_SHORT[day.date.weekday], background=card["background"],
                foreground=ACCENT if current else MUTED, font=("Segoe UI", 8),
            ).pack(side=tk.LEFT)
            tk.Label(
                head, text=str(day.date.day), background=card["background"],
                foreground=TEXT if current else DIM, font=("Segoe UI", 8),
            ).pack(side=tk.RIGHT)

            events = day.events[:3]
            # ``wraplength`` from the cell width: computed on every render so a
            # resized window re-wraps instead of clipping (the old value was
            # taken before layout and stayed stale).
            cell_w = max(1, (self.days_row.winfo_width() or 1000) // max(1, per_row))
            wrap = max(70, cell_w - 26)
            body = tk.Frame(card, background=card["background"])
            body.pack(fill=tk.BOTH, expand=True, anchor=tk.N)
            if not events:
                # A quiet day is a one-line card, not a stretched empty box.
                tk.Label(
                    body, text="—", background=card["background"],
                    foreground="#334155", font=("Segoe UI", 8),
                ).pack(anchor="w", padx=7, pady=(0, 5))
            for event in events:
                tk.Label(
                    body, text=f"{EVENT_ICON.get(event.kind, '·')} {event.title}", background=card["background"],
                    foreground=EVENT_COLOR.get(event.tone, MUTED), font=("Segoe UI", 8),
                    anchor="nw", justify="left", wraplength=wrap, height=1,
                ).pack(fill=tk.X, padx=7, pady=(0, 1), anchor="nw")
            if len(day.events) > len(events):
                tk.Label(
                    body, text=f"ещё {len(day.events) - len(events)}",
                    background=card["background"], foreground=DIM, font=("Segoe UI", 7), anchor="w",
                ).pack(fill=tk.X, padx=8, pady=(0, 4))

    # -- panel -----------------------------------------------------------

    def _panel_header(self, title: str, subtitle: str = "") -> tk.Frame:
        head = tk.Frame(self.panel_inner, background=PANEL)
        head.pack(fill=tk.X, pady=(0, 10))
        tk.Label(head, text=title, background=PANEL, foreground=TEXT, font=H2, anchor="w").pack(side=tk.LEFT)
        if subtitle:
            tk.Label(head, text=subtitle, background=PANEL, foreground=MUTED, font=MICRO).pack(side=tk.LEFT, padx=(10, 0))
        return head

    def _render_panel(self) -> None:
        for child in self.panel_inner.winfo_children():
            child.destroy()
        renderer: Callable[[str], None] = {
            "dashboard": self._panel_dashboard,
            "meta": self._panel_achievements,
            "bondage_arena": self._panel_arena,
            "wasteland": self._panel_script,
            "finances": self._panel_finances,
            "global_market": self._panel_global_market,
            "region_profiles": self._panel_region_profiles,
        }.get(self.active_tab, self._panel_events)
        renderer(self.active_tab)

    def _panel_global_market(self, _tab: str) -> None:
        self._panel_header("Глобальный рынок", "4 профиля на страницу")
        grid = tk.Frame(self.panel_inner, background=PANEL)
        grid.pack(fill=tk.BOTH, expand=True)
        for i in range(4):
            row, col = divmod(i, 2)
            card = tk.Frame(grid, background=PANEL_HI, highlightbackground=BORDER, highlightthickness=1)
            card.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
            grid.rowconfigure(row, weight=1)
            grid.columnconfigure(col, weight=1)
            tk.Label(card, text=f"Профиль {i+1}", background=PANEL_HI, foreground=TEXT, font=UI_B).pack(anchor="w", padx=8, pady=(8,2))
            tk.Label(card, text="Регион · характеристики", background=PANEL_HI, foreground=MUTED, font=MICRO).pack(anchor="w", padx=8, pady=(0,8))
        nav = tk.Frame(self.panel_inner, background=PANEL)
        nav.pack(fill=tk.X, pady=(8,0))
        tk.Label(nav, text="← Предыдущая", background=PANEL, foreground=DIM, font=UI).pack(side=tk.LEFT)
        tk.Label(nav, text="Стр. 1 / N", background=PANEL, foreground=MUTED, font=UI).pack(side=tk.LEFT, expand=True)
        tk.Label(nav, text="Следующая →", background=PANEL, foreground=ACCENT, font=UI).pack(side=tk.RIGHT)

    def _panel_region_profiles(self, _tab: str) -> None:
        self._panel_header("Профили регионов", "все регионы")
        for name in ("Север", "Юг", "Восток", "Запад"):
            row = tk.Frame(self.panel_inner, background=PANEL_HI, highlightbackground=BORDER, highlightthickness=1)
            row.pack(fill=tk.X, pady=4)
            tk.Label(row, text=name, background=PANEL_HI, foreground=TEXT, font=UI_B).pack(side=tk.LEFT, padx=8, pady=6)
            tk.Label(row, text="статистика региона", background=PANEL_HI, foreground=MUTED, font=MICRO).pack(side=tk.LEFT, padx=8)

    def _panel_dashboard(self, _tab: str) -> None:
        self._panel_header("Сводка недели", f"акт «{actForWeek(self.campaign.week).title}»")
        schedule = self._schedule()
        events: list[DayEvent] = [event for day in schedule.days for event in day.events]
        if not events:
            tk.Label(self.panel_inner, text="На эту неделю событий не запланировано.", background=PANEL,
                     foreground=MUTED, font=UI).pack(anchor="w")
            return
        for event in events[:14]:
            row = tk.Frame(self.panel_inner, background=PANEL)
            row.pack(fill=tk.X, pady=2)
            day = schedule.days[event.dayIndex - firstDayIndexOfWeek(self.campaign.week)]
            tk.Label(row, text=f"{WEEKDAY_SHORT[day.date.weekday]} {day.date.day:>2}", background=PANEL,
                     foreground=DIM, font=("Segoe UI", 8), width=6, anchor="w").pack(side=tk.LEFT)
            tk.Label(row, text=EVENT_ICON.get(event.kind, "·"), background=PANEL,
                     foreground=EVENT_COLOR.get(event.tone, MUTED), font=("Segoe UI", 9), width=2).pack(side=tk.LEFT)
            # The section name goes to the far right; taken out of the pack
            # chain early so the title keeps the whole middle column.
            tk.Label(
                row, text=TAB_TITLES.get(event.tab, event.tab), background=PANEL,
                foreground=DIM, font=("Segoe UI", 8),
            ).pack(side=tk.RIGHT, padx=(8, 0))
            tk.Label(row, text=event.title, background=PANEL, foreground=TEXT, font=UI, anchor="w").pack(
                side=tk.LEFT, fill=tk.X, expand=True
            )

    def _panel_events(self, tab: str) -> None:
        self._panel_header(TAB_TITLES.get(tab, tab), "события недели")
        schedule = self._schedule()
        mine = [e for day in schedule.days for e in day.events if e.tab == tab]
        if not mine:
            tk.Label(
                self.panel_inner,
                text=f"На этой неделе по разделу «{TAB_TITLES.get(tab, tab)}» событий нет.\n"
                     "Нажмите «Следующий день», чтобы дойти до недели с событиями.",
                background=PANEL, foreground=MUTED, font=UI, justify="left",
            ).pack(anchor="w")
            return
        for event in mine:
            row = tk.Frame(self.panel_inner, background=PANEL)
            row.pack(fill=tk.X, pady=3)
            tk.Label(row, text=EVENT_ICON.get(event.kind, "·"), background=PANEL,
                     foreground=EVENT_COLOR.get(event.tone, MUTED), font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=(0, 8))
            text = tk.Frame(row, background=PANEL)
            text.pack(side=tk.LEFT, fill=tk.X, expand=True)
            tk.Label(text, text=event.title, background=PANEL, foreground=TEXT, font=UI, anchor="w").pack(anchor="w")
            if event.detail:
                tk.Label(text, text=event.detail, background=PANEL, foreground=MUTED, font=MICRO, anchor="w").pack(anchor="w")

    def _panel_achievements(self, _tab: str) -> None:
        from emporium_core.engines import meta_progress as mp

        self._panel_header("Достижения", f"{len(mp.ACHIEVEMENTS)} всего")
        grid = tk.Frame(self.panel_inner, background=PANEL)
        grid.pack(fill=tk.BOTH, expand=True)
        unlocked = self.campaign.week // 10
        for index, achievement in enumerate(mp.ACHIEVEMENTS):
            row, column = divmod(index, 3)
            cell = tk.Frame(grid, background=PANEL_HI, highlightbackground=BORDER, highlightthickness=1)
            cell.grid(row=row, column=column, sticky="nsew", padx=(0, 8), pady=(0, 8))
            grid.columnconfigure(column, weight=1, uniform="ach")
            done = index < unlocked
            tk.Label(cell, text="✔" if done else "◇", background=PANEL_HI,
                     foreground=GREEN if done else DIM, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=8)
            text = tk.Frame(cell, background=PANEL_HI)
            text.pack(side=tk.LEFT, fill=tk.X, padx=(0, 8), pady=6)
            tk.Label(text, text=achievement.title, background=PANEL_HI,
                     foreground=TEXT if done else MUTED, font=UI_B, anchor="w").pack(anchor="w")
            tk.Label(text, text=achievement.description, background=PANEL_HI, foreground=DIM,
                     font=MICRO, anchor="w", wraplength=220, justify="left").pack(anchor="w")

    def _panel_arena(self, _tab: str) -> None:
        from emporium_core.arena.career import createSeasonState, createShooterCareerSave
        from emporium_core.arena.match_engine import mvp_of, snapshot, simulate_duel
        from emporium_core.arena.match_scoreboard import buildScoreboard
        from emporium_core.arena.weapons import WEAPON_DATABASE

        self._panel_header("Bondage Arena", "матч и сезон")
        season = createSeasonState()
        save = createShooterCareerSave(now_ms=self.campaign.seed)

        # A real match runs in the panel: same rules the engine applies to
        # players, seeded by the campaign seed so a save replays identically.
        match = simulate_duel(seed=self.campaign.seed + self.campaign.week, seconds=180, score_limit=30)
        snap = snapshot(match)
        rows = buildScoreboard(match.players.values(), [])
        team_alpha = int(snap.scores.get("alpha", 0))
        team_bravo = int(snap.scores.get("bravo", 0))

        info = tk.Frame(self.panel_inner, background=PANEL)
        info.pack(fill=tk.X, pady=(0, 12))
        for label, value, color in (
            ("Счёт", f"ALPHA {team_alpha} : {team_bravo} BRAVO", ACCENT),
            ("Фаза", "матч завершён" if match.phase == "ended" else match.phase, MUTED),
            ("Победитель", (match.winner or "—").upper(), GREEN if match.winner else DIM),
            ("MVP", next((r.name for r in rows if r.id == mvp_of(match)), "—"), AMBER),
            ("Сезон", f"{season.season} · нед. {season.week}/8", BLUE),
            ("Кредиты", format_money(save.profile.currency), TEXT),
        ):
            _stat_frame(info, label, value, color).pack(side=tk.LEFT, padx=(0, 22))

        tk.Label(self.panel_inner, text="ТАБЛИЦА МАТЧА", background=PANEL, foreground=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(0, 4))
        head = tk.Frame(self.panel_inner, background=PANEL)
        head.pack(fill=tk.X, pady=(0, 2))
        for text, width, anchor in (("#", 4, tk.W), ("Боец", 22, tk.W), ("Команда", 10, tk.W),
                                    ("Связ.", 7, tk.E), ("Побеги", 8, tk.E), ("Очки", 7, tk.E)):
            tk.Label(head, text=text.upper(), background=PANEL, foreground=DIM, font=("Segoe UI", 7),
                     width=width, anchor=anchor).pack(side=tk.LEFT)
        for row in rows:
            line = tk.Frame(self.panel_inner, background=PANEL_HI if row.position % 2 == 0 else PANEL)
            line.pack(fill=tk.X, pady=1)
            values = ((str(row.position), 4, tk.W), (row.name, 22, tk.W),
                      (row.team.upper(), 10, tk.W), (str(int(row.binds)), 7, tk.E),
                      (str(row.escapes), 8, tk.E), (f"{row.score:.0f}", 7, tk.E))
            for text, width, anchor in values:
                tk.Label(line, text=text, background=line["background"], foreground=TEXT,
                         font=MONO, width=width, anchor=anchor).pack(side=tk.LEFT)

        tk.Label(self.panel_inner, text="АРСЕНАЛ", background=PANEL, foreground=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(14, 4))
        table = tk.Frame(self.panel_inner, background=PANEL)
        table.pack(fill=tk.X)
        for index, weapon in enumerate(WEAPON_DATABASE[:6]):
            row, column = divmod(index, 3)
            cell = tk.Frame(table, background=PANEL_HI, highlightbackground=BORDER, highlightthickness=1)
            cell.grid(row=row, column=column, sticky="nsew", padx=(0, 8), pady=(0, 6))
            table.columnconfigure(column, weight=1, uniform="weapon")
            tk.Label(cell, text=weapon.name, background=PANEL_HI, foreground=TEXT, font=UI_B, anchor="w").pack(
                anchor="w", padx=10, pady=(6, 0)
            )
            tk.Label(
                cell, text=f"{weapon.bindType} · урон {weapon.damage:.0f}",
                background=PANEL_HI, foreground=DIM, font=MICRO, anchor="w",
            ).pack(anchor="w", padx=10, pady=(0, 6))

    def _panel_script(self, _tab: str) -> None:
        from emporium_core.campaign.campaign_script import CAMPAIGN_ACTS

        self._panel_header("Сценарий кампании", "четыре акта")
        progress = evaluateScript(_script_snapshot(self.campaign), self.campaign.week)
        for act in CAMPAIGN_ACTS:
            current = act.id == progress.act.id
            card = tk.Frame(
                self.panel_inner,
                background="#0c1a2c" if current else PANEL_HI,
                highlightbackground=ACCENT if current else BORDER, highlightthickness=1,
            )
            card.pack(fill=tk.X, pady=(0, 8))
            head = tk.Frame(card, background=card["background"])
            head.pack(fill=tk.X, padx=12, pady=(8, 2))
            tk.Label(head, text=f"Акт {act.number} · {act.title}", background=card["background"],
                     foreground=ACCENT if current else TEXT, font=UI_B).pack(side=tk.LEFT)
            tk.Label(head, text=f"недели {act.weeks[0]}–{act.weeks[1]}", background=card["background"],
                     foreground=DIM, font=MICRO).pack(side=tk.RIGHT)
            tk.Label(card, text=act.thesis, background=card["background"], foreground=MUTED,
                     font=UI, anchor="w").pack(fill=tk.X, padx=12)
            goals = " · ".join(
                f"{o.objective.label}: {o.objective.format(o.value, o.objective.target)}" for o in progress.objectives
            ) if current else " · ".join(o.label for o in act.objectives)
            tk.Label(card, text=goals, background=card["background"], foreground=DIM, font=MICRO,
                     anchor="w", wraplength=880, justify="left").pack(fill=tk.X, padx=12, pady=(2, 8))

    def _panel_finances(self, _tab: str) -> None:
        self._panel_header("Финансы", "касса и отчёт")
        top = tk.Frame(self.panel_inner, background=PANEL)
        top.pack(fill=tk.X, pady=(0, 12))
        for label, value, color in (
            ("Казна", format_money(self.campaign.funds), ACCENT),
            ("Неделя", str(self.campaign.week), BLUE),
            ("Сотрудники", str(self.campaign.employees), TEXT),
        ):
            _stat_frame(top, label, value, color).pack(side=tk.LEFT, padx=(0, 26))

        tk.Label(self.panel_inner, text="ЖУРНАЛ НЕДЕЛЬ", background=PANEL, foreground=DIM,
                 font=("Consolas", 8, "bold"), anchor="w").pack(fill=tk.X, pady=(0, 4))
        if not self.campaign.log:
            tk.Label(self.panel_inner, text="Пока пусто — нажмите «Следующий день».",
                     background=PANEL, foreground=MUTED, font=UI).pack(anchor="w")
        for line in reversed(self.campaign.log[-8:]):
            tk.Label(self.panel_inner, text=line, background=PANEL, foreground=TEXT,
                     font=("Consolas", 9), anchor="w").pack(fill=tk.X, pady=1)


def _script_snapshot(campaign: Campaign) -> Any:
    from emporium_core.campaign.campaign_script import ScriptSnapshot

    return ScriptSnapshot(
        week=campaign.week,
        funds=campaign.funds,
        reputation=campaign.reputation,
        activeVenues=campaign.venues,
        employees=campaign.employees,
        dealsCompleted=campaign.deals,
    )


def _demo_state(campaign: Campaign) -> dict[str, Any]:
    """A state with a few scheduled things so the week has content."""
    week = campaign.week
    return {
        "week": week,
        "funds": campaign.funds,
        "reputation": campaign.reputation,
        "employees": [
            {"id": f"e{i}", "name": f"Сотрудник {i}", "specialty": "staff", "morale": 60,
             "status": "active", "contractEndWeek": week + (i % 3)}
            for i in range(1, campaign.employees + 1)
        ],
        "roster": [],
        "caravans": (
            [{"id": "caravan_1", "name": "Экспресс «Шёлк и специи»", "originRegion": "Западная Европа",
              "destRegion": "Восточная Азия", "leaderName": "Елена Вэнс", "investment": 20_000,
              "weeksTotal": 3, "weeksRemaining": 1, "status": "traveling", "raidsTriggered": 0,
              "dispatchedWeek": week}]
            if campaign.caravans else []
        ),
        "contracts": [{"id": "c1", "title": "VIP-вечер", "clientName": "Клиент", "requiredAttractiveness": 50,
                       "weeksRemaining": 0, "status": "active"}],
        "slaveContracts": [],
        "tradeSupplyContracts": [],
        "hospital": {"patients": []},
        "restZone": {"placements": []},
        "beautySalon": {"scheduledTreatments": []},
        "auxiliaryBuildings": [],
        "captureOperations": [],
        "lastWeeklyReport": None,
    }


def main() -> None:
    app = EmporiumApp()
    app.mainloop()


if __name__ == "__main__":
    main()
