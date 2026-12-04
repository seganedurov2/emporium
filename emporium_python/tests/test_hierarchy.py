"""Fresh tests for hierarchy engine (no TS test existed)."""

from __future__ import annotations

from emporium_core.engines.hierarchy import (
    assign_overseer,
    clear_all_subordinates,
    demote_from_overseer,
    get_subordinates,
    promote_to_overseer,
    remove_overseer_link,
)
from emporium_core.game_types import CampaignState, Character


def _state() -> CampaignState:
    return CampaignState(
        roster=[
            Character(id="a", name="A"),
            Character(id="b", name="B"),
            Character(id="c", name="C"),
        ]
    )


def test_promote_and_demote() -> None:
    s = promote_to_overseer(_state(), "a")
    assert next(c for c in s.roster if c.id == "a").managerialRole == "overseer"
    s2 = demote_from_overseer(s, "a")
    assert next(c for c in s2.roster if c.id == "a").managerialRole == "none"


def test_promote_unknown_is_noop() -> None:
    s = _state()
    assert promote_to_overseer(s, "zzz") is s


def test_assign_requires_overseer() -> None:
    s = _state()
    # a is not an overseer yet -> no change
    assert assign_overseer(s, "a", "b") is s
    s = promote_to_overseer(s, "a")
    s2 = assign_overseer(s, "a", "b")
    assert next(c for c in s2.roster if c.id == "b").managedBy == "a"


def test_assign_self_is_noop() -> None:
    s = promote_to_overseer(_state(), "a")
    assert assign_overseer(s, "a", "a") is s


def test_remove_link_and_clear() -> None:
    s = promote_to_overseer(_state(), "a")
    s = assign_overseer(s, "a", "b")
    s = assign_overseer(s, "a", "c")
    assert {c.id for c in get_subordinates(s, "a")} == {"b", "c"}
    s = remove_overseer_link(s, "b")
    assert {c.id for c in get_subordinates(s, "a")} == {"c"}
    s = clear_all_subordinates(s, "a")
    assert get_subordinates(s, "a") == []