"""Project overlay: desktop shell and the weekly tick (not in the canonical core).

The canonical tree at ``E:\\emporium\\app\\python_core\\src\\emporium_core`` is the source of
truth for the engines; everything that is only this project's — the Tk desktop app,
the save service and the weekly tick — lives here so ``tools/sync_core.py`` never
overwrites it.
"""
from __future__ import annotations

__all__: list[str] = []
