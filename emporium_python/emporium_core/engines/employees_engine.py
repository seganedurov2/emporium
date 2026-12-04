"""Deprecated name: re-exported from emporium_core.engines.employees."""
from __future__ import annotations

from emporium_core.engines import employees as _module
from emporium_core.engines import *  # noqa: F401,F403


def __getattr__(name):  # re-export anything the module defines
    return getattr(_module, name)
