"""Parity tests for events engine — mirror of src/eventsEngine.test.ts."""

from __future__ import annotations

from emporium_core.engines import events as ev


def test_deterministic_and_cooldown_safe() -> None:
    state = {"week": 5, "funds": 1000, "reputation": 50, "eventCooldowns": {}, "eventHistory": []}
    a = ev.get_random_event(state, lambda: 0)
    b = ev.get_random_event(state, lambda: 0)
    assert a.id == b.id


def test_auction_hook_every_four_weeks() -> None:
    assert ev.get_random_event_with_auction(4).id == "event_slave_auction"
    assert ev.get_random_event_with_auction({"week": 8}).id == "event_slave_auction"
    assert ev.get_random_event_with_auction(5).id != "event_slave_auction"


def test_fallback_when_all_cooling_down() -> None:
    ids = [e.id for e in ev.RANDOM_EVENTS]
    state = {
        "week": 5, "funds": 1000, "reputation": 50,
        "eventCooldowns": {event_id: 99 for event_id in ids},
        "eventHistory": [],
    }
    assert ev.get_random_event(state, lambda: 0).id


def test_internal_leak_requires_funds() -> None:
    poor = {"week": 5, "funds": 1000, "reputation": 50}
    rich = {"week": 5, "funds": 600000, "reputation": 50}
    # With funds the leak is eligible; without it the predicate excludes it.
    leak = next(e for e in ev.RANDOM_EVENTS if e.id == "event_internal_leak")
    ctx_poor = ev._build_context(poor)
    ctx_rich = ev._build_context(rich)
    assert ev._legacy_condition_matches(leak, ctx_poor) is False
    assert ev._legacy_condition_matches(leak, ctx_rich) is True