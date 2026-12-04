# -*- coding: utf-8 -*-
"""Move this project's own overlays out of `emporium_core/`.

The canonical core (`E:\\emporium\\app\\python_core\\src\\emporium_core`) has no desktop
UI, no `campaign/week.py` and no `desktop/service.py`. Those files were written here
and lived next to the canonical modules, so `tools/sync_core.py` would happily copy
the canonical `ui/` shim over them (and, with `--prune`, move them to
`legacy/import_compat/`).

This one-off tool moves them to `emporium_core/project/`, which `sync_core.py`
skips. It also rewrites the imports inside them and in the rest of the tree:

    emporium_core.ui.*        -> emporium_core.project.ui.*
    emporium_core.campaign.week -> emporium_core.project.week
    emporium_core.campaign.constants -> emporium_core.project.constants
    emporium_core.desktop.*   -> emporium_core.project.desktop.*
    emporium_core.support.roster_sort -> emporium_core.project.roster_sort

Run:  py -3.15 tools/move_project_overlays.py [--dry-run]
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "emporium_core"
PROJECT = CORE / "project"

# source path under emporium_core/ -> destination path under emporium_core/project/
MOVES = {
    "ui": "ui",
    "desktop": "desktop",
    "campaign/week.py": "week.py",
    "campaign/constants.py": "constants.py",
    "support/roster_sort.py": "roster_sort.py",
}

REPLACEMENTS = [
    ("emporium_core.ui", "emporium_core.project.ui"),
    ("emporium_core.desktop", "emporium_core.project.desktop"),
    ("emporium_core.campaign.week", "emporium_core.project.week"),
    ("emporium_core.campaign.constants", "emporium_core.project.constants"),
    ("emporium_core.campaign import week", "emporium_core.project import week"),
    ("emporium_core.campaign import constants", "emporium_core.project import constants"),
    ("emporium_core.support.roster_sort", "emporium_core.project.roster_sort"),
]

PACKAGE_INIT = '"""Project overlay: desktop shell and the weekly tick (not in the canonical core)."""\n'


def _rewrite_tree(dry_run: bool) -> int:
    changed = 0
    targets = list(PROJECT.rglob("*.py")) if PROJECT.is_dir() else []
    targets += [
        ROOT / "main.py",
        ROOT / "emporium.spec",
        ROOT / "tools" / "ui_probe.py",
        ROOT / "tools" / "screenshot.py",
        ROOT / "tools" / "snap.py",
        ROOT / "tools" / "prewarm_appdata.py",
        ROOT / "tools" / "write_version.py",
    ]
    targets += list((ROOT / "tests").glob("*.py"))
    for path in targets:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        new = text
        for old, replacement in REPLACEMENTS:
            new = new.replace(old, replacement)
        if new == text:
            continue
        changed += 1
        print(f"  rewrite {path.relative_to(ROOT)}")
        if not dry_run:
            path.write_text(new, encoding="utf-8")
    return changed


def main(argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    PROJECT.mkdir(exist_ok=True)
    if not (PROJECT / "__init__.py").exists() and not dry_run:
        (PROJECT / "__init__.py").write_text(PACKAGE_INIT, encoding="utf-8")

    for source, destination in MOVES.items():
        src = CORE / source
        dst = PROJECT / destination
        if not src.exists():
            print(f"  skip   {source} (already moved)")
            continue
        print(f"  move   {source} -> project/{destination}")
        if dry_run:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
            shutil.rmtree(src)
        else:
            shutil.move(str(src), str(dst))

    # campaign/ and support/ keep only canonical modules now; make sure the
    # package initializer does not import the moved ones.
    init = CORE / "campaign" / "__init__.py"
    if init.is_file() and not dry_run:
        text = init.read_text(encoding="utf-8")
        new = text.replace("    week,\n", "")
        new = re.sub(r'\n\s*"week",', "", new)
        if new != text:
            init.write_text(new, encoding="utf-8")
            print("  rewrite emporium_core/campaign/__init__.py")

    changed = _rewrite_tree(dry_run)
    print(f"files rewritten: {changed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
