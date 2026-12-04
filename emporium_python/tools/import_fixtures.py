# -*- coding: utf-8 -*-
"""Mirror the reference `unity-project/Fixtures` into a portable location.

The canonical suite resolves the golden fixtures as
``Path(test).resolve().parents[2] / "unity-project" / "Fixtures"`` — the parent of the
project root. That path only exists on the author's machine. This tool copies the
fixtures twice:

* ``fixtures/unity-project/Fixtures`` — the canonical names, for a future
  ``parents[2]`` anchor;
* ``Fixtures/`` next to the project root — what the tests resolve to when this
  project *is* the checkout root (``emporium_python/fixtures/../..`` is
  ``e:\\emporium``).

Run:  py -3.15 tools/import_fixtures.py [--source PATH] [--dry-run]
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCES = [
    Path(r"E:\emporium\app\unity-project\Fixtures"),
    ROOT / "fixtures" / "unity-project" / "Fixtures",
]


def main(argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    source = DEFAULT_SOURCES[0]
    for index, arg in enumerate(argv):
        if arg == "--source" and index + 1 < len(argv):
            source = Path(argv[index + 1])
    if not source.is_dir():
        print(f"fixtures not found: {source}")
        return 2

    destinations = [
        ROOT / "Fixtures",  # parents[2] of tests/ when run from this checkout
        ROOT / "fixtures" / "unity-project" / "Fixtures",  # portable copy
    ]
    copied = 0
    for destination in destinations:
        if destination.resolve() == source.resolve():
            continue
        print(f"  {source} -> {destination}")
        if dry_run:
            continue
        shutil.copytree(source, destination, dirs_exist_ok=True)
        copied += 1
    print(f"mirrors written: {copied}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
