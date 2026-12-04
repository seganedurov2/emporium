# -*- coding: utf-8 -*-
"""Repair cp1251 mojibake in the project overlay's UI and week modules.

The desktop shell files were saved after their Russian text had been decoded as
cp1251 once: ``"Глобальные"`` is stored as ``"Р“Р»РѕР±Р°Р»СЊРЅС‹Рµ"``. The reverse needs a
*byte* round trip (several of the characters cp1251 decodes to are not in the
encoder's table), and it must be done run by run: a whole-file pass corrupts the
fragments an earlier pass already fixed.

Run:  py -3.15 tools/fix_cp1251.py [--dry-run] [files...]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGETS = [
    ROOT / "emporium_core" / "project" / "ui",
    ROOT / "emporium_core" / "project" / "desktop",
    ROOT / "emporium_core" / "project" / "week.py",
    ROOT / "emporium_core" / "project" / "constants.py",
    ROOT / "emporium_core" / "project" / "roster_sort.py",
]

_REVERSE: dict[str, int] = {}
for _byte in range(256):
    try:
        _REVERSE[bytes([_byte]).decode("cp1251")] = _byte
    except UnicodeDecodeError:
        _REVERSE[chr(_byte)] = _byte

# A run of UTF-8 multibyte sequences.
RUN = re.compile(r"(?:[^\x00-\x7f])+")
CYRILLIC = re.compile("[\u0400-\u04ff]")


def repair_run(run: str) -> str:
    if not CYRILLIC.search(run):
        return run
    try:
        raw = bytes(_REVERSE[char] for char in run)
        decoded = raw.decode("utf-8")
    except (KeyError, UnicodeDecodeError):
        return run
    return decoded if CYRILLIC.search(decoded) else run


def fix_text(text: str) -> tuple[str, int]:
    changed = 0

    def repl(match: re.Match[str]) -> str:
        nonlocal changed
        original = match.group(0)
        repaired = repair_run(original)
        if repaired != original:
            changed += 1
        return repaired

    return RUN.sub(repl, text), changed


def main(argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    targets = [Path(arg) for arg in argv if not arg.startswith("--")] or DEFAULT_TARGETS
    total = 0
    for target in targets:
        files = [target] if target.is_file() else [
            path for path in target.rglob("*.py") if "__pycache__" not in path.parts
        ]
        for path in sorted(files):
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            repaired, changed = fix_text(text)
            if not changed:
                continue
            print(f"  {path.relative_to(ROOT)}: {changed} fragments")
            if not dry_run:
                path.write_text(repaired, encoding="utf-8")
            total += changed
    print(f"fragments repaired: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
