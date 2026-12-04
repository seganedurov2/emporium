"""Tests for prisoner narrative engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import prisoner_narrative as pn
from emporium_core.game_types import Character, Dependent


def _slave(**kw: object) -> Character:
    base = dict(
        id="char_abc", name="Ирина Волкова", age=27, gender="women",
        region="04_eastern_europe", regionName="Восточная Европа", country="Россия",
        exactHealth=90.0, healthLevel="Good", exactExhaustion=20.0, exhaustionLevel="Rested",
        skinCondition="Clear", assignedVenue="trade", managerialRole="none",
        skill=65, loyalty=40.0, submission=55.0, price=12000.0, role="Operative",
        isSlave=True, slaveOrigin="caravan_raid:04_eastern_europe", acquiredWeek=7,
    )
    base.update(kw)
    return Character(**base)  # type: ignore[arg-type]


def test_traits_deterministic() -> None:
    c = _slave()
    a = pn.prisonerTraits(c)
    b = pn.prisonerTraits(c)
    assert [t.id for t in a] == [t.id for t in b]
    assert len(a) == 2
    assert len({t.id for t in a}) == 2


def test_trait_names_text() -> None:
    text = pn.traitNamesText(_slave())
    assert ", " in text


def test_story_deterministic_and_long() -> None:
    c = _slave()
    s1 = pn.buildMarketEntryStory(c)
    s2 = pn.buildMarketEntryStory(c)
    assert s1 == s2
    assert len(s1) >= 5
    assert any("Ирина Волкова" in p for p in s1)


def test_slave_origin_label() -> None:
    assert pn.slaveOriginLabel(None) == "Неизвестно"
    assert pn.slaveOriginLabel("caravan_raid") == "Налёт на караван"
    assert pn.slaveOriginLabel("market_purchase:04_eastern_europe") == "Рынок пленных лотов (Восточная Европа и Балканы)"
    assert pn.slaveOriginLabel("birth") == "Рождён(а) в плену"


def test_dependent_age_text() -> None:
    assert pn.dependentAgeText(30) == "1 месяц"
    assert pn.dependentAgeText(60) == "2 мес."
    assert pn.dependentAgeText(365) == "1 год"
    assert pn.dependentAgeText(365 * 3) == "3 года"
    assert pn.dependentAgeText(365 * 6) == "6 лет"


def test_family_prefers_registered_child() -> None:
    c = _slave()
    dep = Dependent(id="d1", name="Малыш", gender="female", regionId="04_eastern_europe",
                    ageDays=400, guardianName="Ирина", guardianCharacterId="char_abc")
    fam = pn.prisonerFamily(c, [dep])
    assert fam is not None
    assert fam.kind == "child"
    assert fam.inCamp is True
    assert fam.relation == "дочь"


def test_greeting_and_suggestions() -> None:
    c = _slave()
    assert isinstance(pn.traitChatGreeting(c), str)
    assert isinstance(pn.traitChatSuggestions(c), list)


def test_respond_greeting() -> None:
    c = _slave()
    reply = pn.respondToPrisonerMessage(c, "Привет")
    assert "Ирина Волкова" in reply


def test_prisoners_by_trait() -> None:
    c = _slave()
    tid = pn.prisonerTraits(c)[0].id
    assert c in pn.prisonersByTrait([c], tid)
    assert c not in pn.prisonersByTrait([c], "pt_nonexistent")