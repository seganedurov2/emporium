"""Wound system — port of ``src/woundEngine.ts``.

A character can carry up to two wounds in different body locations; a third is
fatal, as is a single wound reaching 100 severity. Belly wounds risk
infertility; head/chest wounds have escalating consequences. Pure: callers pass
a character in and receive a new one plus a log line.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from random import random as _default_random
from typing import cast

from emporium_core._js import js_round
from emporium_core.game_types import Character

RandomFn = Callable[[], float]

WoundLocation = str


@dataclass(slots=True)
class Wound:
    id: str
    location: WoundLocation
    severity: float
    receivedWeek: int


@dataclass(frozen=True, slots=True)
class WoundLocationMeta:
    id: WoundLocation
    label: str
    weight: float
    bleed: float


WOUND_LOCATIONS: list[WoundLocationMeta] = [
    WoundLocationMeta("head", "Голова", 1, 9),
    WoundLocationMeta("chest", "Грудь", 1.4, 8),
    WoundLocationMeta("belly", "Живот", 2, 7),
    WoundLocationMeta("left_arm", "Левая рука", 2.2, 4),
    WoundLocationMeta("right_arm", "Правая рука", 2.2, 4),
    WoundLocationMeta("left_leg", "Левая нога", 2.4, 4.5),
    WoundLocationMeta("right_leg", "Правая нога", 2.4, 4.5),
]

MAX_WOUNDS = 2


def _get_location_meta(location: WoundLocation) -> WoundLocationMeta:
    return next((e for e in WOUND_LOCATIONS if e.id == location), WOUND_LOCATIONS[0])


def rollWoundLocation(random: RandomFn = _default_random) -> WoundLocation:  # noqa: N802
    total = sum(e.weight for e in WOUND_LOCATIONS)
    roll = random() * total
    for entry in WOUND_LOCATIONS:
        roll -= entry.weight
        if roll <= 0:
            return entry.id
    return WOUND_LOCATIONS[-1].id


def getWounds(character: Character) -> list[Wound]:  # noqa: N802
    return cast(list[Wound], character.wounds) if isinstance(character.wounds, list) else []


def isCriticallyWounded(character: Character) -> bool:  # noqa: N802
    return len(getWounds(character)) >= MAX_WOUNDS


def getWoundBleedPerWeek(character: Character) -> float:  # noqa: N802
    return sum(_get_location_meta(w.location).bleed for w in getWounds(character))


@dataclass(slots=True)
class WoundOptions:
    location: WoundLocation | None = None
    severity: float | None = None
    week: int | None = None
    random: RandomFn | None = None


@dataclass(slots=True)
class WoundResult:
    character: Character
    fatal: bool
    log: str


def applyWound(character: Character, options: WoundOptions | None = None) -> WoundResult:  # noqa: N802
    options = options or WoundOptions()
    random = options.random or _default_random
    location = options.location if options.location is not None else rollWoundLocation(random)
    raw_severity = options.severity if options.severity is not None else 25 + random() * 40
    severity = max(1, min(100, js_round(raw_severity)))
    week = options.week if options.week is not None else 0
    existing = getWounds(character)

    if len(existing) >= MAX_WOUNDS:
        return WoundResult(
            character,
            True,
            f"{character.name} получил(а) смертельное третье ранение ({_get_location_meta(location).label}).",
        )

    wound = Wound(f"wound_{week}_{math.floor(random() * 1e6)}", location, severity, week)
    next_char = replace(character, wounds=[*existing, wound])
    meta = _get_location_meta(location)

    if severity >= 100:
        return WoundResult(next_char, True, f"{character.name} скончал(ась) от критического ранения ({meta.label}).")

    details = [f"{meta.label} — {severity}%"]
    if location == "belly" and severity >= 60 and character.gender == "women" and not character.infertile:
        next_char.infertile = True
        details.append("возможная потеря фертильности")
    if location == "head" and severity >= 70:
        next_char.exhaustionLevel = "Burned Out"
        next_char.exactExhaustion = 100
        details.append("сильное истощение")
    if location == "chest" and severity >= 70:
        next_char.healthLevel = "Critical"
        next_char.exactHealth = min(next_char.exactHealth if next_char.exactHealth is not None else 0, 15)
        details.append("критическое состояние")

    return WoundResult(next_char, False, f"{character.name} получил(а) ранение: {', '.join(details)}.")


@dataclass(slots=True)
class HealWoundOptions:
    amount: float | None = None
    woundId: str | None = None  # noqa: N815
    untreatedBleed: bool = False


@dataclass(slots=True)
class HealWoundResult:
    character: Character
    removed: bool
    log: str


def healWound(character: Character, options: HealWoundOptions | None = None) -> HealWoundResult:  # noqa: N802
    options = options or HealWoundOptions()
    wounds = getWounds(character)
    if not wounds:
        return HealWoundResult(character, False, "")
    target = (next((w for w in wounds if w.id == options.woundId), wounds[0])) if options.woundId else wounds[0]
    bleed = getWoundBleedPerWeek(character) if options.untreatedBleed else 0
    amount = (options.amount if options.amount is not None else 35) - bleed
    severity = target.severity - amount

    if severity <= 0:
        next_char = replace(character, wounds=[w for w in wounds if w.id != target.id])
        return HealWoundResult(
            next_char, True,
            f"{character.name} залечил(а) ранение ({_get_location_meta(target.location).label}) — травма закрыта.",
        )

    next_char = replace(
        character,
        wounds=[replace(w, severity=severity) if w.id == target.id else w for w in wounds],
    )
    return HealWoundResult(
        next_char, False,
        f"{character.name} залечил(а) ранение ({_get_location_meta(target.location).label}) — осталось {js_round(severity)}%.",
    )


def describeWounds(character: Character) -> str:  # noqa: N802
    wounds = getWounds(character)
    if not wounds:
        return "Ранений нет"
    return ", ".join(f"{_get_location_meta(w.location).label} ({js_round(w.severity)}%)" for w in wounds)