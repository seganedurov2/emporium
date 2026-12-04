"""Compatibility exports for the Flask-era module names.

The canonical tree renamed some engine modules. The original implementations of
the Flask-era modules live in `legacy/import_compat/engines/` and are registered
here under their old names, so `from emporium_core.engines.game_engine import …`
(used by the Flask pages and the original test-suite) keeps working.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_COMPAT = Path(__file__).resolve().parent / "import_compat"


def _load_from_path(name: str, path: Path):
    module_name = f"emporium_core.legacy.import_compat.engines.{name}"
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def install() -> list[str]:
    installed: list[str] = []
    engines_dir = _COMPAT / "engines"
    if not engines_dir.is_dir():
        return installed
    for path in sorted(engines_dir.glob("*.py")):
        name = path.stem
        if name.startswith("_"):
            continue
        alias = f"emporium_core.engines.{name}"
        if alias in sys.modules:
            continue
        try:
            module = _load_from_path(name, path)
        except Exception:
            continue
        if module is None:
            continue
        sys.modules[alias] = module
        package = sys.modules.get("emporium_core.engines")
        if package is not None:
            setattr(package, name, module)
        installed.append(alias)
    return installed
