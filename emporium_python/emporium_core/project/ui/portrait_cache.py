# -*- coding: utf-8 -*-
"""Portrait cache in ``%APPDATA%\\Emporium\\cache``: built at install, not at start.

A 96 px avatar costs a JPEG decode (~40 ms with Pillow). A roster page shows 8-24
of them and the app warms up to 80, so on a cold start a few thousand decodes would
be needed. Instead every avatar is rendered once into the user data folder — by the
installer (``tools/prewarm_appdata.py``) or, if that folder was copied without the
cache, by the first start.

The UI never touches these functions directly: ``widgets.photo()`` looks here first
and only falls back to decoding the original JPEG when a variant is missing.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

# Bump when the crop/mask algorithm below changes: old variants are ignored.
CACHE_VERSION = 1
AVATAR_SIZE = 96


def app_data_dir() -> Path:
    """``%APPDATA%\\Emporium`` (or ``~/Emporium``), created on demand."""
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = Path(base) / "Emporium"
    path.mkdir(parents=True, exist_ok=True)
    return path


def cache_dir(create: bool = True) -> Path:
    path = app_data_dir() / "cache"
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path


def avatar_path(source: Path | str, size: int = AVATAR_SIZE) -> Path:
    """Variant path for a source portrait: ``cache/avatars/v1/<size>/<rel>.png``.

    ``source`` is expected to live under the ``portraits/`` folder of the asset
    tree; anything else is hashed into a flat name.
    """
    src = Path(source)
    parts = src.with_suffix("").parts
    try:
        index = parts.index("portraits")
        rel = Path(*parts[index + 1:])
    except ValueError:
        digest = hashlib.sha1(str(src).encode("utf-8")).hexdigest()[:16]
        rel = Path(digest)
    return cache_dir(False) / "avatars" / f"v{CACHE_VERSION}" / str(size) / rel.with_suffix(".png")


def render_avatar(source: Path | str, size: int = AVATAR_SIZE) -> Path | None:
    """Render one avatar variant (square crop + rounded mask) and return its path."""
    from PIL import Image, ImageDraw

    src = Path(source)
    out = avatar_path(src, size)
    try:
        with Image.open(src) as img:
            img = img.convert("RGB")
            width, height = img.size
            side = min(width, height)
            left = (width - side) // 2
            top = max(0, int((height - side) * 0.10))
            img = img.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)
            mask = Image.new("L", (size, size), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 8, fill=255)
            frame = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            frame.paste(img, (0, 0), mask)
        out.parent.mkdir(parents=True, exist_ok=True)
        # already RGBA with a mask: keep it as a PNG, never re-composite
        frame.save(out, "PNG")
    except Exception:
        return None
    return out


def build_cache(portraits_root: Path, sizes: tuple[int, ...] = (AVATAR_SIZE,), limit: int | None = None) -> dict[str, int]:
    """Render every portrait under ``portraits_root`` into the avatar cache."""
    stats = {"total": 0, "written": 0, "skipped": 0, "failed": 0, "bytes": 0}
    if not portraits_root.is_dir():
        return stats
    files = sorted(p for p in portraits_root.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".webp", ".png"})
    if limit:
        files = files[:limit]
    stats["total"] = len(files) * len(sizes)
    for src in files:
        for size in sizes:
            out = avatar_path(src, size)
            if out.is_file() and out.stat().st_size > 0:
                stats["skipped"] += 1
                continue
            if render_avatar(src, size) is None:
                stats["failed"] += 1
                continue
            stats["written"] += 1
            stats["bytes"] += out.stat().st_size
    return stats
