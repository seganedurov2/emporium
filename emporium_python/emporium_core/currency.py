"""Belarusian ruble (БИН) display layer — port of ``src/currency.ts``.

The economy is stored in БИН internally; every money display formats the amount
with the БИН symbol. The browser-only rate cache / localStorage / subscription
machinery is dropped (headless); the deterministic formatting is preserved
bit-for-bit, including ECMAScript ``Number.prototype.toFixed`` semantics.
"""

from __future__ import annotations

import math
from decimal import ROUND_FLOOR, Decimal

# Economy is already denominated in БИН, so the rate is always 1.
BIN_RATE = 1.0


def get_bin_rate() -> float:
    """Current БИН rate — always 1 (economy is denominated in БИН)."""
    return BIN_RATE


def byn_to_bin(byn: float) -> float:
    """Convert a БИН amount to БИН at the current rate (identity)."""
    return byn


def _to_fixed(value: float, digits: int) -> str:
    """Replicate ECMAScript ``Number.prototype.toFixed(digits)``.

    ECMAScript picks the integer ``n`` minimising ``n / 10**digits - x`` and, on
    ties, the larger ``n`` (round half toward +infinity). Implemented with the
    exact decimal value of the double to avoid binary-float drift.
    """
    # ECMAScript: if x < 0, emit "-" and format the magnitude. The sign is kept
    # even when the result rounds to zero (e.g. (-0.001).toFixed(2) === "-0.00").
    negative = value < 0
    d = Decimal(abs(value))
    scale = Decimal(10) ** digits
    scaled = d * scale
    n = int((scaled + Decimal("0.5")).to_integral_value(rounding=ROUND_FLOOR))
    sign = "-" if negative else ""
    if digits == 0:
        return f"{sign}{n}"
    digits_str = str(n).rjust(digits + 1, "0")
    int_part = digits_str[:-digits]
    frac_part = digits_str[-digits:]
    return f"{sign}{int_part}.{frac_part}"


def _format_bin(amount: float) -> str:
    if not math.isfinite(amount):
        return "БИН—"
    abs_amount = abs(amount)
    digits = 0 if abs_amount >= 1 else 2
    return f"БИН{_to_fixed(amount, digits)}"


def format_money(amount: float) -> str:
    """Format a БИН amount, e.g. ``БИН125000`` (sign preserved for negatives)."""
    return _format_bin(amount)


def format_signed_money(amount: float) -> str:
    """Format a БИН amount as signed, e.g. ``+БИН125000`` / ``-БИН1234``."""
    sign = "+" if amount > 0 else "-" if amount < 0 else ""
    return f"{sign}{_format_bin(abs(amount))}"