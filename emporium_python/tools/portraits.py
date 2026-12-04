# -*- coding: utf-8 -*-
"""Baseline portrait pipeline: WebP originals -> small JPEG copies for the exe."""
from __future__ import annotations

import time
from pathlib import Path

from PIL import Image

LONG_SIDE = 512
QUALITY = 82
SEX_DIRS = {"women", "men", "trans"}


def _target_for(src: Path, root: Path, dest: Path) -> Path:
    rel = src.relative_to(root)
    return dest / rel.with_suffix(".jpg")


def build_baseline(
    source: Path,
    dest: Path,
    limit: int | None = None,
    force: bool = False,
    log_every: int = 200,
) -> dict[str, int]:
    """Convert every `.webp` under `source` into a JPEG under `dest`."""
    if not source.is_dir():
        raise FileNotFoundError(f"portrait source not found: {source}")

    files: list[Path] = []
    for sex_dir in sorted(SEX_DIRS):
        for path in sorted(source.glob(f"*/{sex_dir}/*.webp")):
            files.append(path)
    if limit:
        files = files[:limit]

    stats = {"total": len(files), "converted": 0, "skipped": 0, "failed": 0, "bytes": 0}
    started = time.time()

    for index, src in enumerate(files, start=1):
        out = _target_for(src, source, dest)
        if out.exists() and not force and out.stat().st_mtime >= src.stat().st_mtime:
            stats["skipped"] += 1
            continue
        try:
            with Image.open(src) as img:
                img = img.convert("RGB")
                img.thumbnail((LONG_SIDE, LONG_SIDE), Image.Resampling.LANCZOS)
                out.parent.mkdir(parents=True, exist_ok=True)
                img.save(out, "JPEG", quality=QUALITY, optimize=True, progressive=True)
            stats["converted"] += 1
            stats["bytes"] += out.stat().st_size
        except Exception as exc:  # a broken file must not stop the batch
            stats["failed"] += 1
            print(f"  FAILED {src.name}: {exc}")

        if index % log_every == 0:
            elapsed = time.time() - started
            rate = index / elapsed if elapsed else 0
            print(f"  {index}/{len(files)}  {rate:.0f} files/s  {stats['bytes'] / 1e6:.1f} MB written")

    elapsed = time.time() - started
    print(
        f"portraits: {stats['total']} files, converted {stats['converted']}, "
        f"skipped {stats['skipped']}, failed {stats['failed']}, "
        f"{stats['bytes'] / 1e6:.1f} MB in {elapsed:.0f}s -> {dest}"
    )
    return stats
