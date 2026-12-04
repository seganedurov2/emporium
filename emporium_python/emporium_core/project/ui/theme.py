"""UI theme for the desktop client: palette, fonts, DPI scaling (CustomTkinter / Windows 11 style).

Colours follow the web build (`app/src/index.css`): slate-950 background, slate-900
panels, amber accent. Fonts are Windows 11 system families resolved at runtime.
"""
from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass

import customtkinter as ctk

# --- palette -----------------------------------------------------------------
BG = "#020617"          # slate-950 — window background
BG_DEEP = "#0b1120"     # sidebar base
PANEL = "#0f172a"       # slate-900 — cards, sidebar
PANEL_HI = "#1e293b"    # slate-800 — hover, selected row
CARD = "#0b1220"        # slate-900/90
BORDER = "#1e293b"      # slate-800
HAIRLINE = "#334155"    # slate-700
TEXT = "#f8fafc"        # slate-100
MUTED = "#94a3b8"       # slate-400
DIM = "#64748b"         # slate-500
ACCENT = "#fbbf24"      # amber-400
ACCENT_TEXT = "#fcd34d" # amber-300
ACCENT_DIM = "#d97706"  # amber-600
ACCENT_BG = "#1c1408"   # amber-400/10 over slate-900
GREEN = "#34d399"
RED = "#f87171"
BLUE = "#38bdf8"
VIOLET = "#a78bfa"
SKY = "#7dd3fc"

# card sizing used by the tab layout
PAD = 16
RADIUS = 12
ROW_HEIGHT = 28

MONEY_SIGN = "₽"


@dataclass(frozen=True)
class Fonts:
    h1: tuple
    h2: tuple
    h3: tuple
    body: tuple
    body_b: tuple
    micro: tuple
    micro_b: tuple
    money: tuple
    money_small: tuple
    money_big: tuple
    icon: tuple


def _has(root: tk.Misc, family: str) -> bool:
    return family in set(tkfont.families(root))


def _sans(root: tk.Misc, preferred: str, fallback: str = "Segoe UI") -> str:
    return preferred if _has(root, preferred) else fallback


def _mono(root: tk.Misc) -> str:
    """First installed monospace family that can render Cyrillic (for ₽ amounts)."""
    available = set(tkfont.families(root))
    for candidate in ("Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Courier New"):
        if candidate not in available:
            continue
        probe = tkfont.Font(root=root, family=candidate, size=12, weight="bold")
        if probe.measure("Б") > 3:
            return candidate
    return "Segoe UI"


def dpi_scale(root: tk.Misc) -> float:
    """Windows scale factor (1.0 = 100%). Falls back to Tk's own value."""
    try:
        import ctypes

        shcore = ctypes.windll.shcore
        dpi = shcore.GetDpiForSystem() if hasattr(shcore, "GetDpiForSystem") else 96
        return max(1.0, dpi / 96.0)
    except Exception:
        pass
    try:
        return max(1.0, float(root.winfo_fpixels("1i")) / 96.0)
    except Exception:
        return 1.0


def enable_dpi_awareness() -> None:
    """Ask Windows for per-monitor DPI so the window is not bitmap-scaled."""
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class Theme:
    """Holds the resolved fonts and CTk color map for one Tk root."""

    def __init__(self, root: ctk.CTk) -> None:
        self.root = root
        self.scale = dpi_scale(root)

        sans = _sans(root, "Segoe UI Variable Text")
        sans_bold = _sans(root, "Segoe UI Variable Display")
        mono = _mono(root)

        def s(size: int, weight: str = "normal", family: str | None = None) -> tuple:
            return (family or sans, max(7, round(size / self.scale)), weight)

        self.fonts = Fonts(
            h1=(sans_bold, max(12, round(20 / self.scale)), "bold"),
            h2=(sans_bold, max(10, round(13 / self.scale)), "bold"),
            h3=(sans_bold, max(9, round(11 / self.scale)), "bold"),
            body=(sans, max(8, round(9.5 / self.scale))),
            body_b=(sans, max(8, round(9.5 / self.scale)), "bold"),
            micro=(sans, max(7, round(8 / self.scale))),
            micro_b=(sans, max(7, round(8 / self.scale)), "bold"),
            money=(mono, max(8, round(10 / self.scale)), "bold"),
            money_small=(mono, max(7, round(9 / self.scale)), "normal"),
            money_big=(mono, max(10, round(14 / self.scale)), "bold"),
            icon=(sans, max(9, round(12 / self.scale))),
        )

    # -- CTk color helpers ------------------------------------------------------
    def fg(self, name: str) -> str:
        return {
            "bg": BG,
            "bg_deep": BG_DEEP,
            "panel": PANEL,
            "panel_hi": PANEL_HI,
            "card": CARD,
            "border": BORDER,
            "hairline": HAIRLINE,
            "text": TEXT,
            "muted": MUTED,
            "dim": DIM,
            "accent": ACCENT,
            "accent_text": ACCENT_TEXT,
            "accent_dim": ACCENT_DIM,
            "accent_bg": ACCENT_BG,
            "green": GREEN,
            "red": RED,
            "blue": BLUE,
            "violet": VIOLET,
            "sky": SKY,
        }[name]


def colour_for_delta(value: float) -> str:
    if value > 0:
        return GREEN
    if value < 0:
        return RED
    return MUTED
