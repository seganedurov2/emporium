# -*- coding: utf-8 -*-
"""Merge the canonical engines into this project and keep old module names alive.

Canonical copy: E:\\emporium\\app\\python_core\\src\\emporium_core (tracked in git,
newer, carries save_state / campaign / calendar / arena / gui). This project keeps
ui imports (`emporium_core.engines.game_engine`) from the Flask app and its tests.

Rules:
  * canonical file -> same path
  * `project/` is this project's own code (desktop UI, weekly tick, save
    service) and is never touched
  * if the local file does NOT exist in canonical, it is kept and copied to
    `legacy/import_compat/` so it never shadows a canonical module again
  * the import_compat / legacy modules are installed as `sys.modules` aliases
    from emporium_core/__init__.py

Run:  py -3.15 tools/sync_core.py [--check] [--remove-legacy] [--prune]

`--prune` additionally deletes local `engines/*` modules that do not exist in the
canonical tree (one-off clean-up of the `*_fix*.py` patch modules) and every
local-only module under `engines/` after it was copied to `legacy/import_compat/`.
"""
from __future__ import annotations

import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "emporium_core"
CANONICAL = Path(r"E:\emporium\app\python_core\src\emporium_core")
COMPAT = LOCAL / "legacy" / "import_compat"

# Modules the Flask app / tests import; they must keep their old names.
# `venue_engines.py` is deliberately absent: it re-exported `engines.venues`, which
# the canonical tree never had. Old code gets the compat module instead.
KEEP_NAMES = {
    "engines/game_engine.py",
    "engines/market_economy.py",
    "engines/city_economy.py",
    "engines/employees_engine.py",
    "engines/buildings_engine.py",
    "engines/events.py",
    "engines/portraits.py",
}

# Compat engine modules an old name resolves to, and modules that only exist in
# `app/` (the Flask UI tree) but are still imported as `emporium_core.app.*`.
ENGINE_ALIASES = {
    "game_engine": "character_factory",
    "market_economy": "market_economy",
    "employees_engine": "employees",
    "buildings_engine": "buildings",
    "events": "events",
    "city_economy": None,  # no canonical counterpart: keep the compat module
}
ROOT_FOLDER_ALIASES = {"app": ROOT / "app"}  # emporium_core.app.* -> app/*


def _relatives(root: Path) -> dict[str, Path]:
    return {p.relative_to(root).as_posix(): p for p in root.rglob("*.py")}


def _alias_name(rel: str) -> str:
    return "emporium_core." + rel[: -len(".py")].replace("/", ".")


def sync(check: bool = False, remove_legacy: bool = False, prune: bool = False) -> int:
    if not CANONICAL.is_dir():
        print(f"canonical core not found: {CANONICAL}")
        return 2
    local = _relatives(LOCAL)
    canonical = _relatives(CANONICAL)
    drift: list[str] = []
    copied: list[str] = []
    kept: list[str] = []
    pruned: list[str] = []

    for rel, src in sorted(canonical.items()):
        if rel.startswith("legacy/") or rel.startswith("project/"):
            continue
        dst = LOCAL / rel
        same = dst.exists() and filecmp.cmp(src, dst, shallow=False)
        if not same:
            drift.append(rel)
            if not check:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                copied.append(rel)

    keep_contains = {rel.rsplit("/", 1)[0] for rel in KEEP_NAMES if "/" in rel}

    for rel in sorted(local):
        if rel in canonical or rel.startswith("legacy/") or rel.startswith("project/"):
            continue
        kept.append(rel)
        if check:
            continue
        # this project's own code (desktop UI, weekly tick, save service) lives
        # under `project/`; the canonical tree has an unrelated `ui/` import shim
        if rel.startswith("project/"):
            continue
        # Project-owned trees (desktop UI, the Flask-era app shell) are never
        # moved: only `engines/*` and the package root are the canonical area.
        if not rel.startswith("engines/") and "/" in rel:
            continue
        dst = COMPAT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists() or not filecmp.cmp(LOCAL / rel, dst, shallow=False):
            shutil.copy2(LOCAL / rel, dst)
        if rel in KEEP_NAMES:
            continue
        # a module that only exists here keeps working, but from the compat dir
        (LOCAL / rel).unlink()
        if prune and rel.startswith("engines/"):
            pruned.append(rel)

    if not remove_legacy:
        # private modules (`_xxx.py`) are imported by name from tests / helpers
        for rel in kept:
            if not rel.startswith("engines/"):
                continue
            src = LOCAL / rel
            if not src.exists():  # already moved to the compat dir above
                continue
            (COMPAT / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, COMPAT / rel)

    # replace the renamed engine modules with one-line re-exports
    if not check:
        for short, canonical_module in ENGINE_ALIASES.items():
            if canonical_module is None:
                continue
            rel = f"engines/{short}.py"
            target = LOCAL / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                f'"""Deprecated name: re-exported from emporium_core.engines.{canonical_module}."""\n'
                "from __future__ import annotations\n\n"
                f"from emporium_core.engines import {canonical_module} as _module\n"
                "from emporium_core.engines import *  # noqa: F401,F403\n\n\n"
                "def __getattr__(name):  # re-export anything the module defines\n"
                "    return getattr(_module, name)\n",
                encoding="utf-8",
            )
        for rel, src_root in ROOT_FOLDER_ALIASES.items():
            target = LOCAL / "app"
            if not (src / "sections.py").exists() or target.exists():
                continue
            target.mkdir(parents=True, exist_ok=True)
            (target / "__init__.py").write_text(
                '"""Shim: emporium_core.app.sections -> app/services/sections.py."""\n\n'
                "from __future__ import annotations\n\nimport importlib.util\nimport sys\nfrom pathlib import Path\n\n"
                f"_ROOT = Path(r\"{src_root}\")\n\n\n"
                "def _load(name: str):\n"
                "    path = _ROOT / 'services' / f'{name}.py'\n"
                "    if not path.exists():\n"
                "        raise ImportError(name)\n"
                "    module_name = 'emporium_core._legacy_app_' + name\n"
                "    if module_name in sys.modules:\n"
                "        return sys.modules[module_name]\n"
                "    spec = importlib.util.spec_from_file_location(module_name, path)\n"
                "    module = importlib.util.module_from_spec(spec)\n"
                "    sys.modules[module_name] = module\n"
                "    sys.path.append(str(_ROOT.parent))\n"
                "    spec.loader.exec_module(module)\n"
                "    return module\n\n\n"
                "sections = _load('sections')\n",
                encoding="utf-8",
            )

    stray = sorted(p.name for p in (COMPAT / "engines").glob("*.py")) if (COMPAT / "engines").is_dir() else []
    aliases = [
        _alias_name(p.relative_to(COMPAT).as_posix())
        for p in COMPAT.rglob("*.py")
        if p.name != "__init__.py"
    ]

    print(f"canonical files : {len(canonical)}")
    print(f"drift (need sync): {len(drift)}")
    for rel in drift[:20]:
        print("   ~", rel)
    print(f"copied now      : {len(copied)}")
    print(f"local-only kept : {len(kept)} -> {COMPAT}")
    print(f"pruned engines  : {len(pruned)}")
    for rel in pruned:
        print("   -", rel)
    for rel in kept:
        print("   +", rel)
    print(f"compat aliases  : {len(aliases)}")
    print(f"compat engine files: {len(stray)}")

    if not check and aliases:
        marker = "\n".join(sorted(aliases))
        (COMPAT / "ALIASES.txt").write_text(marker + "\n", encoding="utf-8")

    if check:
        return 1 if drift else 0
    return 0


if __name__ == "__main__":
    args = set(sys.argv[1:])
    raise SystemExit(sync(check="--check" in args, prune="--prune" in args))
