"""Tests for self-development engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import self_development as sd
from emporium_core.game_types import Character


def _c(traits: list[str] | None = None) -> Character:
    c = Character(id="c1", name="Тест")
    c.traits = traits or []
    return c


def test_strengthen_adds() -> None:
    res = sd.applyTraitOperation(_c(), sd.TraitPlan("strengthen", "docile"))
    assert res.success is True
    assert res.cost == 3200
    assert res.character.traits == ["docile"]
    assert "закрепил" in res.log


def test_strengthen_idempotent() -> None:
    res = sd.applyTraitOperation(_c(["docile"]), sd.TraitPlan("strengthen", "docile"))
    assert res.character.traits == ["docile"]


def test_remove_missing_fails() -> None:
    res = sd.applyTraitOperation(_c(), sd.TraitPlan("remove", "docile"))
    assert res.success is False
    assert res.cost == 0


def test_remove_present() -> None:
    res = sd.applyTraitOperation(_c(["docile", "loyal"]), sd.TraitPlan("remove", "docile"))
    assert res.success is True
    assert res.character.traits == ["loyal"]


def test_replace_conflict_rejected() -> None:
    res = sd.applyTraitOperation(_c(["docile"]), sd.TraitPlan("replace", "docile", "defiant"))
    assert res.success is False
    assert "несовместима" in res.log


def test_replace_drops_conflicting_existing() -> None:
    # replace docile -> loyal: loyal has no conflicts; docile removed
    res = sd.applyTraitOperation(_c(["docile", "ambitious"]), sd.TraitPlan("replace", "docile", "loyal"))
    assert res.success is True
    assert set(res.character.traits) == {"ambitious", "loyal"}


def test_unknown_trait() -> None:
    res = sd.applyTraitOperation(_c(), sd.TraitPlan("strengthen", "nope"))
    assert res.success is False
    assert "Неизвестная черта" in res.log


def test_available_and_describe() -> None:
    c = _c(["docile"])
    avail = sd.availableTraits(c)
    assert all(d.id != "docile" for d in avail)
    assert sd.describeTraits(_c()) == "Черты не заданы"
    assert sd.describeTraits(c) == "Покладистый"