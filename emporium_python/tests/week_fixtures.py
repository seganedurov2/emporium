"""Loader for the cross-language golden week fixtures.

``unity-project/Fixtures/week/*`` holds one directory per scenario:

- ``input.json``  — ``{"seed": int, "weeks": int, "state": <campaign save>}``
- ``output.json`` — the reference result of advancing ``weeks`` weeks with the
  seeded LCG, produced by the Unity (C#) port.

The same files drive the C# and the web tests, so the Python core must produce
exactly the same numbers: identical seed -> identical LCG sequence -> identical
week. The expected output answers a small set of questions (week, funds,
per-character skill/loyalty/health/exhaustion, weekly report, arena career),
which is what "the week advanced the same way" means here.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

FIXTURES_ROOT = (
    Path(__file__).resolve().parents[2] / "unity-project" / "Fixtures" / "week"
)

# A portable checkout keeps the reference files next to this project
# (`fixtures/unity-project/Fixtures/`, written by `tools/import_fixtures.py`).
_CHECKOUT_ROOT = Path(__file__).resolve().parents[1] / "fixtures" / "unity-project" / "Fixtures" / "week"
if _CHECKOUT_ROOT.is_dir():
    FIXTURES_ROOT = _CHECKOUT_ROOT


@dataclass
class WeekFixture:
    name: str
    seed: int
    weeks: int
    state: dict[str, Any]
    expected: dict[str, Any]

    @property
    def roster_by_id(self) -> dict[str, dict[str, Any]]:
        return {c["id"]: c for c in self.state.get("roster") or []}


def fixture_names() -> list[str]:
    if not FIXTURES_ROOT.is_dir():
        return []
    return sorted(
        path.name
        for path in FIXTURES_ROOT.iterdir()
        if path.is_dir() and (path / "input.json").is_file()
    )


def load_fixture(name: str) -> WeekFixture:
    directory = FIXTURES_ROOT / name
    payload = json.loads((directory / "input.json").read_text(encoding="utf-8"))
    expected = json.loads((directory / "output.json").read_text(encoding="utf-8"))
    return WeekFixture(
        name=name,
        seed=int(payload["seed"]),
        weeks=int(payload["weeks"]),
        state=payload["state"],
        expected=expected,
    )


def load_all() -> list[WeekFixture]:
    return [load_fixture(name) for name in fixture_names()]
