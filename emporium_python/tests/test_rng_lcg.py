"""LCG parity test: emporium_core.rng must match src/weekRandom.ts bit-for-bit.

Golden sequences below were generated from the actual TypeScript
``createSeededRandom`` via ``tsx`` (see docs/PLAN_PYTHON_PORT.md §5).
"""

from __future__ import annotations

import math

import pytest

from emporium_core.rng import INCREMENT, MULTIPLIER, SeededRandom, create_seeded_random

# seed -> first 8 outputs of the TS generator.
GOLDEN: dict[int, list[float]] = {
    0: [
        0.10169876029679303,
        0.6053233226252335,
        0.40121620369530075,
        0.3836257966196641,
        0.5608596333339084,
        0.07911035053228133,
        0.35597941610878925,
        0.4827935551072531,
    ],
    1: [
        0.42320917087271326,
        0.5094074428837206,
        0.6483593939634306,
        0.3828633905082601,
        0.795447749253532,
        0.5005112827950045,
        0.5539353613127292,
        0.06541931197423745,
    ],
    42: [
        0.5682303266439076,
        0.2254634289477513,
        0.41283831882951183,
        0.6303980498395979,
        0.6801478072421157,
        0.02622891069993838,
        0.02176080331109298,
        0.152455042457612,
    ],
    12345: [
        0.10957860598549463,
        0.26538529591773785,
        0.8856239926684798,
        0.8357374096797802,
        0.3256310617188104,
        0.5604722305634265,
        0.793868435161561,
        0.39149387506632816,
    ],
    123456789: [
        0.9862228129991343,
        0.9013010523964136,
        0.7839120701095298,
        0.016027321671376105,
        0.2955132194115291,
        0.9818801198950804,
        0.24695483179079014,
        0.8880220220249229,
    ],
    4294967295: [
        0.03236427872145242,
        0.700088700398889,
        0.5081667677116476,
        0.9916323476760945,
        0.3091275089062008,
        0.6890711187729205,
        0.22915649057514342,
        0.8662849850991462,
    ],
}


@pytest.mark.parametrize("seed,expected", list(GOLDEN.items()))
def test_sequence_matches_typescript(seed: int, expected: list[float]) -> None:
    rng = create_seeded_random(seed)
    seq = [rng.random() for _ in expected]
    assert seq == expected
    assert rng.draw_count == len(expected)


def test_same_seed_same_sequence() -> None:
    a = create_seeded_random(42)
    b = create_seeded_random(42)
    assert [a.random() for _ in range(50)] == [b.random() for _ in range(50)]


def test_output_in_unit_interval() -> None:
    rng = create_seeded_random(7)
    for _ in range(1000):
        v = rng.random()
        assert 0.0 <= v < 1.0


def test_zero_seed_uses_increment() -> None:
    # state == 0 -> INCREMENT before the first draw, exactly as in TS.
    rng = SeededRandom(0)
    first = rng.random()
    expected = float(((INCREMENT * MULTIPLIER + INCREMENT) & ((1 << 64) - 1)) >> 11) / 2**53
    assert first == expected


def test_seed_wraps_to_uint32() -> None:
    # TS does Math.floor(seed) >>> 0 (ToUint32): 2**32 -> 0 -> INCREMENT path.
    assert create_seeded_random(2**32).random() == create_seeded_random(0).random()
    # 2**32 + 5 wraps to 5.
    assert create_seeded_random(2**32 + 5).random() == create_seeded_random(5).random()


def test_draw_count_increments() -> None:
    rng = create_seeded_random(1)
    assert rng.draw_count == 0
    rng.random()
    rng.random()
    rng.random()
    assert rng.draw_count == 3


def test_float_seed_is_floored() -> None:
    assert create_seeded_random(42.9).random() == create_seeded_random(42).random()


def test_all_finite() -> None:
    rng = create_seeded_random(99)
    assert all(math.isfinite(rng.random()) for _ in range(100))