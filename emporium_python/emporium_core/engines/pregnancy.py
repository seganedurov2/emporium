"""Pregnancy & dependents — port of ``src/pregnancyEngine.ts``.

Advances pregnancy and dependent state by one campaign week. Pregnancy runs the
full gestation; reaching term does not deliver — the hospital engine admits her
first. Newborns stay off the adult roster until they graduate to company property
at sixteen. Pure: callers pass rosters in and receive new ones plus log lines.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from emporium_core._js import js_round
from emporium_core.character_factory import generateCharacter
from emporium_core.engines.hospital import (
    COMPANY_PROPERTY_AGE_DAYS,
    CONCEPTION_CHANCE_PER_ACTIVE_WEEK,
    DAYS_PER_WEEK,
    GESTATION_DAYS,
)
from emporium_core.game_types import Character, Dependent, PregnancyState

RandomFn = Callable[[], float]

_GESTATION_WEEKS = GESTATION_DAYS // DAYS_PER_WEEK


@dataclass(slots=True)
class PregnancyWeekResult:
    roster: list[Character]
    dependents: list[Dependent]
    logs: list[str]


def _graduate(dependent: Dependent, week: int) -> Character:
    gender = "women" if dependent.gender == "female" else "men"
    adult = generateCharacter(dependent.regionId, gender)
    return replace(
        adult,
        id=f"adult_{dependent.id}",
        name=dependent.name,
        age=js_round(COMPANY_PROPERTY_AGE_DAYS / 365),
        role=f"Company Property (child of {dependent.guardianName})",
        assignedVenue="trade",
        isSlave=True,
        slaveOrigin=f"birth:{dependent.guardianCharacterId}",
        acquiredWeek=week,
    )


def advancePregnancyWeek(  # noqa: N802
    previousRoster: list[Character],
    weeklyRoster: list[Character],
    currentDependents: list[Dependent],
    week: int,
    random: RandomFn | None = None,
) -> PregnancyWeekResult:
    import random as _random
    rng = random or _random.random

    previous_by_id = {c.id: c for c in previousRoster}
    logs: list[str] = []
    roster: list[Character] = []

    for character in weeklyRoster:
        if character.pregnancy is not None and character.pregnancy.status == "hospitalized":
            roster.append(character)
            continue

        if character.pregnancy is not None and character.pregnancy.status == "pregnant":
            days = min(GESTATION_DAYS, character.pregnancy.daysPregnant + DAYS_PER_WEEK)
            weeks = js_round(days / DAYS_PER_WEEK)
            if days >= GESTATION_DAYS:
                pregnancy = PregnancyState(status="pregnant", daysPregnant=days, hospitalWeeksRemaining=0)
                roster.append(replace(character, pregnancy=pregnancy))
                logs.append(f"Беременность: {character.name} — срок {weeks}/{_GESTATION_WEEKS} недель, ждёт палату.")
            else:
                roster.append(replace(character, pregnancy=replace(character.pregnancy, daysPregnant=days)))
                logs.append(f"Беременность: {character.name} — срок {weeks}/{_GESTATION_WEEKS} недель.")
            continue

        previous = previous_by_id.get(character.id)
        previous_contacts = previous.pleasureStats.vaginalCount if previous and previous.pleasureStats else 0
        current_contacts = character.pleasureStats.vaginalCount if character.pleasureStats else 0
        eligible = (
            character.age >= 18
            and character.isSlave is True
            and character.gender == "women"
            and character.assignedVenue == "pleasure_house"
            and current_contacts > previous_contacts
        )

        if eligible and rng() < CONCEPTION_CHANCE_PER_ACTIVE_WEEK:
            roster.append(replace(character, pregnancy=PregnancyState(status="pregnant", daysPregnant=DAYS_PER_WEEK, hospitalWeeksRemaining=0)))
            logs.append(f"{character.name} забеременела на работе в Парадном зале.")
            logs.append(f"Беременность: {character.name} — срок 1/{_GESTATION_WEEKS} недель.")
        else:
            roster.append(character)

    dependents: list[Dependent] = []
    newly_adult: list[Character] = []
    for dependent in currentDependents:
        age_days = dependent.ageDays + DAYS_PER_WEEK
        if age_days >= COMPANY_PROPERTY_AGE_DAYS:
            graduate = _graduate(dependent, week)
            newly_adult.append(graduate)
            logs.append(f"{dependent.name} исполнилось {graduate.age} — собственность компании (родитель: {dependent.guardianName}).")
        else:
            dependents.append(replace(dependent, ageDays=age_days))

    return PregnancyWeekResult(roster=[*roster, *newly_adult], dependents=dependents, logs=logs)