"""Config for the canonical core test suite.

`tests/` mirrors `E:\\emporium\\app\\python_core\\tests` (see `tools/adopt_tests.py`); the
Flask-era tests that imported `emporium_core.types.Character` and snake_case engine
functions live in `tests_legacy/` and are no longer collected.

No compatibility shims here on purpose: the suite must pass against the canonical
API. The only things added are the import path, the fixture anchor and the layout
differences of a portable checkout.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = Path(__file__).resolve().parent
for _entry in (ROOT, TESTS_DIR):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))

# `emporium_core.gui` / `gui_simulator` need a Tk-enabled interpreter; this one is
# built without `_tkinter`, and the desktop app does not use them.
collect_ignore_glob = ["test_gui.py", "test_gui_simulator.py"]


def _install_fixture_anchor() -> None:
    """Make the golden fixtures resolvable without the original tree.

    The canonical suite reaches the Unity fixtures as
    ``Path(__file__).resolve().parents[2] / "unity-project" / "Fixtures"``, i.e. two
    directories above ``tests/``. The reference files normally live at
    ``E:\\emporium\\unity-project``; this checkout keeps a copy at
    ``fixtures/unity-project/Fixtures``.

    The tests are imported under the real path, so ``parents[2]`` cannot be faked.
    Instead the module the tests import from — ``week_fixtures`` — is pinned to a copy
    whose ``__file__`` sits inside ``fixtures/``, which puts ``parents[2]`` on the copy
    for every machine, with or without ``E:\\emporium\\unity-project``.
    """
    canonical = ROOT / "fixtures" / "unity-project" / "week_fixtures.py"
    mirror = ROOT / "fixtures" / "unity-project" / "values" / "week_fixtures.py"
    source = mirror if mirror.is_file() else canonical
    if not source.is_file():
        return
    spec = importlib.util.spec_from_file_location("week_fixtures", source)
    if spec is None or spec.loader is None:
        return
    module = importlib.util.module_from_spec(spec)
    sys.modules["week_fixtures"] = module
    spec.loader.exec_module(module)


_install_fixture_anchor()
