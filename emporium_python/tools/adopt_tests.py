# -*- coding: utf-8 -*-
"""Replace the Flask-era test suite with the canonical one.

`tests/` here was written against the Flask port (`emporium_core.types.Character`,
snake_case engine calls). The canonical core ships its own, larger suite that tests
exactly the API this project now exports, so the old files are gone and the canonical
ones are copied in.

Kept from the old suite: nothing — the few project-specific checks (save roundtrip,
assets) are re-added in `tests/test_project_*.py` by hand.

Run:  py -3.15 tools/adopt_tests.py [--dry-run]
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "tests"
LEGACY = ROOT / "tests_legacy"
CANONICAL = Path(r"E:\emporium\app\python_core\tests")


def main(argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    if not CANONICAL.is_dir():
        print(f"canonical tests not found: {CANONICAL}")
        return 2

    moved = 0
    for path in sorted(LOCAL.glob("test_*.py")):
        destination = LEGACY / path.name
        print(f"  archive {path.name}")
        if not dry_run:
            LEGACY.mkdir(exist_ok=True)
            shutil.move(str(path), str(destination))
        moved += 1

    copied = 0
    for source in sorted(CANONICAL.rglob("*")):
        if source.is_dir() or "__pycache__" in source.parts:
            continue
        rel = source.relative_to(CANONICAL)
        destination = LOCAL / rel
        print(f"  copy    {rel.as_posix()}")
        if not dry_run:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        copied += 1

    print(f"archived: {moved}  copied: {copied}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
