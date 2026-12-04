"""Race engine — pure state + race resolution, no React. Port of
``src/raceEngine.ts``.

Horses, race events, bets and the doping scandal. All randomness goes through an
injected ``RandomFn`` (see :mod:`emporium_core.rng`) so the Web, C# and Python
ports compute identical results from the same seed.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from random import random as _default_random

RaceHorseId = str
RaceEventId = str
RaceWeather = str
RaceStatus = str
HorseStatus = str

RandomFn = Callable[[], float]

BASE_FORM = 50
MAX_FORM = 100
MAX_FATIGUE = 100
FATIGUE_PER_RACE = 15
DOPING_CHANCE_PER_RACE = 0.08
DOPING_DETECTION_CHANCE = 0.6
DOPING_FINE_MULTIPLIER = 3
STABLE_UPKEEP_PER_HORSE = 500

EVENT_HISTORY_LIMIT = 40


@dataclass(slots=True)
class RaceHorse:
    id: RaceHorseId
    name: str
    form: float
    fatigue: float
    doping: float
    owner: str
    playerOwned: bool
    acquiredWeek: int
    racesRun: int
    racesWon: int
    lifetimeEarnings: int
    status: HorseStatus


@dataclass(slots=True)
class RaceResult:
    odds: float
    placed: bool


@dataclass(slots=True)
class RaceEvent:
    id: RaceEventId
    week: int
    name: str
    purse: int
    entryFee: int
    weather: RaceWeather
    status: RaceStatus
    winnerId: RaceHorseId | None
    dopingScandal: bool
    results: dict[RaceHorseId, RaceResult] = field(default_factory=dict)


@dataclass(slots=True)
class RaceBet:
    eventId: RaceEventId
    horseId: RaceHorseId
    amount: int


@dataclass(slots=True)
class RaceStats:
    racesTotal: int = 0
    racesWon: int = 0
    earnings: int = 0
    spent: int = 0
    raceBestPurse: int = 0


@dataclass(slots=True)
class RaceWeeklyReport:
    revenue: int = 0
    expenses: int = 0


@dataclass(slots=True)
class RaceState:
    horses: list[RaceHorse] = field(default_factory=list)
    events: list[RaceEvent] = field(default_factory=list)
    activeBet: RaceBet | None = None
    stats: RaceStats = field(default_factory=RaceStats)
    lastWeeklyReport: RaceWeeklyReport | None = None


def _num(value: object, fallback: float) -> float:
    try:
        parsed = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return fallback
    return parsed if math.isfinite(parsed) else fallback


def _clamp01(value: float) -> int:
    return max(0, min(100, math.floor(value)))


DEFAULT_HORSES: list[RaceHorse] = [
    RaceHorse("horse_starter_1", "Гроза", 65, 10, 0, "player", True, 1, 0, 0, 0, "active"),
    RaceHorse("horse_starter_2", "Молния", 55, 20, 0, "player", True, 1, 0, 0, 0, "active"),
    RaceHorse("horse_starter_3", "Тень", 45, 5, 0, "player", True, 1, 0, 0, 0, "active"),
]


def create_initial_race_state(week: int) -> RaceState:
    horses = [
        replace(h, id=f"horse_{week}_{index}", acquiredWeek=week)
        for index, h in enumerate(DEFAULT_HORSES)
    ]
    return RaceState(horses=horses, events=[], activeBet=None, stats=RaceStats(), lastWeeklyReport=None)


def normalize_horse(raw: object, fallback_id: str) -> RaceHorse:
    if not isinstance(raw, dict):
        return RaceHorse(fallback_id, "Безымянная", BASE_FORM, 0, 0, "npc", False, 1, 0, 0, 0, "active")
    owner = "player" if raw.get("owner") == "player" else "npc"
    raw_status = raw.get("status")
    status: HorseStatus = raw_status if raw_status in ("active", "resting", "injured", "retired") else "active"
    raw_id = raw.get("id")
    raw_name = raw.get("name")
    return RaceHorse(
        id=raw_id if isinstance(raw_id, str) and raw_id else fallback_id,
        name=raw_name if isinstance(raw_name, str) and raw_name else "Безымянная",
        form=_clamp01(_num(raw.get("form"), BASE_FORM)),
        fatigue=_clamp01(_num(raw.get("fatigue"), 0)),
        doping=_clamp01(_num(raw.get("doping"), 0)),
        owner=owner,
        playerOwned=bool(raw.get("playerOwned")) and owner == "player",
        acquiredWeek=max(1, math.floor(_num(raw.get("acquiredWeek"), 1))),
        racesRun=max(0, math.floor(_num(raw.get("racesRun"), 0))),
        racesWon=max(0, math.floor(_num(raw.get("racesWon"), 0))),
        lifetimeEarnings=max(0, math.floor(_num(raw.get("lifetimeEarnings"), 0))),
        status=status,
    )


def normalize_event(raw: object, fallback_id: str) -> RaceEvent:
    if not isinstance(raw, dict):
        return RaceEvent(fallback_id, 1, "Заезд", 0, 0, "clear", "cancelled", None, False, {})
    weather = raw.get("weather")
    weather_v: RaceWeather = weather if weather in ("clear", "rain", "heat") else "clear"
    status = raw.get("status")
    status_v: RaceStatus = status if status in ("scheduled", "completed", "cancelled") else "cancelled"
    raw_id = raw.get("id")
    raw_name = raw.get("name")
    raw_winner = raw.get("winnerId")
    results: dict[RaceHorseId, RaceResult] = {}
    raw_results = raw.get("results")
    if isinstance(raw_results, dict):
        for horse_id, value in raw_results.items():
            v = value if isinstance(value, dict) else {}
            results[horse_id] = RaceResult(
                odds=max(0, math.floor(_num(v.get("odds"), 0))),
                placed=bool(v.get("placed")),
            )
    return RaceEvent(
        id=raw_id if isinstance(raw_id, str) and raw_id else fallback_id,
        week=max(1, math.floor(_num(raw.get("week"), 1))),
        name=raw_name if isinstance(raw_name, str) and raw_name else "Заезд",
        purse=max(0, math.floor(_num(raw.get("purse"), 0))),
        entryFee=max(0, math.floor(_num(raw.get("entryFee"), 0))),
        weather=weather_v,
        status=status_v,
        winnerId=raw_winner if isinstance(raw_winner, str) else None,
        dopingScandal=bool(raw.get("dopingScandal")),
        results=results,
    )


def normalize_stats(raw: object) -> RaceStats:
    if not isinstance(raw, dict):
        return RaceStats()
    return RaceStats(
        racesTotal=max(0, math.floor(_num(raw.get("racesTotal"), 0))),
        racesWon=max(0, math.floor(_num(raw.get("racesWon"), 0))),
        earnings=max(0, math.floor(_num(raw.get("earnings"), 0))),
        spent=max(0, math.floor(_num(raw.get("spent"), 0))),
        raceBestPurse=max(0, math.floor(_num(raw.get("raceBestPurse"), 0))),
    )


def normalize_race_state(raw: object) -> RaceState:
    base = create_initial_race_state(1)
    if not isinstance(raw, dict):
        return base
    raw_horses = raw.get("horses")
    horses = (
        [normalize_horse(h, f"horse_{index}") for index, h in enumerate(raw_horses)]
        if isinstance(raw_horses, list)
        else base.horses
    )
    raw_events = raw.get("events")
    events = (
        [normalize_event(e, f"race_{index}") for index, e in enumerate(raw_events)]
        if isinstance(raw_events, list)
        else base.events
    )
    active_bet: RaceBet | None = None
    raw_bet = raw.get("activeBet")
    if (
        isinstance(raw_bet, dict)
        and isinstance(raw_bet.get("eventId"), str)
        and isinstance(raw_bet.get("horseId"), str)
    ):
        active_bet = RaceBet(
            eventId=raw_bet["eventId"],
            horseId=raw_bet["horseId"],
            amount=max(0, math.floor(_num(raw_bet.get("amount"), 0))),
        )
    last_weekly: RaceWeeklyReport | None = None
    raw_report = raw.get("lastWeeklyReport")
    if isinstance(raw_report, dict):
        last_weekly = RaceWeeklyReport(
            revenue=max(0, math.floor(_num(raw_report.get("revenue"), 0))),
            expenses=max(0, math.floor(_num(raw_report.get("expenses"), 0))),
        )
    return RaceState(
        horses=horses,
        events=events[-EVENT_HISTORY_LIMIT:],
        activeBet=active_bet,
        stats=normalize_stats(raw.get("stats")),
        lastWeeklyReport=last_weekly,
    )


def roll_doping_detected(random: RandomFn) -> bool:
    return random() < DOPING_DETECTION_CHANCE


def horse_win_chance(horse: RaceHorse, weather: RaceWeather) -> float:
    chance = horse.form / MAX_FORM
    chance *= 1 - horse.fatigue / (MAX_FATIGUE * 2)
    chance *= 1 + horse.doping / MAX_FORM * 0.3
    if weather == "rain":
        chance *= 0.9
    if weather == "heat":
        chance *= 0.95
    return max(0.01, min(0.99, chance))


@dataclass(slots=True)
class BetResult:
    state: RaceState
    accepted: bool
    fundsDelta: int
    log: str | None


def place_bet(
    state: RaceState,
    funds: float,
    event_id: RaceEventId,
    horse_id: RaceHorseId,
    amount: float,
) -> BetResult:
    event = next((e for e in state.events if e.id == event_id), None)
    if event is None or event.status != "scheduled":
        return BetResult(state, False, 0, "Заезд не найден или уже завершён.")
    horse = next((h for h in state.horses if h.id == horse_id), None)
    if horse is None or horse.status != "active":
        return BetResult(state, False, 0, "Лошадь не найдена или не готова к заезду.")
    bet_amount = max(0, math.floor(amount))
    if bet_amount == 0 or bet_amount > funds:
        return BetResult(state, False, 0, "Неверная сумма ставки или недостаточно средств.")
    if state.activeBet is not None:
        return BetResult(state, False, 0, "Уже сделана ставка на этот заезд.")
    next_state = replace(state, activeBet=RaceBet(event_id, horse_id, bet_amount))
    return BetResult(next_state, True, -bet_amount, f"Ставка {bet_amount} на {horse.name} принята.")


@dataclass(slots=True)
class RaceResolution:
    event: RaceEvent
    horses: list[RaceHorse]
    winnerId: RaceHorseId | None
    scandal: bool
    payouts: dict[RaceHorseId, int]
    logs: list[str]


def resolve_race(
    event: RaceEvent,
    horses: list[RaceHorse],
    random: RandomFn = _default_random,
) -> RaceResolution:
    logs: list[str] = []
    active = [h for h in horses if h.status == "active"]
    if not active:
        cancelled = replace(event, status="cancelled", winnerId=None, dopingScandal=False)
        return RaceResolution(cancelled, horses, None, False, {}, ["Заезд отменён: нет активных лошадей."])

    chances = [horse_win_chance(h, event.weather) for h in active]
    total_chance = sum(chances)
    roll = random() * total_chance
    winner_index = -1
    for i in range(len(active)):
        roll -= chances[i]
        if roll <= 0:
            winner_index = i
            break
    if winner_index < 0:
        winner_index = len(active) - 1
    winner = active[winner_index]

    updated_horses: list[RaceHorse] = []
    for index, h in enumerate(horses):
        is_winner = index == winner_index
        next_horse = replace(h, racesRun=h.racesRun + 1, fatigue=_clamp01(h.fatigue + FATIGUE_PER_RACE))
        if is_winner:
            next_horse.racesWon += 1
            next_horse.lifetimeEarnings += math.floor(event.purse * 0.5)
        if h.doping > 0 and random() < DOPING_CHANCE_PER_RACE:
            next_horse.doping = _clamp01(h.doping + 10)
        updated_horses.append(next_horse)

    winner_updated = next((h for h in updated_horses if h.id == winner.id), None)
    scandal = False
    payouts: dict[RaceHorseId, int] = {}

    if winner_updated is not None and winner_updated.doping > 0 and roll_doping_detected(random):
        scandal = True
        logs.append(
            f"ДОПИНГ-СКАНДАЛ: {winner_updated.name} disqualified — заезд отменён, "
            f"ставки возвращены, штраф {event.purse * DOPING_FINE_MULTIPLIER}."
        )
    else:
        placed = [h for h in updated_horses if h.id == winner.id or h.racesWon > 0]
        share = math.floor(event.purse / max(1, len(placed)))
        for h in placed:
            payouts[h.id] = share
        logs.append(f"{winner.name} wins {event.name} ({event.weather}) — purse {event.purse}.")

    results = {
        h.id: RaceResult(
            odds=1 / max(0.01, horse_win_chance(h, event.weather)),
            placed=payouts.get(h.id, 0) > 0,
        )
        for h in updated_horses
    }
    finished_event = replace(
        event, status="completed", winnerId=winner.id, dopingScandal=scandal, results=results
    )
    return RaceResolution(finished_event, updated_horses, winner.id, scandal, payouts, logs)


@dataclass(slots=True)
class RaceWeekResult:
    state: RaceState
    revenue: int
    expenses: int
    racesWon: int
    bestPurse: int
    logs: list[str]


def advance_race_week(
    state: RaceState,
    week: int,
    random: RandomFn = _default_random,
) -> RaceWeekResult:
    revenue = 0
    expenses = 0
    races_won = 0
    best_purse = 0
    logs: list[str] = []
    horses = state.horses
    next_events: list[RaceEvent] = []
    active_bet = state.activeBet

    for event in state.events:
        if event.status == "scheduled" and event.week <= week and len(horses) > 0:
            result = resolve_race(event, horses, random)
            horses = result.horses
            next_events.append(result.event)
            for horse_id, payout in result.payouts.items():
                horse = next((h for h in horses if h.id == horse_id), None)
                if horse is not None and horse.playerOwned and payout > 0:
                    revenue += payout
                    logs.append(f"{horse.name} won {event.name} — prize {payout} to the treasury.")
            if active_bet is not None and active_bet.eventId == event.id:
                bet_horse = next((h for h in horses if h.id == active_bet.horseId), None)
                won = bet_horse.id == result.winnerId if bet_horse is not None else False
                odds = result.event.results.get(active_bet.horseId, RaceResult(1, False)).odds
                payout = math.floor(active_bet.amount * max(1, odds)) if won else 0
                revenue += payout
                horse_name = bet_horse.name if bet_horse is not None else active_bet.horseId
                if won:
                    logs.append(f"Ставка на {horse_name} выиграла — выплата {payout}.")
                else:
                    logs.append(f"Ставка на {horse_name} проиграла.")
            if result.scandal:
                expenses += result.event.purse * DOPING_FINE_MULTIPLIER
            elif result.winnerId:
                races_won += 1
                best_purse = max(best_purse, result.event.purse)
        else:
            next_events.append(event)

    active_count = sum(1 for h in horses if h.status == "active")
    expenses += active_count * STABLE_UPKEEP_PER_HORSE
    if active_count > 0:
        logs.append(f"Содержание конюшни: {active_count} лошадей · -{active_count * STABLE_UPKEEP_PER_HORSE}.")

    completed_this_week = sum(
        1 for e in next_events if e.status == "completed" and e.week == week
    )
    next_state = RaceState(
        horses=horses,
        events=next_events[-EVENT_HISTORY_LIMIT:],
        activeBet=None,
        stats=RaceStats(
            racesTotal=state.stats.racesTotal + completed_this_week,
            racesWon=state.stats.racesWon,
            earnings=state.stats.earnings + revenue,
            spent=state.stats.spent + expenses,
            raceBestPurse=max(state.stats.raceBestPurse, best_purse),
        ),
        lastWeeklyReport=RaceWeeklyReport(revenue, expenses),
    )
    return RaceWeekResult(next_state, revenue, expenses, races_won, best_purse, logs)