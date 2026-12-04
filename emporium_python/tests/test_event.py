"""Fresh tests for event engine (no TS test existed)."""

from __future__ import annotations

import pytest

from emporium_core.engines.event import EVENT_DATABASE, resolve_event_choice, roll_weekly_event
from emporium_core.game_types import CampaignState, Character


def _slave(submission: float = 10, cid: str = "s1", price: float = 1000) -> Character:
    return Character(id=cid, name="Slave", isSlave=True, submission=submission, exactHealth=100, loyalty=50, price=price)


def test_db_ids() -> None:
    assert {e.id for e in EVENT_DATABASE} == {"escape_attempt", "secret_collector", "inspector_visit"}


def test_escape_punish() -> None:
    state = CampaignState(roster=[_slave()], funds=0, reputation=0)
    new_state, msg = resolve_event_choice(state, "escape_attempt", 0)
    c = new_state.roster[0]
    assert c.submission == 25
    assert c.exactHealth == 80
    assert "наказан" in msg


def test_escape_bribe_low_funds() -> None:
    state = CampaignState(roster=[_slave()], funds=500)
    new_state, msg = resolve_event_choice(state, "escape_attempt", 1)
    assert new_state is state
    assert "Недостаточно" in msg


def test_escape_bribe() -> None:
    state = CampaignState(roster=[_slave()], funds=5000)
    new_state, msg = resolve_event_choice(state, "escape_attempt", 1)
    assert new_state.funds == 4000
    assert new_state.roster[0].loyalty == 70


def test_collector_sell() -> None:
    state = CampaignState(roster=[_slave(price=1000)], funds=0, reputation=50)
    new_state, msg = resolve_event_choice(state, "secret_collector", 0)
    assert new_state.funds == 3000
    assert new_state.reputation == 30
    assert new_state.roster == []


def test_inspector_bribe() -> None:
    state = CampaignState(roster=[], funds=10000)
    new_state, _ = resolve_event_choice(state, "inspector_visit", 0)
    assert new_state.funds == 5000


def test_inspector_bribe_too_poor() -> None:
    state = CampaignState(roster=[], funds=100)
    new_state, msg = resolve_event_choice(state, "inspector_visit", 0)
    assert new_state is state
    assert "хватило" in msg


def test_unknown_event_raises() -> None:
    with pytest.raises(ValueError):
        resolve_event_choice(CampaignState(), "nope", 0)


def test_bad_choice_index_raises() -> None:
    with pytest.raises(ValueError):
        resolve_event_choice(CampaignState(), "inspector_visit", 99)


def test_roll_never_event() -> None:
    # random() > 0.3 -> None
    assert roll_weekly_event(CampaignState(), lambda: 0.9) is None


def test_roll_selects_eligible() -> None:
    # random()=0.1 (<=0.3) then floor(0.1*len). With inspector only eligible (no roster/slave).
    state = CampaignState(roster=[])
    ev = roll_weekly_event(state, lambda: 0.1)
    assert ev is not None and ev.id == "inspector_visit"