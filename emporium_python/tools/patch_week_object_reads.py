"""One-off: make the weekly tick read nested records as objects.

The overlay's `week.py` was written against the Flask-era dict shape and calls
`.get()` on values that the canonical engines return as dataclasses (``HospitalState``,
``RestZoneState``). ``_get()`` already reads both, so the fix is mechanical.

Run:  py -3.15 tools/patch_week_object_reads.py [--dry-run]
"""
from __future__ import annotations

import sys
from pathlib import Path

TARGET = Path(__file__).resolve().parents[1] / "emporium_core" / "project" / "week.py"

PAIRS = [
    (
        '((game_state.get("hospital") or {}).get("patients") or [])',
        '(_get(game_state.get("hospital") or {}, "patients") or [])',
    ),
    (
        '((game_state.get("restZone") or {}).get("placements") or [])',
        '(_get(game_state.get("restZone") or {}, "placements") or [])',
    ),
    (
        'set((game_state.get("restZone") or {}).get("attendantIds") or [])',
        'set(_get(game_state.get("restZone") or {}, "attendantIds") or [])',
    ),
    (
        '(game_state.get("exhaustionUpgrades") or {}).get("beauty_salon", 0)',
        '_get(game_state.get("exhaustionUpgrades") or {}, "beauty_salon", 0)',
    ),
    (
        '(game_state.get("exhaustionUpgrades") or {}).get(venue, 0)',
        '_get(game_state.get("exhaustionUpgrades") or {}, venue, 0)',
    ),
    (
        '((_as_dict(psychologist_week.restZone) or {}).get("placements") or [])',
        '(_get(_as_dict(psychologist_week.restZone) or {}, "placements") or [])',
    ),
    (
        'salon = game_state.get("beautySalon") or {}',
        'salon = _as_dict(game_state.get("beautySalon") or {})',
    ),
    (
        'auction_house = dict(game_state.get("auctionHouse") or {})',
        'auction_house = _as_dict(game_state.get("auctionHouse") or {})',
    ),
    (
        'salon_state = dict(game_state.get("beautySalon") or {})',
        'salon_state = _as_dict(game_state.get("beautySalon") or {})',
    ),
]


def main(argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    text = TARGET.read_text(encoding="utf-8")
    applied = 0
    for old, new in PAIRS:
        if old in text:
            text = text.replace(old, new)
            applied += 1
    print(f"patterns applied: {applied}/{len(PAIRS)}")
    if not dry_run:
        TARGET.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
