"""Reproducible randomness — bit-for-bit port of ``src/weekRandom.ts``.

The algorithm is the same LCG used by the Unity port
(``Emporium.Core.Abstractions.SeededRandomSource``): multiplier
``6364136223846793005``, increment ``1442695040888963407``, 64-bit state, output
``(state >> 11) / 2**53``. Identical seed -> identical sequence, so the Web,
C# and Python implementations produce exactly the same numbers.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

MULTIPLIER = 6364136223846793005
INCREMENT = 1442695040888963407
TWO_POW_53 = 9007199254740992

_MASK64 = (1 << 64) - 1
_UINT32 = 0xFFFFFFFF

RandomFn = Callable[[], float]


class SeededRandom:
    """A reproducible source that looks like a callable but can be replayed."""

    __slots__ = ("_state", "_draws", "random")

    def __call__(self) -> float:
        return self._next()

    def __init__(self, seed: int | float) -> None:
        # TS: BigInt.asUintN(64, BigInt(Math.floor(seed) >>> 0))
        state = math.floor(seed) & _UINT32
        if state == 0:
            state = INCREMENT
        self._state = state
        self._draws = 0
        self.random: RandomFn = self._next

    def _next(self) -> float:
        self._state = (self._state * MULTIPLIER + INCREMENT) & _MASK64
        self._draws += 1
        # C#: shift by 11 bits and normalise — exactly the double mantissa.
        return float(self._state >> 11) / TWO_POW_53

    @property
    def draw_count(self) -> int:
        """How many times the generator was touched (debug parity with Unity)."""
        return self._draws


def create_seeded_random(seed: int | float) -> SeededRandom:
    """Create a reproducible generator for tests and golden week fixtures."""
    return SeededRandom(seed)


@dataclass(frozen=True, slots=True)
class RandomSource:
    """Convenience wrapper exposing ``random`` as a plain function + live count."""

    _seeded: SeededRandom

    @property
    def random(self) -> RandomFn:
        return self._seeded.random

    @property
    def draw_count(self) -> int:
        return self._seeded.draw_count