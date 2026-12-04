"""Magic-attribute Bag used by the save -> engine bridge.

Several canonical engines read nested save records as objects
(``c.pregnancy.status``, ``stats.vaginalCount``). Those records are stored as plain
JSON dicts, and the dataclasses they map to are partial, ``slots`` models, so they
cannot be rebuilt without losing keys.

`Bag` is a dict that also answers attribute reads and writes: the engines get the
attribute access they expect, the weekly tick keeps every saved key, and
``asdict()`` on the owner still sees a plain mapping.
"""
from __future__ import annotations

from typing import Any


class Bag(dict):
    """A dict whose keys are readable and writable as attributes."""

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError:
            # The finance snapshot sums several categories; in the web build an
            # absent `revenue.salon` is zero, so are the other categories.
            return 0.0

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value

    def __delattr__(self, name: str) -> None:
        self.pop(name, None)


def bag(value: Any) -> Any:
    """Recursively wrap the nested dicts of ``value`` (lists included)."""
    if isinstance(value, Bag):
        return value
    if isinstance(value, dict):
        return Bag({key: bag(item) for key, item in value.items()})
    if isinstance(value, list):
        return [bag(item) for item in value]
    return value
