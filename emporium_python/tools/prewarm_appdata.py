# -*- coding: utf-8 -*-
"""One-time preparation of ``%APPDATA%\\Emporium`` for an offline copy.

The offline build ships with a prepared game folder; this tool builds the same
folder on the build machine, so the container (portraits cache, logs dir, default
settings) can be copied next to the exe and unpacked by hand on the target PC.

    py -3.15 tools/prewarm_appdata.py --out dist\\appdata [--sizes 96,48]

Output layout (identical to ``%APPDATA%\\Emporium``)::

    <out>\\Emporium\\
        cache\\avatars\\v1\\96\\<region>\\<sex>\\<name>.png
        cache\\avatars\\v1\\48\\...
        logs\\
        settings.json

Only the 96 px variant is needed at runtime (``widgets.photo``); 48 px is for
compact lists and is optional.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _parse(argv: list[str]) -> dict[str, object]:
    options: dict[str, object] = {"out": ROOT / "dist" / "appdata", "sizes": (96,), "limit": None, "clean": False}
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--out" and i + 1 < len(argv):
            options["out"] = Path(argv[i + 1])
            i += 1
        elif arg == "--sizes" and i + 1 < len(argv):
            options["sizes"] = tuple(int(s) for s in argv[i + 1].split(",") if s.strip())
            i += 1
        elif arg == "--limit" and i + 1 < len(argv):
            options["limit"] = int(argv[i + 1])
            i += 1
        elif arg == "--clean":
            options["clean"] = True
        i += 1
    return options


def main(argv: list[str]) -> int:
    import os

    options = _parse(argv)
    out = Path(options["out"]).resolve()
    sizes: tuple[int, ...] = options["sizes"]  # type: ignore[assignment]

    # every cache path is resolved relative to APPDATA when it is first called,
    # so point it at the output BEFORE importing the cache module
    os.environ["APPDATA"] = str(out)
    import emporium_core.project.ui.portrait_cache as portrait_cache

    target_appdata = portrait_cache.app_data_dir()
    if target_appdata != out / "Emporium":
        print(f"APPDATA override failed: {target_appdata} != {out / 'Emporium'}")
        return 2
    if options["clean"] and target_appdata.is_dir():
        shutil.rmtree(target_appdata)
    target_appdata.mkdir(parents=True, exist_ok=True)
    (target_appdata / "logs").mkdir(exist_ok=True)
    (target_appdata / "saves").mkdir(exist_ok=True)

    source = ROOT / "assets" / "portraits"
    if not source.is_dir():
        print(f"portraits not found: {source} (run tools/prepare_assets.py first)")
        return 2

    started = time.time()
    print(f"rendering avatars from {source} -> {portrait_cache.cache_dir()} sizes={sizes}")
    stats = portrait_cache.build_cache(source, sizes=sizes, limit=options["limit"])  # type: ignore[arg-type]
    elapsed = time.time() - started
    print(
        f"avatars: {stats['total']} planned, {stats['written']} written, {stats['skipped']} cached, "
        f"{stats['failed']} failed, {stats['bytes'] / 1e6:.1f} MB in {elapsed:.0f}s"
    )

    settings = {
        "portrait_cache_version": portrait_cache.CACHE_VERSION,
        "portrait_sizes": list(sizes),
        "offline": True,
        "prepared_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    (target_appdata / "settings.json").write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
    size_mb = sum(p.stat().st_size for p in target_appdata.rglob("*") if p.is_file()) / 1e6
    print(f"appdata folder ready: {target_appdata}  ({size_mb:.1f} MB)")
    return 0 if stats["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
