"""Parity tests for race engine — mirror of src/raceEngine.test.ts plus the
golden fixtures from src/raceFixtures.test.ts (unity-project/Fixtures/race)."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import asdict, replace
from pathlib import Path

from emporium_core.engines import race as rc
from emporium_core.rng import create_seeded_random


def _fixture_root() -> Path:
    """`unity-project/Fixtures/race` — the checkout copy first, the reference tree after."""
    here = Path(__file__).resolve()
    for base in (here.parents[1] / "fixtures" / "unity-project", here.parents[2] / "unity-project"):
        if (base / "Fixtures" / "race").is_dir():
            return base / "Fixtures" / "race"
    return here.parents[2] / "unity-project" / "Fixtures" / "race"


FIXTURE_ROOT = _fixture_root()


def _seed(seed: int) -> Callable[[], float]:
    return create_seeded_random(seed).random


def _event(**over: object) -> rc.RaceEvent:
    base = dict(id="race_1", week=1, name="Большой заезд", purse=10000, entryFee=500,
                weather="clear", status="scheduled", winnerId=None, dopingScandal=False)
    base.update(over)
    return rc.RaceEvent(**base)  # type: ignore[arg-type]


def _horse(**over: object) -> rc.RaceHorse:
    base = dict(id="h", name="Лошадь", form=50, fatigue=0, doping=0, owner="npc",
                playerOwned=False, acquiredWeek=1, racesRun=0, racesWon=0,
                lifetimeEarnings=0, status="active")
    base.update(over)
    return rc.RaceHorse(**base)  # type: ignore[arg-type]


# --- model + normalization -------------------------------------------------

def test_create_initial() -> None:
    state = rc.create_initial_race_state(5)
    assert len(state.horses) == 3
    assert all(h.playerOwned and h.status == "active" for h in state.horses)
    assert state.stats == rc.RaceStats(0, 0, 0, 0, 0)
    assert state.activeBet is None
    assert state.events == []


def test_normalize_round_trip() -> None:
    state = rc.create_initial_race_state(3)
    state.horses[0].form = 80
    state.horses[0].doping = 12
    state.stats.racesTotal = 7
    state.stats.earnings = 50000
    normalized = rc.normalize_race_state(asdict(state))
    assert normalized.horses[0].form == 80
    assert normalized.horses[0].doping == 12
    assert normalized.stats.racesTotal == 7
    assert normalized.stats.earnings == 50000


def test_normalize_garbage() -> None:
    init = rc.create_initial_race_state(1)
    assert rc.normalize_race_state(None) == init
    assert rc.normalize_race_state("not an object") == init
    assert rc.normalize_race_state({"race": "garbage"}) == init


def test_normalize_old_save() -> None:
    normalized = rc.normalize_race_state({"week": 10, "funds": 1000})
    assert len(normalized.horses) == 3
    assert normalized.stats.racesTotal == 0
    assert normalized.activeBet is None


def test_normalize_horse_clamps() -> None:
    bad = rc.normalize_horse({"form": 999, "fatigue": -5, "doping": 500, "owner": "npc"}, "h1")
    assert bad.form == 100
    assert bad.fatigue == 0
    assert bad.doping == 100
    assert bad.owner == "npc"


def test_normalize_event_clamps() -> None:
    ev = rc.normalize_event({"purse": -100, "weather": "storm", "status": "weird"}, "e1")
    assert ev.purse == 0
    assert ev.weather == "clear"
    assert ev.status == "cancelled"


def test_normalize_stats_garbage() -> None:
    assert rc.normalize_stats(None) == rc.RaceStats()
    assert rc.normalize_stats({"racesTotal": -5, "earnings": "abc"}) == rc.RaceStats()


def test_default_horses_round_trip() -> None:
    normalized = [rc.normalize_horse(asdict(h), f"h_{i}") for i, h in enumerate(rc.DEFAULT_HORSES)]
    assert normalized == rc.DEFAULT_HORSES


# --- deterministic resolution ---------------------------------------------

def test_horse_win_chance() -> None:
    base = replace(rc.DEFAULT_HORSES[0], form=50, fatigue=0, doping=0)
    clear = rc.horse_win_chance(base, "clear")
    assert 0 < clear < 1
    assert rc.horse_win_chance(replace(base, fatigue=100), "clear") < clear
    assert rc.horse_win_chance(replace(base, doping=100), "clear") > clear


def test_resolve_race_deterministic() -> None:
    event = _event(id="race_1", name="Derby")
    result = rc.resolve_race(event, list(rc.DEFAULT_HORSES), _seed(12345))
    assert result.event.status == "completed"
    assert result.winnerId is not None
    assert result.payouts[result.winnerId] > 0


def test_resolve_race_same_seed() -> None:
    event = _event(id="race_2", name="Sprint", purse=8000, entryFee=400, weather="rain")

    def run(seed: int) -> object:
        return rc.resolve_race(event, list(rc.DEFAULT_HORSES), _seed(seed)).winnerId

    assert run(99) == run(99)
    assert run(1) is not None and run(2) is not None


def test_resolve_race_scandal() -> None:
    event = _event(id="race_3", name="Fixed", purse=5000, entryFee=200)
    horses = [replace(rc.DEFAULT_HORSES[0], doping=100), replace(rc.DEFAULT_HORSES[1], doping=0)]
    result = rc.resolve_race(event, horses, _seed(1))
    assert result.event.status == "completed"
    if result.scandal:
        assert result.winnerId is None
        assert result.event.dopingScandal is True
        assert any("ДОПИНГ-СКАНДАЛ" in line for line in result.logs)
    else:
        assert result.winnerId is not None


def test_place_bet_valid() -> None:
    state = rc.create_initial_race_state(1)
    event = _event(id="race_bet", name="Bet Race", purse=4000, entryFee=0)
    with_event = replace(state, events=[event])
    horse_id = with_event.horses[0].id
    result = rc.place_bet(with_event, 10000, "race_bet", horse_id, 1000)
    assert result.accepted is True
    assert result.fundsDelta == -1000
    assert result.state.activeBet == rc.RaceBet("race_bet", horse_id, 1000)


def test_place_bet_invalid() -> None:
    state = rc.create_initial_race_state(1)
    event = _event(id="race_bet2", name="Bet Race 2", purse=4000, entryFee=0)
    with_event = replace(state, events=[event])
    assert rc.place_bet(with_event, 100, "race_bet2", rc.DEFAULT_HORSES[0].id, 1000).accepted is False
    assert rc.place_bet(with_event, 10000, "race_bet2", "nope", 100).accepted is False
    completed = replace(with_event, events=[replace(event, status="completed")])
    assert rc.place_bet(completed, 10000, "race_bet2", rc.DEFAULT_HORSES[0].id, 100).accepted is False


def test_roll_doping_deterministic() -> None:
    assert rc.roll_doping_detected(_seed(1)) == rc.roll_doping_detected(_seed(1))


# --- golden fixtures -------------------------------------------------------

def _fingerprint(state: rc.RaceState) -> dict[str, object]:
    return {
        "horses": [
            {"id": h.id, "racesRun": h.racesRun, "racesWon": h.racesWon, "fatigue": h.fatigue,
             "doping": h.doping, "lifetimeEarnings": h.lifetimeEarnings, "status": h.status}
            for h in state.horses
        ],
        "events": [
            {"id": e.id, "status": e.status, "winnerId": e.winnerId, "dopingScandal": e.dopingScandal,
             "results": {hid: {"odds": r.odds, "placed": r.placed} for hid, r in e.results.items()}}
            for e in state.events
        ],
        "activeBet": None if state.activeBet is None else {
            "eventId": state.activeBet.eventId, "horseId": state.activeBet.horseId, "amount": state.activeBet.amount
        },
        "stats": {
            "racesTotal": state.stats.racesTotal, "racesWon": state.stats.racesWon,
            "earnings": state.stats.earnings, "spent": state.stats.spent, "raceBestPurse": state.stats.raceBestPurse,
        },
        "lastWeeklyReport": None if state.lastWeeklyReport is None else {
            "revenue": state.lastWeeklyReport.revenue, "expenses": state.lastWeeklyReport.expenses
        },
    }


def _clean_race() -> rc.RaceState:
    base = rc.create_initial_race_state(3)
    return replace(
        base,
        horses=[
            _horse(id="horse_3_0", name="Гроза", form=65, fatigue=10, owner="player", playerOwned=True, acquiredWeek=3),
            _horse(id="horse_3_1", name="Молния", form=55, fatigue=20, owner="player", playerOwned=True, acquiredWeek=3),
            _horse(id="npc_1", name="Вихрь", form=70, fatigue=5, owner="npc", playerOwned=False),
        ],
        events=[_event(id="race_3_1", week=3)],
        activeBet=rc.RaceBet("race_3_1", "horse_3_0", 1000),
    )


def _doping_scandal() -> rc.RaceState:
    base = rc.create_initial_race_state(5)
    return replace(
        base,
        horses=[
            _horse(id="horse_5_0", name="Гроза", form=60, fatigue=0, owner="player", playerOwned=True, acquiredWeek=5),
            _horse(id="npc_doped", name="Хищник", form=95, fatigue=0, doping=40, owner="npc", playerOwned=False),
        ],
        events=[_event(id="race_5_1", week=5, purse=20000, weather="rain")],
        activeBet=None,
    )


def _future_event() -> rc.RaceState:
    base = rc.create_initial_race_state(2)
    return replace(base, events=[_event(id="race_2_9", week=9)])


SCENARIOS = [
    ("clean_race", 7, 3, _clean_race),
    ("doping_scandal", 11, 5, _doping_scandal),
    ("future_event", 3, 2, _future_event),
]


def test_fixtures_exist() -> None:
    for name, *_ in SCENARIOS:
        assert (FIXTURE_ROOT / name / "output.json").exists()


def test_golden_fixtures() -> None:
    for name, seed, week, build in SCENARIOS:
        res = rc.advance_race_week(build(), week, _seed(seed))
        actual = {
            "revenue": res.revenue,
            "expenses": res.expenses,
            "racesWon": res.racesWon,
            "bestPurse": res.bestPurse,
            "state": _fingerprint(res.state),
        }
        expected = json.loads((FIXTURE_ROOT / name / "output.json").read_text(encoding="utf-8"))
        assert actual == expected, f"fixture {name} mismatch"