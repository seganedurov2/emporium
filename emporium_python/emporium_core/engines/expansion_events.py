"""Expansion events engine — port of ``src/expansionEventsEngine.ts``.

Conditions, cooldowns, weighted selection and effect application for the
expansion event system. Pure: every function returns new state and never mutates
its input.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from random import random as _default_random
from typing import Any

from emporium_core.content.expansion_events import EXPANSION_EVENTS
from emporium_core.engines.buildings import get_building_definition
from emporium_core.i18n import t
from emporium_core.types import (
    AuxiliaryBuildingState,
    BuildingLevelEffect,
    DeferredExpansionEventEffect,
    Employee,
    EmployeeExperienceEffect,
    EmployeeMoraleEffect,
    ExpansionEvent,
    ExpansionEventChoice,
    ExpansionEventCondition,
    ExpansionEventContext,
    ExpansionEventEffect,
    ExpansionEventHistoryEntry,
    FundsEffect,
    ReputationEffect,
)

RandomFn = Callable[[], float]

MAX_RECENT_EVENTS = 12
MAX_HISTORY = 40
MAX_DEFERRED_EFFECTS = 40

_ACT_NUMERIC = {"founding": 1, "expansion": 2, "syndicate": 3, "reckoning": 4}


@dataclass(slots=True)
class Availability:
    available: bool
    reason: str | None = None


@dataclass(slots=True)
class ExpansionEffectsState:
    week: int
    funds: float
    reputation: float
    log: list[str] = field(default_factory=list)
    employees: list[Employee] = field(default_factory=list)
    auxiliary_buildings: list[AuxiliaryBuildingState] = field(default_factory=list)
    seen_expansion_event_ids: list[str] = field(default_factory=list)
    event_history: list[ExpansionEventHistoryEntry] = field(default_factory=list)
    event_cooldowns: dict[str, int] | None = None
    deferred_event_effects: list[DeferredExpansionEventEffect] = field(default_factory=list)


def _act_matches(condition_acts: list[Any] | None, context: ExpansionEventContext) -> bool:
    if not condition_acts:
        return True
    if context.act_id is None:
        return False
    numeric = context.act_id if isinstance(context.act_id, int) else _ACT_NUMERIC.get(str(context.act_id), 0)
    return any(act == context.act_id or act == numeric for act in condition_acts)


def _condition_matches(condition: ExpansionEventCondition, context: ExpansionEventContext) -> bool:
    if condition.min_week is not None and context.week < condition.min_week:
        return False
    if condition.max_week is not None and context.week > condition.max_week:
        return False
    if condition.min_funds is not None and context.funds < condition.min_funds:
        return False
    if condition.max_funds is not None and context.funds > condition.max_funds:
        return False
    if condition.min_reputation is not None and context.reputation < condition.min_reputation:
        return False
    if condition.max_reputation is not None and context.reputation > condition.max_reputation:
        return False
    if not _act_matches(condition.acts, context):
        return False
    if condition.employee_specialty and not any(
        e.specialty == condition.employee_specialty and e.status == "active" for e in context.employees
    ):
        return False
    if condition.min_employees is not None and len(context.employees) < condition.min_employees:
        return False
    if condition.min_active_employees is not None and sum(1 for e in context.employees if e.status == "active") < condition.min_active_employees:
        return False
    if condition.building_id:
        building = next((b for b in context.auxiliary_buildings if b.id == condition.building_id), None)
        if building is None or building.level < (condition.min_building_level or 1):
            return False
    return True


def matches_expansion_event(event: ExpansionEvent, context: ExpansionEventContext) -> bool:
    if not event.conditions:
        return True
    return any(_condition_matches(c, context) for c in event.conditions)


def is_event_on_cooldown(
    event_id: str,
    week: int,
    cooldowns: dict[str, int] | None,
    recent_event_ids: list[str] | None,
    cooldown_weeks: int = 0,
) -> bool:
    available_at = cooldowns.get(event_id) if cooldowns else None
    if available_at is not None and available_at > week:
        return True
    if cooldown_weeks <= 0 or not recent_event_ids:
        return False
    return event_id in recent_event_ids[-cooldown_weeks:]


def _pick_weighted(events: list[ExpansionEvent], random: RandomFn) -> ExpansionEvent | None:
    if not events:
        return None
    total_weight = sum(max(0, e.weight or 1) for e in events)
    if total_weight <= 0:
        index = math.floor(random() * len(events))
        return events[index] if index < len(events) else (events[0] if events else None)
    roll = random() * total_weight
    for event in events:
        roll -= max(0, event.weight or 1)
        if roll <= 0:
            return event
    return events[-1] if events else (events[0] if events else None)


def get_eligible_expansion_events(
    context: ExpansionEventContext,
    seen_event_ids: list[str] | None = None,
    events: list[ExpansionEvent] | None = None,
) -> list[ExpansionEvent]:
    pool = events if events is not None else EXPANSION_EVENTS
    return [e for e in pool if matches_expansion_event(e, context)]


def choose_expansion_event(
    context: ExpansionEventContext,
    seen_event_ids: list[str] | None = None,
    random: RandomFn = _default_random,
    events: list[ExpansionEvent] | None = None,
) -> ExpansionEvent | None:
    pool = events if events is not None else EXPANSION_EVENTS
    eligible = get_eligible_expansion_events(context, seen_event_ids or [], pool)
    if not eligible:
        return None
    recent = context.recent_event_ids if context.recent_event_ids else (seen_event_ids or [])
    off_cooldown = [
        e for e in eligible
        if not is_event_on_cooldown(e.id, context.week, context.event_cooldowns, recent, e.cooldown_weeks or 0)
    ]
    return _pick_weighted(off_cooldown if off_cooldown else eligible, random)


def expansion_event_cooldowns_after_choice(
    current: dict[str, int] | None,
    event: ExpansionEvent,
    week: int,
) -> dict[str, int]:
    next_cooldowns = dict(current or {})
    if (event.cooldown_weeks or 0) > 0:
        next_cooldowns[event.id] = week + (event.cooldown_weeks or 0)
    return next_cooldowns


def expansion_choice_availability(choice: ExpansionEventChoice, state: object) -> Availability:
    if choice.disabled_reason:
        return Availability(False, choice.disabled_reason)
    funds_cost = max(
        0,
        choice.requires_funds or 0,
        sum(max(0, -e.delta) for e in choice.effects if isinstance(e, FundsEffect)),
    )
    if _read(state, "funds", 0) < funds_cost:
        return Availability(False, t("event.insufficient.funds", {"amount": funds_cost}))
    reputation_cost = max(
        0,
        choice.requires_reputation or 0,
        sum(max(0, -e.delta) for e in choice.effects if isinstance(e, ReputationEffect)),
    )
    if _read(state, "reputation", 0) < reputation_cost:
        return Availability(False, t("event.insufficient.reputation", {"amount": reputation_cost}))
    return Availability(True)


def expansion_choice_summary(choice: ExpansionEventChoice) -> list[str]:
    summary: list[str] = []
    for effect in choice.effects:
        if isinstance(effect, FundsEffect) and effect.delta:
            summary.append(f"{'+' if effect.delta > 0 else ''}{effect.delta} $")
        elif isinstance(effect, ReputationEffect) and effect.delta:
            summary.append(f"{'+' if effect.delta > 0 else ''}{effect.delta} реп.")
        elif isinstance(effect, EmployeeMoraleEffect) and effect.delta:
            label = f" ({effect.specialty})" if effect.specialty else ""
            summary.append(t("event.summary.morale", {"delta": effect.delta, "specialtyLabel": label}))
        elif isinstance(effect, EmployeeExperienceEffect) and effect.delta:
            label = f" ({effect.specialty})" if effect.specialty else ""
            summary.append(t("event.summary.experience", {"delta": effect.delta, "specialtyLabel": label}))
        elif isinstance(effect, BuildingLevelEffect) and effect.delta:
            summary.append(f"{'+' if effect.delta > 0 else ''}{effect.delta} ур. здания")
    if choice.deferred_effects:
        summary.append(t("event.summary.deferred", {"count": len(choice.deferred_effects)}))
    if choice.risk_hint:
        summary.append(t("event.summary.risk", {"riskHint": choice.risk_hint}))
    return summary


def _normalize_deferred_effect(
    raw: DeferredExpansionEventEffect,
    week: int,
    source_event_id: str,
    source_choice_id: str,
    index: int,
) -> DeferredExpansionEventEffect | None:
    if not raw.effects:
        return None
    trigger = raw.trigger_week if raw.trigger_week is not None else week
    try:
        parsed = math.floor(float(trigger))
    except (TypeError, ValueError):
        parsed = week
    effect_id = raw.id or f"{source_event_id}:{source_choice_id}:deferred:{index}"
    label = raw.label or t("event.deferred.default")
    effects = [e for e in raw.effects if isinstance(e, (FundsEffect, ReputationEffect, EmployeeMoraleEffect, EmployeeExperienceEffect, BuildingLevelEffect))]
    return DeferredExpansionEventEffect(
        id=effect_id,
        source_event_id=source_event_id,
        source_choice_id=source_choice_id,
        trigger_week=max(week, parsed),
        label=label,
        effects=effects,
    )


def _apply_expansion_effects(state: ExpansionEffectsState, effects: list[ExpansionEventEffect]) -> ExpansionEffectsState:
    funds_delta = sum(e.delta for e in effects if isinstance(e, FundsEffect))
    reputation_delta = sum(e.delta for e in effects if isinstance(e, ReputationEffect))
    morale_effects = [e for e in effects if isinstance(e, EmployeeMoraleEffect)]
    experience_effects = [e for e in effects if isinstance(e, EmployeeExperienceEffect)]
    building_effects = [e for e in effects if isinstance(e, BuildingLevelEffect)]

    employees: list[Employee] = []
    for employee in state.employees:
        morale_delta = sum(e.delta for e in morale_effects if not e.specialty or e.specialty == employee.specialty)
        experience_delta = sum(e.delta for e in experience_effects if not e.specialty or e.specialty == employee.specialty)
        skill = employee.skill
        experience = employee.experience + experience_delta
        while experience >= 100 and skill < 100:
            experience -= 100
            skill += 1
        if skill >= 100:
            experience = 0
        employees.append(
            replace(
                employee,
                morale=int(max(0, min(100, employee.morale + morale_delta))),
                skill=skill,
                experience=int(experience),
            )
        )

    auxiliary_buildings: list[AuxiliaryBuildingState] = []
    for building in state.auxiliary_buildings:
        delta = sum(e.delta for e in building_effects if e.building_id == building.id)
        if not delta:
            auxiliary_buildings.append(building)
            continue
        try:
            max_level = get_building_definition(building.id).max_level
        except KeyError:
            max_level = building.level + delta
        auxiliary_buildings.append(replace(building, level=max(0, min(max_level, building.level + delta))))

    return replace(
        state,
        funds=max(0, state.funds + funds_delta),
        reputation=max(0, min(100, state.reputation + reputation_delta)),
        employees=employees,
        auxiliary_buildings=auxiliary_buildings,
    )


def apply_deferred_expansion_effects(state: ExpansionEffectsState) -> ExpansionEffectsState:
    week = state.week
    due: list[DeferredExpansionEventEffect] = []
    pending: list[DeferredExpansionEventEffect] = []
    for effect in state.deferred_event_effects or []:
        if effect.trigger_week <= week:
            due.append(effect)
        else:
            pending.append(effect)
    next_state = replace(state, deferred_event_effects=pending[-MAX_DEFERRED_EFFECTS:])
    if not due:
        return next_state
    for item in due:
        next_state = _apply_expansion_effects(next_state, item.effects)
    log = [t("event.log.deferred", {"label": item.label}) for item in due][:3]
    return replace(next_state, log=(log + next_state.log)[:50])


def apply_expansion_event_choice(
    state: ExpansionEffectsState,
    event: ExpansionEvent,
    choice: ExpansionEventChoice,
) -> ExpansionEffectsState:
    next_state = _apply_expansion_effects(state, choice.effects)
    deferred = [
        d
        for index, raw in enumerate(choice.deferred_effects or [])
        if (d := _normalize_deferred_effect(raw, state.week, event.id, choice.id, index)) is not None
    ]
    event_history = [
        entry
        for entry in (state.event_history or [])
        if not (entry.id == event.id and entry.week == state.week and entry.choice_id == choice.id)
    ]
    event_history.append(ExpansionEventHistoryEntry(id=event.id, week=state.week, kind="expansion", choice_id=choice.id))
    event_history = event_history[-MAX_HISTORY:]
    seen = [eid for eid in state.seen_expansion_event_ids if eid != event.id] + [event.id]
    return replace(
        next_state,
        seen_expansion_event_ids=seen[-MAX_RECENT_EVENTS:],
        event_history=event_history,
        event_cooldowns=expansion_event_cooldowns_after_choice(state.event_cooldowns, event, state.week),
        deferred_event_effects=(list(state.deferred_event_effects or []) + deferred)[-MAX_DEFERRED_EFFECTS:],
        log=([f"{event.title}: {choice.result_message}"] + next_state.log)[:50],
    )


def _read(state: object, key: str, default: Any) -> Any:
    if isinstance(state, dict):
        return state.get(key, default)
    return getattr(state, key, default)