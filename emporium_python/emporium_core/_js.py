"""Small JS-semantics helpers (Math.round, Number.toString(36), Math.trunc)."""

from __future__ import annotations

import math

_DIGITS36 = "0123456789abcdefghijklmnopqrstuvwxyz"


def js_round(value: float) -> int:
    """``Math.round``: round half toward +infinity (e.g. -2.5 -> -2, 2.5 -> 3)."""
    return math.floor(value + 0.5)


def js_trunc(value: float) -> int:
    """``Math.trunc``: truncate toward zero."""
    return math.trunc(value)


def to_base36(value: int) -> str:
    """``Number.prototype.toString(36)`` for an integer."""
    if value == 0:
        return "0"
    negative = value < 0
    n = abs(value)
    out: list[str] = []
    while n:
        n, rem = divmod(n, 36)
        out.append(_DIGITS36[rem])
    text = "".join(reversed(out))
    return f"-{text}" if negative else text