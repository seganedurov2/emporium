"""Parity tests for expansion_events — mirror of src/expansionEventsEngine.test.ts."""

from __future__ import annotations

from dataclasses import asdict

from emporium_core.engines import expansion_events as ee
from emporium_core.types import (
    AuxiliaryBuildingState,
    DeferredExpansionEventEffect,
    Employee,
    ExpansionEvent,
    ExpansionEventChoice,
    ExpansionEventCondition,
    ExpansionEventContext,
    FundsEffect,
    ReputationEffect,
)


def _employee() -> Employee:
    return Employee(
        id="e1", name="T", specialty="teacher", gender="women", skill=10, experience=0,
        morale=50, weekly_wage=100, status="active", assigned_building_id=None, hired_week=1,
    )


def _context(**over: object) -> ExpansionEventContext:
    base = dict(
        week=10, funds=10000, reputation=50, act_id="founding",
        employees=[_employee()],
        auxiliary_buildings=[AuxiliaryBuildingState(id="school", level=1, assigned_employee_ids=[])],
        recent_event_ids=[], event_cooldowns={},
    )
    base.update(over)
    return ExpansionEventContext(**base)  # type: ignore[arg-type]


def _event(**over: object) -> ExpansionEvent:
    base = dict(
        kind="expansion", id="evt_test", title="Test", description="d", category="education",
        conditions=[ExpansionEventCondition(min_week=5)],
        choices=[ExpansionEventChoice(id="a", text="A", result_message="ok", effects=[FundsEffect("funds", 100)])],
        weight=1, cooldown_weeks=3,
    )
    base.update(over)
    return ExpansionEvent(**base)  # type: ignore[arg-type]


def test_matches_conditions() -> None:
    assert ee.matches_expansion_event(_event(conditions=[ExpansionEventCondition(min_week=11)]), _context()) is False
    assert ee.matches_expansion_event(_event(conditions=[ExpansionEventCondition(acts=["founding"])]), _context()) is True
    assert ee.matches_expansion_event(_event(conditions=[ExpansionEventCondition(acts=[2])]), _context()) is False
    assert ee.matches_expansion_event(_event(conditions=[ExpansionEventCondition(min_reputation=60)]), _context()) is False
    assert ee.matches_expansion_event(_event(conditions=[ExpansionEventCondition(max_funds=5000)]), _context()) is False
    assert ee.matches_expansion_event(_event(conditions=[ExpansionEventCondition(building_id="school", min_building_level=2)]), _context()) is False
    assert ee.matches_expansion_event(_event(conditions=[ExpansionEventCondition(min_active_employees=2)]), _context()) is False


def test_cooldown_and_fallback() -> None:
    e1 = _event(id="e1", weight=10)
    e2 = _event(id="e2", weight=1, cooldown_weeks=0)
    picked = ee.choose_expansion_event(_context(event_cooldowns={"e1": 99}), [], lambda: 0.99, [e1, e2])
    assert picked is not None and picked.id == "e2"
    fallback = ee.choose_expansion_event(
        _context(event_cooldowns={"e1": 99, "e2": 99}, recent_event_ids=["e1", "e2"]), [], lambda: 0, [e1, e2]
    )
    assert fallback is not None


def test_eligible_no_mutation() -> None:
    ctx = _context()
    before = asdict(ctx)
    result = ee.get_eligible_expansion_events(ctx, ["x"], [_event(id="a"), _event(id="b", conditions=[ExpansionEventCondition(min_week=999)])])
    assert [e.id for e in result] == ["a"]
    assert asdict(ctx) == before


def test_apply_choice() -> None:
    state = ee.ExpansionEffectsState(
        week=10, funds=1000, reputation=50, log=[],
        employees=[_employee()],
        auxiliary_buildings=[AuxiliaryBuildingState(id="school", level=1, assigned_employee_ids=[])],
        seen_expansion_event_ids=[], event_history=[], event_cooldowns={}, deferred_event_effects=[],
    )
    before = asdict(state)
    choice = ExpansionEventChoice(
        id="a", text="A", result_message="ok",
        effects=[FundsEffect("funds", -200), ReputationEffect("reputation", 3)],
        deferred_effects=[DeferredExpansionEventEffect(
            id="d1", source_event_id="evt_test", source_choice_id="a", trigger_week=12,
            label="Позже", effects=[FundsEffect("funds", 50)])],
    )
    nxt = ee.apply_expansion_event_choice(state, _event(), choice)
    assert asdict(state) == before
    assert nxt.funds == 800
    assert nxt.reputation == 53
    assert nxt.event_cooldowns is not None and nxt.event_cooldowns["evt_test"] == 13
    assert nxt.event_history[-1].choice_id == "a"
    assert len(nxt.deferred_event_effects) == 1


def test_apply_deferred() -> None:
    state = ee.ExpansionEffectsState(
        week=12, funds=100, reputation=50, log=[], employees=[], auxiliary_buildings=[],
        seen_expansion_event_ids=[],
        deferred_event_effects=[DeferredExpansionEventEffect(
            id="d1", source_event_id="e", source_choice_id="c", trigger_week=12,
            label="X", effects=[FundsEffect("funds", 25)])],
    )
    nxt = ee.apply_deferred_expansion_effects(state)
    assert nxt.funds == 125
    assert nxt.deferred_event_effects == []
    assert "Отложенный эффект" in nxt.log[0]


def test_availability_reason() -> None:
    choice = ExpansionEventChoice(id="a", text="A", result_message="", effects=[FundsEffect("funds", -500)])
    result = ee.expansion_choice_availability(choice, {"funds": 100, "reputation": 50})
    assert result.available is False
    assert "Недостаточно средств" in (result.reason or "")


def test_catalogue_loaded() -> None:
    from emporium_core.content.expansion_events import EXPANSION_EVENTS

    assert len(EXPANSION_EVENTS) == 11
    ids = [e.id for e in EXPANSION_EVENTS]
    assert len(ids) == len(set(ids))
    assert all(e.kind == "expansion" and e.choices for e in EXPANSION_EVENTS)
    symposium = next(e for e in EXPANSION_EVENTS if e.id == "expansion_clinician_symposium")
    assert symposium.cooldown_weeks == 12