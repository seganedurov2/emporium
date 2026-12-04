# -*- coding: utf-8 -*-
"""Add the snake_case names the weekly-tick overlay imports.

The canonical engines export camelCase (``createGoodsLot``, ``getAuctionHouseStaff``);
``emporium_core/project/week.py`` imports the Flask-era snake_case spelling. Editing
the canonical files would reintroduce drift, and the deprecated ``__getattr__``
blocks that used to do this were removed by `tools/sync_core.py`.

This tool makes two narrow edits:

* one grouped ``from x import (a, b)`` block is split into one line per name, then
  every missing snake_case name is written in its camelCase form. The camelCase
  name *is* the canonical name, so there is nothing to keep in sync;
* ``from emporium_core.campaign.constants`` / ``emporium_core.support.roster_sort``
  are repointed at the project overlay (those modules were moved, see
  `tools/move_project_overlays.py`).

Run:  py -3.15 tools/relink_week_imports.py [--dry-run]
"""
from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "emporium_core" / "project" / "week.py"

MODULE_MOVES = {
    "emporium_core.campaign.constants": "emporium_core.project.constants",
    "emporium_core.support.roster_sort": "emporium_core.project.roster_sort",
}

IMPORT_BLOCK = re.compile(r"^from (?P<module>[A-Za-z_][\w.]*) import \($(?P<body>.*?)^\)$", re.M | re.S)
IMPORT_LINE = re.compile(r"^from (?P<module>[A-Za-z_][\w.]*) import (?P<name>[A-Za-z_]\w*)$", re.M)
# ``import emporium_core.engines.capture_ops as cops`` and
# ``from emporium_core.engines import capture_ops as cops``
MODULE_ALIAS = re.compile(
    r"^(?:import (?P<module1>[A-Za-z_][\w.]*) as (?P<alias1>[A-Za-z_]\w*)|"
    r"from (?P<package>[A-Za-z_][\w.]*) import (?P<module2>[A-Za-z_]\w*) as (?P<alias2>[A-Za-z_]\w*))$",
    re.M,
)
# ``cops.is_on_capture_op(`` — an attribute read on one of those aliases.
ATTRIBUTE = re.compile(r"\b(?P<alias>cops|raids|emp|xev|hosp|mkt|mimp|hous|preg|psy|races|rest|slave|strip|syn|bld)\.(?P<name>[a-z_][a-z0-9_]*)\b")


def camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(part.capitalize() for part in rest)


def _module_has(module_name: str, name: str) -> bool | None:
    try:
        module = importlib.import_module(module_name)
    except Exception:
        return None
    return hasattr(module, name)


def _fix_block(match: re.Match[str]) -> str:
    module_name = match.group("module")
    names = [line.strip().rstrip(",") for line in match.group("body").splitlines() if line.strip()]
    lines = []
    for name in names:
        if name.startswith("#") or not name:
            continue
        target = name.split(" as ")[0].strip()
        has = _module_has(module_name, target)
        if has is False:
            renamed = camel(target)
            if _module_has(module_name, renamed):
                lines.append(f"from {module_name} import {renamed} as {target}")
                continue
        lines.append(f"from {module_name} import {target}")
    return "\n".join(lines)


def _fix_line(match: re.Match[str]) -> str:
    module_name = match.group("module")
    name = match.group("name")
    if _module_has(module_name, name) is False and _module_has(module_name, camel(name)):
        return f"from {module_name} import {camel(name)} as {name}"
    return match.group(0)


def _rename_attributes(text: str, aliases: dict[str, str]) -> tuple[str, int]:
    """Rewrite ``cops.is_on_capture_op`` -> ``cops.isOnCaptureOp`` where the camelCase exists."""
    renames: dict[tuple[str, str], str] = {}
    for alias, module_name in aliases.items():
        try:
            module = importlib.import_module(module_name)
        except Exception:
            continue
        for attribute in dir(module):
            if not attribute.islower() or "_" in attribute or not attribute[0].isalpha():
                continue
            renames[(alias, attribute)] = attribute
    # build the snake -> camel map the other way: every camelCase export gets its
    # snake_case spelling as an attribute name to look for
    snake_for: dict[tuple[str, str], str] = {}
    for alias, module_name in aliases.items():
        try:
            module = importlib.import_module(module_name)
        except Exception:
            continue
        for attribute in dir(module):
            if not attribute.islower() and attribute[0].islower() and "_" not in attribute:
                # iPhoneCase/сamelCase -> snake_case
                snake = re.sub(r"(?<!^)(?=[A-Z])", "_", attribute).lower()
                if snake != attribute:
                    snake_for[(alias, snake)] = attribute

    changed = 0

    def repl(match: re.Match[str]) -> str:
        nonlocal changed
        alias, name = match.group("alias"), match.group("name")
        replacement = snake_for.get((alias, name))
        if replacement is None:
            return match.group(0)
        changed += 1
        return f"{alias}.{replacement}"

    return ATTRIBUTE.sub(repl, text), changed


def main(argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    text = TARGET.read_text(encoding="utf-8")
    result = text
    for old, new in MODULE_MOVES.items():
        result = result.replace(f"from {old} import", f"from {new} import")
    result = IMPORT_BLOCK.sub(_fix_block, result)
    result = IMPORT_LINE.sub(_fix_line, result)
    aliases = {
        (match.group("alias1") or match.group("alias2")): (
            match.group("module1") or f"{match.group('package')}.{match.group('module2')}"
        )
        for match in MODULE_ALIAS.finditer(result)
    }
    # Classes imported by name: ``syn.calculate_venue_synergies(...).totalRevenueMultiplier``
    # needs the class *attribute*, not a module export. Map every imported class that
    # has a snake_case field to ``Alias.camelCase`` as well.
    for match in IMPORT_LINE.finditer(result):
        module_name, name = match.group("module"), match.group("name")
        try:
            module = importlib.import_module(module_name)
            imported = getattr(module, name)
        except Exception:
            continue
        fields = getattr(imported, "__dataclass_fields__", None)
        if not fields:
            continue
        for field in fields:
            if "_" not in field:
                continue
            snake_for[(name, field)] = field
    result, attribute_changes = _rename_attributes(result, aliases)
    changed = sum(1 for a, b in zip(text.splitlines(), result.splitlines()) if a != b)
    print(f"import lines rewritten: {changed}  attributes renamed: {attribute_changes}")
    if not dry_run and result != text:
        TARGET.write_text(result, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
