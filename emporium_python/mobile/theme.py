"""Visual tokens for the Android client.

The palette, radii and type scale are taken from the desktop client
(`emporium_core/project/ui/theme.py`) so both builds read as one product:
slate-950 background, slate-900 panels, amber accent, monospaced money.
"""
from __future__ import annotations

from kivy.metrics import dp, sp

# -- palette (RGBA 0..1) ------------------------------------------------------
BG = (0.008, 0.024, 0.090, 1.0)          # #020617 slate-950
BG_DEEP = (0.043, 0.071, 0.125, 1.0)     # #0b1220
PANEL = (0.059, 0.090, 0.165, 1.0)       # #0f172a slate-900
PANEL_HI = (0.118, 0.161, 0.231, 1.0)    # #1e293b slate-800
HAIRLINE = (0.200, 0.255, 0.333, 1.0)    # #334155 slate-700
TEXT = (0.973, 0.980, 0.988, 1.0)        # #f8fafc
MUTED = (0.580, 0.639, 0.722, 1.0)       # #94a3b8
DIM = (0.392, 0.455, 0.545, 1.0)         # #64748b
ACCENT = (0.984, 0.749, 0.141, 1.0)      # #fbbf24 amber-400
ACCENT_TEXT = (0.988, 0.827, 0.302, 1.0)
ACCENT_DIM = (0.851, 0.467, 0.024, 1.0)  # amber-600
ACCENT_SOFT = (0.110, 0.078, 0.031, 1.0) # amber-400 at 10% over slate-900
GREEN = (0.204, 0.827, 0.600, 1.0)
GREEN_SOFT = (0.055, 0.180, 0.145, 1.0)
RED = (0.973, 0.443, 0.443, 1.0)
RED_SOFT = (0.220, 0.075, 0.090, 1.0)
INK = (0.024, 0.047, 0.102, 1.0)          # text on amber

# -- metrics ------------------------------------------------------------------
RADIUS_CARD = dp(16)
RADIUS_INNER = dp(10)
RADIUS_BUTTON = dp(13)
PAD_SCREEN = dp(16)
GAP = dp(12)
NAV_HEIGHT = dp(58)
TOUCH = dp(48)

# -- type ---------------------------------------------------------------------
SIZE_HERO = sp(30)
SIZE_H1 = sp(21)
SIZE_H2 = sp(16)
SIZE_BODY = sp(13)
SIZE_SMALL = sp(12)
SIZE_MICRO = sp(9.5)

# Avatar initials use the same family as the rest of the UI.
def initials(name: str) -> str:
    parts = [p for p in (name or "?").split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


AUTHOR_PALETTE = (
    (0.310, 0.620, 0.860, 1.0),
    (0.545, 0.435, 0.850, 1.0),
    (0.200, 0.720, 0.600, 1.0),
    (0.900, 0.550, 0.300, 1.0),
    (0.850, 0.400, 0.550, 1.0),
    (0.420, 0.700, 0.760, 1.0),
)


def author_color(name: str):
    seed = sum(ord(ch) for ch in (name or "?"))
    return AUTHOR_PALETTE[seed % len(AUTHOR_PALETTE)]


def money(value: float) -> str:
    """`44 025 ₽` — grouped thousands, matching the desktop reports."""
    try:
        return f"{float(value):,.0f}".replace(",", " ") + " ₽"
    except (TypeError, ValueError):
        return "0 ₽"


def signed_money(value: float) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = 0.0
    sign = "+" if number >= 0 else "−"
    return sign + f"{abs(number):,.0f}".replace(",", " ") + " ₽"


def delta_color(value: float):
    return GREEN if value >= 0 else RED


def short_money(value: float) -> str:
    """Compact form for tight rows: 1,2 млн / 45 тыс."""
    number = float(value or 0)
    if abs(number) >= 1_000_000:
        return f"{number / 1_000_000:.2f}".replace(".", ",").rstrip("0").rstrip(",") + " млн ₽"
    if abs(number) >= 10_000:
        return f"{number / 1_000:.0f} тыс ₽"
    return money(number)


__all__ = [
    "BG", "BG_DEEP", "PANEL", "PANEL_HI", "HAIRLINE", "TEXT", "MUTED", "DIM",
    "ACCENT", "ACCENT_TEXT", "ACCENT_DIM", "ACCENT_SOFT", "GREEN", "GREEN_SOFT",
    "RED", "RED_SOFT", "INK", "RADIUS_CARD", "RADIUS_INNER", "RADIUS_BUTTON",
    "PAD_SCREEN", "GAP", "NAV_HEIGHT", "TOUCH", "SIZE_HERO", "SIZE_H1", "SIZE_H2",
    "SIZE_BODY", "SIZE_SMALL", "SIZE_MICRO", "initials", "author_color", "money",
    "signed_money", "delta_color", "short_money",
]
