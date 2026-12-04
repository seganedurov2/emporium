# -*- coding: utf-8 -*-
"""Rebuild the character list after a save is migrated.

``save_state.migrateCampaignState`` normalises ``roster`` / ``marketPool`` into plain
dicts (that is what the web client stores). The engines, on the other hand, work on
``Character`` dataclasses: ``capture_ops.isOnCaptureOp`` reads ``getattr(c, ...)`` and
would return ``None`` for a dict, and ``advance_campaign_week`` would lose every
character change it computes.

This module adds the missing bridge to the project overlay (not to the canonical
tree, which must stay in sync):

    emporium_core.project.state.replace_save_state.save_to_state(raw) -> dict
    emporium_core.project.state.replace_save_state.migrate_to_state(raw) -> dict

The returned dict is the migrated save with ``roster``, ``marketPool`` and
``employeeCandidates`` as ``Character`` objects, which is exactly the shape the
weekly tick expects.
"""
from __future__ import annotations

import dataclasses
import re
from typing import Any

from emporium_core.game_types import Character
from emporium_core.project.career_hydration import hydrate_career, hydrate_records
from emporium_core.save_state import migrateCampaignState

# Characters the engines read as dataclasses. `employeeCandidates` is *not* here:
# candidates are `Employee` records (specialty/skill/wage), not characters.
CHARACTER_LISTS = ("roster", "marketPool")
_FIELDS = set(Character.__dataclass_fields__)  # type: ignore[attr-defined]

# Nested records the weekly tick reads as objects. ``save_state`` keeps them as dicts
# (the web shape); the engines expect the dataclasses from ``game_types``.
_NESTED: dict[str, str] = {
    "pregnancy": "PregnancyState",
    "pleasureStats": "PleasureStats",
}


def _nested_class(name: str) -> type | None:
    from emporium_core import game_types as types_module

    return getattr(types_module, name, None)


def _hydrate_nested(value: Any, class_name: str) -> Any:
    """Rebuild a nested record, keeping keys the dataclass does not model.

    A nested dataclass is often a *partial* view (``PleasureStats`` is ``slots`` with a
    single field; the save also carries ``totalEarnings``). Slots classes cannot be
    extended at runtime, so a record with extra keys is **not** rebuilt — it stays a
    dict and the engines read it through ``_get()``, which handles both shapes. Dropping
    the extra keys would silently lose money the weekly tick reads back.
    """
    cls = _nested_class(class_name)
    if cls is None or value is None or isinstance(value, cls):
        return value
    if not isinstance(value, dict):
        return value
    allowed = {field.name for field in dataclasses.fields(cls)}
    extras = set(value) - allowed
    slots = tuple(getattr(cls, "__slots__", ()) or ())
    if extras and slots:
        return value
    try:
        instance = cls(**{key: item for key, item in value.items() if key in allowed})
    except TypeError:
        return value
    for key, item in value.items():
        if key not in allowed:
            try:
                setattr(instance, key, item)
            except (AttributeError, TypeError):
                pass
    return instance


def character_from_dict(data: Any) -> Character:
    """Tolerant rebuild: unknown keys are dropped, nested records become ``Bag``.

    ``Bag`` (see ``bags.py``) is a dict that also answers attribute reads, which is
    what the canonical engines expect from ``pregnancy``, ``pleasureStats`` and the
    other nested records — and it keeps every key the save carries.
    """
    from emporium_core.project.bags import bag

    if isinstance(data, Character):
        return data
    if not isinstance(data, dict):
        raise TypeError(f"cannot rebuild a character from {type(data).__name__}")
    clean = {key: value for key, value in data.items() if key in _FIELDS}
    for key in _NESTED:
        if key in clean:
            clean[key] = bag(clean[key])
    for key, value in clean.items():
        if isinstance(value, dict):
            clean[key] = bag(value)
    clean.setdefault("id", "")
    clean.setdefault("name", "Безымянный")
    return Character(**clean)  # type: ignore[arg-type]


def _employee_class() -> type | None:
    from emporium_core.types import EmployeeCandidate

    return EmployeeCandidate


def _slots(cls: type) -> bool:
    return getattr(cls, "__slots__", None) is not None or "__slots__" in getattr(cls, "__dict__", {})


def employee_from_dict(data: Any) -> Any:
    """Rebuild an employee / candidate record from its saved camelCase shape."""
    employee_cls = _employee_class()
    if employee_cls is None or isinstance(data, employee_cls) or not isinstance(data, dict):
        return data
    allowed = {field.name for field in dataclasses.fields(employee_cls)}
    record: dict[str, Any] = {}
    for key, value in data.items():
        if key in allowed:
            record[key] = value
        else:
            snake = re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()
            if snake in allowed:
                record[snake] = value
    # A slots dataclass keeps every field it declares; if one has no default we
    # cannot rebuild the record and the caller's dict is the safer value.
    try:
        return employee_cls(**record)
    except TypeError:
        return data


#: Employee lists: rebuilt with `employee_from_dict`, not as characters.
EMPLOYEE_LISTS = ("employees", "employeeCandidates")


def hydrate_characters(state: dict[str, Any]) -> dict[str, Any]:
    """``state`` with every character / employee list turned into dataclasses."""
    result = dict(state)
    for key in CHARACTER_LISTS:
        values = result.get(key)
        if isinstance(values, list):
            rebuilt = []
            for item in values:
                try:
                    rebuilt.append(character_from_dict(item))
                except (TypeError, ValueError):
                    continue
            result[key] = rebuilt
    for key in EMPLOYEE_LISTS:
        values = result.get(key)
        if isinstance(values, list):
            result[key] = [employee_from_dict(item) for item in values]
    if result.get("shooterCareer") is not None:
        result["shooterCareer"] = hydrate_career(result["shooterCareer"])
    return hydrate_records(result)


def migrate_to_state(raw: Any) -> dict[str, Any]:
    """Migrate an arbitrary save payload and hydrate its character lists."""
    return hydrate_characters(migrateCampaignState(raw))
