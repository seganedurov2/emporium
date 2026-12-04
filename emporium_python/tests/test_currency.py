"""Currency parity test: emporium_core.currency matches src/currency.ts.

Golden values generated from the actual TypeScript ``formatMoney`` /
``formatSignedMoney`` via ``tsx`` (toFixed semantics preserved).
"""

from __future__ import annotations

import math

import pytest

from emporium_core.currency import (
    BIN_RATE,
    byn_to_bin,
    format_money,
    format_signed_money,
    get_bin_rate,
)

MONEY: dict[float, str] = {
    125000: "БИН125000",
    -1234: "БИН-1234",
    0: "БИН0.00",
    0.5: "БИН0.50",
    0.125: "БИН0.13",
    1.5: "БИН2",
    2.5: "БИН3",
    -0.5: "БИН-0.50",
    1234.567: "БИН1235",
    999.999: "БИН1000",
    1000000: "БИН1000000",
    -0.001: "БИН-0.00",
}

SIGNED: dict[float, str] = {
    125000: "+БИН125000",
    -1234: "-БИН1234",
    0: "БИН0.00",
    0.5: "+БИН0.50",
    0.125: "+БИН0.13",
    1.5: "+БИН2",
    2.5: "+БИН3",
    -0.5: "-БИН0.50",
    1234.567: "+БИН1235",
    999.999: "+БИН1000",
    1000000: "+БИН1000000",
    -0.001: "-БИН0.00",
}


@pytest.mark.parametrize("amount,expected", list(MONEY.items()))
def test_format_money(amount: float, expected: str) -> None:
    assert format_money(amount) == expected


@pytest.mark.parametrize("amount,expected", list(SIGNED.items()))
def test_format_signed_money(amount: float, expected: str) -> None:
    assert format_signed_money(amount) == expected


def test_non_finite_money() -> None:
    assert format_money(math.nan) == "БИН—"
    assert format_money(math.inf) == "БИН—"


def test_non_finite_signed() -> None:
    assert format_signed_money(math.nan) == "БИН—"
    assert format_signed_money(math.inf) == "+БИН—"
    assert format_signed_money(-math.inf) == "-БИН—"


def test_rate_is_identity() -> None:
    assert BIN_RATE == 1.0
    assert get_bin_rate() == 1.0
    assert byn_to_bin(12345.0) == 12345.0