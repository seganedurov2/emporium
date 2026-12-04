"""Shim: emporium_core.app.sections -> app/services/sections.py."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_ROOT = Path(r"E:\emporium\emporium_python\app")


def _load(name: str):
    path = _ROOT / 'services' / f'{name}.py'
    if not path.exists():
        raise ImportError(name)
    module_name = 'emporium_core._legacy_app_' + name
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    sys.path.append(str(_ROOT.parent))
    spec.loader.exec_module(module)
    return module


sections = _load('sections')
