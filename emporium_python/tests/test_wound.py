"""Tests for wound engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import wound as w
from emporium_core.game_types import Character


def test_roll_location_deterministic() -> None:
    assert w.rollWoundLocation(lambda: 0.0) == "head"
    assert w.rollWoundLocation(lambda: 0.999999) == "right_leg"


def test_apply_wound_adds_and_logs() -> None:
    c = Character(id="c1", name="Тест", gender="women")
    res = w.applyWound(c, w.WoundOptions(location="head", severity=30, week=5, random=lambda: 0.5))
    assert res.fatal is False
    assert len(res.character.wounds) == 1
    assert res.character.wounds[0].severity == 30  # type: ignore[attr-defined]
    assert "30%" in res.log


def test_third_wound_is_fatal() -> None:
    c = Character(id="c1", name="Тест")
    c.wounds = [w.Wound("w1", "head", 10, 0), w.Wound("w2", "chest", 10, 0)]
    res = w.applyWound(c, w.WoundOptions(location="belly", severity=20, week=1, random=lambda: 0.5))
    assert res.fatal is True
    assert res.character is c


def test_severity_100_fatal() -> None:
    c = Character(id="c1", name="Тест")
    res = w.applyWound(c, w.WoundOptions(location="head", severity=100, week=0, random=lambda: 0.5))
    assert res.fatal is True


def test_belly_infertility() -> None:
    c = Character(id="c1", name="Тест", gender="women")
    res = w.applyWound(c, w.WoundOptions(location="belly", severity=70, week=0, random=lambda: 0.5))
    assert res.character.infertile is True


def test_head_and_chest_effects() -> None:
    head = w.applyWound(Character(id="c", name="T"), w.WoundOptions(location="head", severity=80, week=0, random=lambda: 0.5))
    assert head.character.exhaustionLevel == "Burned Out"
    assert head.character.exactExhaustion == 100
    chest = w.applyWound(Character(id="c", name="T", exactHealth=50), w.WoundOptions(location="chest", severity=80, week=0, random=lambda: 0.5))
    assert chest.character.healthLevel == "Critical"
    assert chest.character.exactHealth == 15


def test_critically_wounded_and_bleed() -> None:
    c = Character(id="c", name="T")
    assert w.isCriticallyWounded(c) is False
    c.wounds = [w.Wound("w1", "head", 10, 0), w.Wound("w2", "chest", 10, 0)]
    assert w.isCriticallyWounded(c) is True
    assert w.getWoundBleedPerWeek(c) == 17


def test_heal_removes_and_reduces() -> None:
    c = Character(id="c", name="T")
    c.wounds = [w.Wound("w1", "head", 20, 0)]
    res = w.healWound(c, w.HealWoundOptions(amount=35))
    assert res.removed is True
    assert c.wounds[0].severity == 20  # type: ignore[attr-defined]  # original untouched

    c2 = Character(id="c", name="T")
    c2.wounds = [w.Wound("w1", "head", 80, 0)]
    res2 = w.healWound(c2, w.HealWoundOptions(amount=35))
    assert res2.removed is False
    assert res2.character.wounds[0].severity == 45  # type: ignore[attr-defined]


def test_heal_with_bleed() -> None:
    c = Character(id="c", name="T")
    c.wounds = [w.Wound("w1", "head", 80, 0), w.Wound("w2", "chest", 10, 0)]
    res = w.healWound(c, w.HealWoundOptions(amount=35, untreatedBleed=True))
    # bleed = 9 + 8 = 17; amount = 35 - 17 = 18; 80 - 18 = 62
    assert res.character.wounds[0].severity == 62  # type: ignore[attr-defined]


def test_describe() -> None:
    assert w.describeWounds(Character(id="c", name="T")) == "Ранений нет"
    c = Character(id="c", name="T")
    c.wounds = [w.Wound("w1", "head", 20, 0)]
    assert "Голова (20%)" in w.describeWounds(c)