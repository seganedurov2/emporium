# -*- coding: utf-8 -*-
"""Bring local hand-edited engine files under the canonical file lock.

`tools/sync_core.py` now makes the canonical tree the source of truth for every
engine. Two modules had been edited here on purpose (`events.py` kept a compat
re-export, `market_economy.py` was an empty placeholder); the canonical files are
strict supersets of both, so they are overwritten once and the drift check stays
at zero afterwards.

Run:  py -3.15 tools/adopt_canonical.py [--dry-run]
"""
from __future__ import annotations

import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "emporium_core"
CANONICAL = Path(r"E:\emporium\app\python_core\src\emporium_core")


def main(argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    if not CANONICAL.is_dir():
        print(f"canonical core not found: {CANONICAL}")
        return 2
    copied = 0
    for src in sorted(CANONICAL.rglob("*.py")):
        rel = src.relative_to(CANONICAL)
        if rel.parts[0] in {"legacy", "project"}:
            continue
        dst = LOCAL / rel
        if dst.exists() and filecmp.cmp(src, dst, shallow=False):
            continue
        print(f"  adopt {rel.as_posix()}")
        if not dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        copied += 1
    print(f"files adopted: {copied}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
