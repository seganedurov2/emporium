# -*- coding: utf-8 -*-
"""Repair the cp1251 mojibake in the project-overlay files.

``week.py`` and ``constants.py`` were saved after the text had been decoded as
cp1251 once: ``"погодные"`` is stored as ``"РїРѕРіРѕРґРЅС‹Рµ"``. Reversing it needs a
*byte* round trip, not ``str.encode("cp1251")`` — several of the characters cp1251
decodes to (``‹``, ``™``, ``\x98``) are not in the encoder's table, so ``encode`` raises
and the fragment is left broken.

``bytes([b]).decode("cp1251")`` covers all 256 bytes, so the reverse table below
maps every decoded character back to its original byte.

Run:  py -3.15 tools/fix_week_text.py [--dry-run]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = [
    ROOT / "emporium_core" / "project" / "week.py",
    ROOT / "emporium_core" / "project" / "constants.py",
]

# cp1251 decode table, inverted: decoded char -> original byte. Bytes that cp1251
# leaves undefined ($98, $A0, ...) are spelled as their identical Latin-1 code point:
# UTF-8 text never carries those, so they only ever appear in damaged runs.
_REVERSE: dict[str, int] = {}
for _byte in range(256):
    try:
        _REVERSE[bytes([_byte]).decode("cp1251")] = _byte
    except UnicodeDecodeError:
        _REVERSE[chr(_byte)] = _byte

# A run of UTF-8 multibyte sequences (the damaged Cyrillic text).
PATTERN = re.compile(rb"(?:[\xc2-\xf4][\x80-\xbf])+")


def _reverse_cp1251(text: str) -> bytes | None:
    out = bytearray()
    for char in text:
        byte = _REVERSE.get(char)
        if byte is None:
            return None
        out.append(byte)
    return bytes(out)


def _maybe_fix(fragment: bytes) -> bytes:
    try:
        text = fragment.decode("utf-8")
    except UnicodeDecodeError:
        return fragment
    # Only touch runs that actually contain Cyrillic (real Russian text is intact).
    if not any("\u0400" <= char <= "\u04ff" for char in text):
        return fragment
    raw = _reverse_cp1251(text)
    if raw is None:
        return fragment
    try:
        repaired = raw.decode("utf-8")
    except UnicodeDecodeError:
        return fragment
    return repaired.encode("utf-8")


def fix_file(path: Path, dry_run: bool) -> int:
    raw = path.read_bytes()
    fixed = 0

    def repl(match: re.Match[bytes]) -> bytes:
        nonlocal fixed
        original = match.group(0)
        repaired = _maybe_fix(original)
        if repaired != original:
            fixed += 1
        return repaired

    result = PATTERN.sub(repl, raw)
    if not dry_run and result != raw:
        path.write_bytes(result)
    return fixed


def main(argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    total = 0
    for path in TARGETS:
        if not path.is_file():
            print(f"  skip {path.relative_to(ROOT)} (missing)")
            continue
        fixed = fix_file(path, dry_run)
        print(f"  {path.relative_to(ROOT)}: {fixed} fragments")
        total += fixed
    print(f"fragments repaired: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
