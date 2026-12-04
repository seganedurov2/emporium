# -*- coding: utf-8 -*-
"""Preload the portrait cache so the first screen is not a wall of grey tiles.

Runs in a daemon thread; the UI never waits for it. Each entry reuses the exact
key/format `emporium_core.project.ui.widgets.photo()` puts in `_PHOTO_CACHE`.
"""
from __future__ import annotations

import threading
from typing import Iterable

_CACHE: dict[tuple[str, int, int], object] = {}


def bind_cache(cache: dict) -> None:
    global _CACHE
    _CACHE = cache


def warm(paths: Iterable[str], size: int, on_done=None, on_progress=None) -> threading.Thread:
    """Load and resize portraits in the background (deduped, failure-tolerant).

    ``on_progress(done, total)`` is called from the worker thread after each
    portrait; ``on_done(done, total)`` once when the loop finishes.
    """
    from emporium_core.project.ui import widgets

    bind_cache(widgets._PHOTO_CACHE)
    unique = sorted({p for p in paths if p})
    total = len(unique)

    def worker() -> None:
        from PIL import Image, ImageDraw

        done = 0
        for rel in unique:
            path = widgets.portrait_path(rel)
            if path is None:
                done += 1
                if on_progress is not None:
                    _safe(on_progress, done, total)
                continue
            key = (str(path), size, size)
            if key in _CACHE:
                done += 1
                if on_progress is not None:
                    _safe(on_progress, done, total)
                continue
            try:
                with Image.open(path) as img:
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
            except Exception:
                done += 1
                if on_progress is not None:
                    _safe(on_progress, done, total)
                continue
            _CACHE[key] = frame  # a PIL image; widgets.photo() converts on first use
            done += 1
            if on_progress is not None:
                _safe(on_progress, done, total)
        if on_done is not None:
            _safe(on_done, done, total)

    thread = threading.Thread(target=worker, name="portrait-preload", daemon=True)
    thread.start()
    return thread


def _safe(fn, *args) -> None:
    try:
        fn(*args)
    except Exception:
        pass
