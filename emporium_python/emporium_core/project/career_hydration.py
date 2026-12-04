"""Rebuild the arena career record from its saved (camelCase dict) shape.

The campaign save stores ``shooterCareer`` as JSON, but ``advanceArenaSeason`` reads
``career.season``, ``career.profile`` and ``career.challenges`` as dataclasses. This
module bridges the two without touching the canonical tree.
"""
from __future__ import annotations

from typing import Any


def _snake(name: str) -> str:
    out = []
    for index, char in enumerate(name):
        if char.isupper() and index:
            out.append("_")
        out.append(char.lower())
    return "".join(out)


def _fill(cls: Any, data: Any) -> Any:
    """``cls(**data)`` with camelCase -> snake_case and unknown keys dropped."""
    import dataclasses

    if data is None or isinstance(data, cls):
        return data
    if not isinstance(data, dict):
        return data
    allowed = {field.name for field in dataclasses.fields(cls)}
    values = {}
    for key, value in data.items():
        target = key if key in allowed else _snake(key)
        if target in allowed:
            values[target] = value
    try:
        return cls(**values)
    except TypeError:
        return data


#: Save lists whose records the engines read as dataclasses (the type lives in the
#: engine module that owns the record).
RECORD_LISTS: dict[str, tuple[str, str]] = {
    # `caravans` and capture operations are read both as objects (`caravan.id`) and as
    # mappings (`caravan.get("status")`), so they become ``Bag``: a dict that also
    # answers attribute reads.
    "caravans": ("emporium_core.engines.caravan_raids", "Caravan"),
    "captureOperations": ("emporium_core.engines.capture_ops", "CaptureOperation"),
}


def hydrate_records(state: dict[str, Any]) -> dict[str, Any]:
    """Rebuild the non-character record lists (caravans, capture operations)."""
    from emporium_core.project.bags import bag

    result = dict(state)
    for key in RECORD_LISTS:
        values = result.get(key)
        if isinstance(values, list):
            result[key] = [bag(item) for item in values]
    return result


def hydrate_career(career: Any) -> Any:
    """The saved career dict with ``season`` / ``profile`` / ``challenges`` rebuilt."""
    from emporium_core.arena import career as career_module

    save_cls = getattr(career_module, "ShooterCareerSave", None)
    if save_cls is None or career is None or isinstance(career, save_cls):
        return career
    if not isinstance(career, dict):
        return career

    from emporium_core.arena.career import CareerProfile

    rebuilt = dict(career)
    if rebuilt.get("season") is not None:
        rebuilt["season"] = _fill(career_module.ArenaSeasonState, rebuilt["season"])
    if rebuilt.get("profile") is not None:
        rebuilt["profile"] = _fill(CareerProfile, rebuilt["profile"])
    if rebuilt.get("challenges") is not None:
        rebuilt["challenges"] = dict(rebuilt["challenges"])
    return _fill(save_cls, rebuilt)
