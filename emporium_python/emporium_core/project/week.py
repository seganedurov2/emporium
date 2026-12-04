"""The weekly cycle of the campaign вЂ” port of ``src/campaignWeek.ts``.

``advance_campaign_week(state, deps)`` computes one whole week in a single
value: the next campaign state (a ``dict`` in the same camelCase shape
``save_state.migrateCampaignState`` produces), the log lines, the event to open,
the achievement toast, the ending and the records to store.

The order of operations and the arithmetic are the same as in TypeScript, so a
save written by the web build keeps the same weekly result (golden fixtures).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable

from emporium_core.campaign.campaign_goal_advance import WeeklyMetaInput
from emporium_core.campaign.campaign_goal_advance import WeeklyStatsDelta
from emporium_core.campaign.campaign_goal_advance import applyWeeklyMetaProgress as apply_weekly_meta_progress
from emporium_core.campaign.campaign_goal_advance import recordFinishedWeek as record_finished_week
from emporium_core.campaign.campaign_script import ScriptSnapshot
from emporium_core.campaign.campaign_script import actForWeek
from emporium_core.campaign.campaign_script import advanceCampaignScript
from emporium_core.campaign.campaign_script import createCampaignScript
from emporium_core.campaign.campaign_script import getCampaignActMilestones
from emporium_core.project.constants import EXHAUSTION_LABELS
from emporium_core.project.constants import HEALTH_LABELS
from emporium_core.project.constants import OFF_DUTY_EXHAUSTION_RECOVERY
from emporium_core.currency import format_money
from emporium_core.engines import buildings as bld
from emporium_core.engines import capture_ops as cops
from emporium_core.engines import caravan_raids as raids
from emporium_core.engines import employees as emp
from emporium_core.engines import expansion_events as xev
from emporium_core.engines import hospital as hosp
from emporium_core.engines import market_economy as mkt
from emporium_core.engines import market_improvements as mimp
from emporium_core.engines import pleasure_house as hous
from emporium_core.engines import pregnancy as preg
from emporium_core.engines import psychologist as psy
from emporium_core.engines import race as races
from emporium_core.engines import rest_zone as rest
from emporium_core.engines import slave_contracts as slave
from emporium_core.engines import strip_club as strip
from emporium_core.engines import synergy as syn
from emporium_core.engines.administrator import generateVenueRequests as generate_venue_requests
from emporium_core.engines.auction_house import AUCTION_INSPECTION_BALANCE
from emporium_core.engines.auction_house import createGoodsLot as create_goods_lot
from emporium_core.engines.auction_house import createProgressionLot as create_progression_lot
from emporium_core.engines.auction_house import getAuctionHouseStaff as get_auction_house_staff
from emporium_core.engines.auction_house import shouldSpawnProgressionItem as should_spawn_progression_item
from emporium_core.engines.bankruptcy import advance_bankruptcy_week
from emporium_core.engines.beauty_salon import MANAGER_TRAITS, TREATMENTS
from emporium_core.engines.contracts import generate_contract
from emporium_core.engines.events import get_random_event_with_auction
from emporium_core.engines.exhaustion import weekly_health_wear
from emporium_core.engines.game import calculateAttractiveness as calculate_attractiveness
from emporium_core.engines.game import generateSlaveCharacter as generate_slave_character
from emporium_core.engines.game import refreshMarketPool as refresh_market_pool
from emporium_core.engines.meta_progress import ACHIEVEMENT_BY_ID
from emporium_core.engines.meta_progress import evaluate_achievements
from emporium_core.rng import RandomFn

__all__ = [
    "WeeklyDeps",
    "WeeklyAdvance",
    "advanceArenaSeason",
    "advance_campaign_week",
    "roll_chance",
]

VENUE_KEYS = (
    "beauty_salon",
    "strip_club",
    "pleasure_house",
    "trade",
    "security",
    "auction_house",
    "bdsm_room",
)

SUPPLY_DISCOUNT = (1.0, 1.0, 0.75, 0.65)

LOSS_CAUSES = ("погодные условия", "голод", "болезни")


# --------------------------------------------------------------------------- #
# What the caller owns (the component in TS, a ``dict`` here)
# --------------------------------------------------------------------------- #
@dataclass
class WeeklyDeps:
    """Everything the weekly cycle reads from the caller rather than the save."""

    #: In-app toast sink (loan and bankruptcy milestones). Stored, not shown here.
    show_notify: Callable[[str], None] = lambda _message: None
    #: Hospital ledger line for every admission.
    push_hospital_notice: Callable[[str], None] = lambda _message: None
    #: Average fatigue an operative sheds per week while left «без работы».
    off_duty_exhaustion_recovery: float = OFF_DUTY_EXHAUSTION_RECOVERY
    #: Ambushes already waiting in the modal stack; new ones are capped.
    queued_raids: int = 0
    max_queued_raids: int = 3
    hospital_level: int = 0
    #: ``hosp.HospitalStaffEffects`` instance.
    hospital_staff: Any = None
    hospital_psychologists_on_duty: list[Any] = field(default_factory=list)
    #: Local records board and leaderboard, persisted outside the campaign save.
    game_records: Any = None
    leaderboard: list[Any] = field(default_factory=list)
    #: Week RNG. ``None`` -> ``random.random`` (same as the TS default).
    random: RandomFn | None = None

    def __post_init__(self) -> None:
        # The record board is a dataclass, not the TS object literal passed down
        # from the component: nothing in the engines accepts ``None`` there.
        if self.game_records is None:
            from emporium_core.engines.meta_progress import create_empty_records

            self.game_records = create_empty_records()


@dataclass
class WeeklyAdvance:
    """The pure result of one week: what the player sees and what must be stored."""

    next_state: dict[str, Any]
    logs: list[str]
    #: Week that just began, for the caller's log lines.
    week_number: int
    #: The toast the caller shows once the state is written.
    notify: str
    #: Title of the first achievement unlocked this week, if any.
    achievement_notify: str | None
    #: Set when this week ended the campaign.
    ending: dict[str, Any] | None
    game_records: Any
    leaderboard: list[Any]
    #: True when the campaign goal was reached this week.
    campaign_ended: bool
    #: The event to open this week, or ``None``.
    scheduled_event: Any
    #: Ambushes rolled this week, to be queued by the caller.
    pending_raids: list[Any]
    net_income: float
    loan_payment: float


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _rng(random: RandomFn | None) -> RandomFn:
    if random is None:
        import random as _random

        return _random.random
    return random


def roll_chance(probability: float, random: RandomFn | None = None) -> bool:
    """A roll with a probability. The week's RNG must be used (W0 determinism)."""
    return _rng(random)() < probability


def _get(mapping: Any, key: str, default: Any = None) -> Any:
    """Read a camelCase key from a dict (the campaign save shape) or an object."""
    if mapping is None:
        return default
    if isinstance(mapping, dict):
        return mapping.get(key, default)
    return getattr(mapping, key, default)


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return dict(value)
    if hasattr(value, "__dataclass_fields__"):
        from dataclasses import asdict

        return asdict(value)
    return dict(value or {})


def _asdict(value: Any) -> dict[str, Any]:
    """The camelCase dict shape the save schema stores (not snake_case asdict)."""
    if value is None:
        return {}
    if isinstance(value, dict):
        return dict(value)
    keys = ("week", "revenue", "expenses", "netIncome", "treasuryAfter")
    if all(hasattr(value, key) for key in keys):
        return {
            "week": int(getattr(value, "week")),
            "revenue": dict(getattr(value, "revenue") or {}),
            "expenses": dict(getattr(value, "expenses") or {}),
            "netIncome": float(getattr(value, "netIncome") or 0.0),
            "treasuryAfter": float(getattr(value, "treasuryAfter") or 0.0),
        }
    return _as_dict(value)


def _character_copy(character: Any, **changes: Any) -> Any:
    """Apply field changes to a Character without mutating the caller's object."""
    from dataclasses import fields as dc_fields
    from dataclasses import replace

    valid = {f.name for f in dc_fields(character)}
    clean = {key: value for key, value in changes.items() if key in valid}
    return replace(character, **clean) if clean else character


def _matches_reference(character: Any, reference: Any) -> bool:
    from dataclasses import fields as dc_fields

    changes = {f.name: getattr(reference, f.name) for f in dc_fields(reference)}
    return _character_copy(character, **changes)


def _attr(character: Any, name: str, default: Any = 0) -> Any:
    value = getattr(character, name, None)
    return default if value is None else value


# --------------------------------------------------------------------------- #
# Weekly event roll
# --------------------------------------------------------------------------- #
def pickWeeklyEvent(state: dict[str, Any], funds: float, random: RandomFn | None = None) -> Any:
    """Rolls the event of the week: ambushes win over everything, then on each
    fourth week the auction is kept, otherwise a 35% chance opens an expansion
    event (65%) or a random event."""
    rng = _rng(random)
    if rng() >= 0.35:
        return None
    view = _with_funds(state, funds)
    if state["week"] % 4 == 0:
        return get_random_event_with_auction(view, rng)

    script = state.get("campaignScript") or {}
    act_id = _get(script, "actId") or actForWeek(state["week"]).id
    history = state.get("eventHistory") or []
    expansion_context = xev.ExpansionEventContext(
        week=state["week"],
        funds=funds,
        reputation=state["reputation"],
        employees=state.get("employees") or [],
        auxiliary_buildings=_building_states(state.get("auxiliaryBuildings") or []),
        act_id=act_id,
        recent_event_ids=[_get(entry, "id") for entry in history],
        event_cooldowns=state.get("eventCooldowns") or {},
    )
    expansion_event = xev.choose_expansion_event(
        expansion_context, state.get("seenExpansionEventIds") or [], rng
    )
    if expansion_event is not None and rng() < 0.65:
        return expansion_event
    return get_random_event_with_auction(view, rng)


def _with_funds(state: dict[str, Any], funds: float) -> dict[str, Any]:
    """``{...state, funds}`` вЂ” the dict is rebuilt so callers never see a mutation."""
    view = dict(state)
    view["funds"] = funds
    return view


def _weekly_report_from_state(state: dict[str, Any], funds: float) -> Any:
    """The stored report, or a zero snapshot when the campaign never finished a week.

    The engines that look at last week's finance (the administrator, the market
    improvement offers) read it as an object, so the dict is always normalised —
    they run on week 1 too, when no report exists yet.
    """
    stored = state.get("lastWeeklyReport")
    if stored is None:
        return _fill_weekly_report(
            {
                "week": max(1, int(state.get("week", 1)) - 1),
                "revenue": {},
                "expenses": {},
                "netIncome": 0.0,
                "treasuryAfter": funds,
            }
        )
    return _fill_weekly_report(stored)

# --------------------------------------------------------------------------- #
# Arena season bookkeeping
# --------------------------------------------------------------------------- #
def _refresh_challenge_board(career: Any, week: int) -> dict[str, Any]:
    """Moves the challenge board onto the week it was issued for.

    Matches are banked against the board of the week they were played in, and the
    window stamp (``issuedWeek``) survives a reload instead of falling back to 0.
    """
    from emporium_core.arena.career import generateDailyChallenges, generateWeeklyChallenges

    issued_week = week if isinstance(week, (int, float)) and math.isfinite(week) and week > 0 else 1
    board = career.challenges
    daily = _get(board, "daily") or []
    weekly = _get(board, "weekly") or []
    if board is None or len(daily) == 0 or len(weekly) == 0:
        return {
            "daily": generateDailyChallenges(career.profile),
            "weekly": generateWeeklyChallenges(career.profile),
            "issuedWeek": issued_week,
        }
    next_board = dict(board) if isinstance(board, dict) else _as_dict(board)
    next_board["issuedWeek"] = issued_week
    return next_board


def advanceArenaSeason(
    career: Any | None,
    week: int,
    log: Callable[[str], None],
) -> tuple[Any, float]:
    """Arena season bookkeeping for one campaign week.

    The season lives in the same save as the career profile, moves one week per
    campaign week, and pays every newly crossed reward-ladder step into the
    treasury exactly once. Returns ``(career, funds_gained)``.
    """
    from dataclasses import replace

    from emporium_core.arena.career import (
        advanceSeasonWeek,
        createSeasonState,
        createShooterCareerSave,
        markSeasonRewardsPaid,
        pendingSeasonRewards,
    )

    # 0.9.5: a campaign that never played on the arena still carries the season вЂ”
    # otherwise the first tick creates a fresh one, the next reads "no season",
    # and every week looks like week 1 of season 1.
    career = career or createShooterCareerSave()
    current = career.season or createSeasonState()
    challenges = _refresh_challenge_board(career, week)
    pending = pendingSeasonRewards(current)
    funds_gained = 0.0

    for entry in pending:
        reward = entry["reward"]
        payload = reward["reward"] if isinstance(reward, dict) else reward.reward
        reward_type = payload.get("type") if isinstance(payload, dict) else payload.type
        reward_value = payload.get("value") if isinstance(payload, dict) else payload.value
        rank = reward.get("rankThreshold") if isinstance(reward, dict) else reward.rankThreshold
        if reward_type == "currency" and isinstance(reward_value, (int, float)):
            funds_gained += reward_value
            log(
                f"СЕЗОН АРЕНЫ: достигнут ранг {rank} вЂ” награда "
                f"{format_money(reward_value)} зачислена в казну."
            )
        elif reward_type == "title":
            log(f"СЕЗОН АРЕНЫ: достигнут ранг {rank} вЂ” получено звание В«{reward_value}В».")

    paid = (
        markSeasonRewardsPaid(current, [entry["index"] for entry in pending])
        if pending
        else current
    )
    season, rolled_over = advanceSeasonWeek(paid)
    if rolled_over:
        finale = season.lastFinale
        if finale is not None:
            funds_gained += finale.currency
            log(
                f"СЕЗОН АРЕНЫ: сезон {current.season} завершён. Место: {finale.tier} "
                f"(ранг {finale.rank}, {finale.matches} матчей, {finale.wins} побед) вЂ” призовые "
                f"{format_money(finale.currency)} зачислены в казну."
            )
        log(f"СЕЗОН АРЕНЫ: стартовал сезон {season.season}.")

    return replace(career, season=season, challenges=challenges), funds_gained

# --------------------------------------------------------------------------- #
# The week itself
# --------------------------------------------------------------------------- #
def _deps_now(deps: WeeklyDeps | None) -> WeeklyDeps:
    return deps or WeeklyDeps()


def _hospital_staff(deps: WeeklyDeps) -> Any:
    if deps.hospital_staff is not None:
        return deps.hospital_staff
    return hosp.HospitalStaffEffects(nurses=0, midwives=0, nurseBonus=0, midwifeBonus=0)


def advance_campaign_week(state: dict[str, Any], deps: WeeklyDeps | None = None) -> WeeklyAdvance:
    """One campaign week, computed as a value (port of ``advanceCampaignWeek``)."""
    deps = _deps_now(deps)
    random: RandomFn = _rng(deps.random)

    game_state: dict[str, Any] = _apply_deferred_expansion_effects(state)
    current_funds = float(game_state.get("funds", 0) or 0)
    next_week_number = int(game_state["week"]) + 1

    # --- Arena season ------------------------------------------------------
    # The season keeps the campaign calendar and pays newly crossed ladder
    # steps into the treasury. A campaign without an arena gets the save on the
    # first tick, otherwise the season would restart every week.
    arena_logs: list[str] = []
    career, season_funds = advanceArenaSeason(
        game_state.get("shooterCareer"), next_week_number, arena_logs.append
    )
    current_funds += season_funds

    # --- Buildings, employees ---------------------------------------------
    upgraded = bld.advance_building_upgrades(_building_states(game_state.get("auxiliaryBuildings") or []))
    auxiliary_buildings = [_building_to_dict(building) for building in upgraded.buildings]
    upgrade_logs: list[str] = []
    for building_id in upgraded.completed_ids:
        definition = bld.get_building_definition(building_id)
        completed = next((item for item in auxiliary_buildings if _get(item, "id") == building_id), None)
        upgrade_logs.append(f"Здание В«{definition.name}В» улучшено до уровня {completed.level if completed else 0}.")

    building_effects = bld.calculate_building_weekly_effects(
        _building_states(auxiliary_buildings), game_state.get("employees") or []
    )
    employee_week = emp.advance_employees_week(
        game_state.get("employees") or [], building_effects, int(game_state["week"])
    )

    # Patients occupy a bed for the whole stay, including recovery, so they earn
    # nothing from their venue while they are on the ward.
    hospital_patient_ids = {
        _get(patient, "characterId") for patient in (_get(game_state.get("hospital") or {}, "patients") or [])
    }
    # Operatives on a rest program are away from every venue until they return.
    resting_ids = {
        _get(placement, "characterId")
        for placement in (_get(game_state.get("restZone") or {}, "placements") or [])
    }

    roster = game_state.get("roster") or []

    # --- Venue revenue (one synergy calculation per venue per week) --------
    venue_synergies: dict[str, Any] = {}
    for venue in VENUE_KEYS:
        staff = [c for c in roster if getattr(c, "assignedVenue", None) == venue]
        venue_synergies[venue] = syn.calculate_venue_synergies(staff)

    venue_revenue = 0.0
    updated_roster_venues = []
    for character in roster:
        if _get(character, "pregnancy") is not None and _get(_get(character, "pregnancy"), "status") == "hospitalized":
            updated_roster_venues.append(character)
            continue
        # Operatives deployed on a capture operation are away from every venue.
        if (
            cops.isOnCaptureOp(character)
            or getattr(character, "id", None) in hospital_patient_ids
            or getattr(character, "id", None) in resting_ids
        ):
            updated_roster_venues.append(character)
            continue
        # Operatives kept «без работы» stay on payroll but generate nothing.
        if getattr(character, "assignedVenue", None) == "unassigned":
            updated_roster_venues.append(character)
            continue

        attractiveness = calculate_attractiveness(character)
        venue = getattr(character, "assignedVenue", None)
        if venue == "beauty_salon":
            multiplier = venue_synergies["beauty_salon"].total_revenue_multiplier
            venue_revenue += math.floor((_attr(character, "skill") * 55 + attractiveness * 20) * multiplier)
            updated_roster_venues.append(character)
        elif venue == "strip_club":
            club_multiplier = strip.strip_club_revenue_multiplier(game_state.get("stripClubUpgrades"))
            multiplier = venue_synergies["strip_club"].total_revenue_multiplier
            venue_revenue += math.floor(
                (_attr(character, "skill") * 65 + attractiveness * 35) * club_multiplier * multiplier
            )
            updated_roster_venues.append(character)
        elif venue == "pleasure_house":
            house_multiplier = hous.pleasure_house_revenue_multiplier(game_state.get("pleasureHouseUpgrades"))
            multiplier = venue_synergies["pleasure_house"].total_revenue_multiplier
            revenue = math.floor(
                (_attr(character, "skill") * 80 + attractiveness * 50) * house_multiplier * multiplier
            )
            venue_revenue += revenue
            stats = _get(character, "pleasureStats") or {}
            submission_multiplier = (_attr(character, "submission", 50)) / 50
            add_vaginal = math.floor((random() * 4 + 2) * submission_multiplier)
            add_anal = math.floor((random() * 3 + 1) * submission_multiplier)
            updated_roster_venues.append(
                _character_copy(
                    character,
                    pleasureStats={
                        "vaginalCount": (_get(stats, "vaginalCount") or 0) + add_vaginal,
                        "analCount": (_get(stats, "analCount") or 0) + add_anal,
                        "totalEarnings": (_get(stats, "totalEarnings") or 0) + revenue,
                    },
                )
            )
        else:
            multiplier = venue_synergies.get(venue or "trade", venue_synergies["trade"]).total_revenue_multiplier
            venue_revenue += math.floor((_attr(character, "skill") * 45 + 5000) * multiplier)
            updated_roster_venues.append(character)

    caravan_earnings = 0.0
    updated_caravans: list[Any] = []
    new_logs: list[str] = list(arena_logs)
    new_caravan_prisoners: list[Any] = []
    new_goods_lots: list[Any] = []
    new_progression_lots: list[Any] = []

    # Ambushes that fired this week. Caravans roll once per week on the road and
    # capture operations roll harder still, so several can land in the same week.
    # Only as many as the modal stack can still hold are rolled.
    pending_raids: list[Any] = []
    raid_slots = max(0, int(deps.max_queued_raids) - int(deps.queued_raids))
    new_logs.extend(upgrade_logs)

    # --- Capture operations ("захват") -------------------------------------
    capture_funds_total = 0.0
    capture_reputation_total = 0.0
    seized_targets: list[Any] = []
    lost_squad_ids: set[str] = set()
    wounded_squad_ids: set[str] = set()
    updated_capture_ops: list[Any] = []

    for operation in game_state.get("captureOperations") or []:
        if _get(operation, "status") != "outbound":
            updated_capture_ops.append(operation)
            continue
        remaining = int(_get(operation, "weeksRemaining", 0)) - 1
        if remaining > 0:
            raid_fired = False
            if len(pending_raids) < raid_slots:
                raid = raids.trySpawnCaptureRaid(
                    operation,
                    building_effects.escort_crew,
                    _raid_tuning(building_effects),
                    random,
                )
                if raid is not None:
                    raid_fired = True
                    pending_raids.append(raid)
                    new_logs.append(
                        f"ЗАСАДА: отряд В«{_get(operation, 'codename')}В» перехвачен на пути в "
                        f"{_get(operation, 'targetRegionName')} ({_get(raid, 'enemyName')}), цель вЂ” "
                        f"{_get(operation, 'targetName')}."
                    )
            updated_capture_ops.append(
                _operation_copy(
                    operation,
                    weeksRemaining=remaining,
                    raidsTriggered=int(_get(operation, "raidsTriggered", 0)) + (1 if raid_fired else 0),
                )
            )
            continue

        # Arrival: the squad moves on the target.
        resolution = cops.resolveCaptureArrival(operation, random)
        capture_funds_total += resolution.fundsDelta
        capture_reputation_total += resolution.reputationDelta
        if resolution.captured is not None:
            seized_targets.append(resolution.captured)
            new_logs.append(
                f"Из региона {_get(operation, 'targetRegionName')} доставлен 1 пленник "
                f"({resolution.captured.name}) вЂ” обращён в дом удовольствия без работы."
            )
        lost_squad_ids.update(resolution.squadLostIds)
        wounded_squad_ids.update(resolution.squadWoundedIds)
        updated_capture_ops.append(
            _operation_copy(operation, weeksRemaining=0, status=resolution.status)
        )

    # --- Caravans ----------------------------------------------------------
    for caravan in game_state.get("caravans") or []:
        if _get(caravan, "status") != "traveling":
            updated_caravans.append(caravan)
            continue
        remaining = int(_get(caravan, "weeksRemaining", 0)) - 1
        # A caravan is ambushed on every week it spends on the road (never on the
        # week it arrives).
        raid_fired = False
        if remaining > 0 and len(pending_raids) < raid_slots:
            leader_id = _get(caravan, "leaderId")
            leader_name = _get(caravan, "leaderName")
            if leader_id:
                leader = next((c for c in roster if getattr(c, "id", None) == leader_id), None)
            else:
                leader = next((c for c in roster if getattr(c, "name", None) == leader_name), None)
            crew = [
                c
                for c in roster
                if getattr(c, "assignedVenue", None) == "trade"
                and getattr(c, "id", None) != getattr(leader, "id", object())
                and not cops.isOnCaptureOp(c)
                and getattr(c, "id", None) not in resting_ids
            ]
            raid = raids.trySpawnRaid(
                caravan,
                leader,
                [leader, *crew] if leader is not None else crew,
                building_effects.escort_crew,
                _raid_tuning(building_effects),
                random,
            )
            if raid is not None:
                raid_fired = True
                pending_raids.append(raid)
                new_logs.append(
                    f"ЗАСАДА НА КАРАВАН: В«{_get(caravan, 'name')}В» атакован ({_get(raid, 'enemyName')}) "
                    f"на маршруте в {_get(caravan, 'destRegion')}!"
                )

        # Weather, hunger or disease can claim a caravan on the road. This is
        # mutually exclusive with an ambush in the same week.
        if remaining > 0 and not raid_fired:
            dest_danger = raids.dangerForRegion(_get(caravan, "destRegion"))
            if random() < dest_danger * 0.15:
                cause = LOSS_CAUSES[math.floor(random() * 3)]
                new_logs.append(
                    f"Караван В«{_get(caravan, 'name')}В» потерян при {cause} на маршруте в "
                    f"{_get(caravan, 'destRegion')}! Инвестиции потеряны "
                    f"(-{format_money(_get(caravan, 'investment', 0))})."
                )
                updated_caravans.append(
                    _caravan_copy(
                        caravan,
                        weeksRemaining=0,
                        raidsTriggered=int(_get(caravan, "raidsTriggered", 0) or 0),
                        status="lost",
                        endWeek=next_week_number,
                    )
                )
                continue

        if remaining <= 0:
            caravan_earnings += float(_get(caravan, "investment", 0) or 0)
            appraiser = get_auction_house_staff(
                _building_states(game_state.get("auxiliaryBuildings") or []),
                game_state.get("employees") or [],
            ).appraiser
            counterfeit = (
                AUCTION_INSPECTION_BALANCE["riskyCounterfeitChance"]
                if int(_get(caravan, "raidsTriggered", 0) or 0) > 0
                else AUCTION_INSPECTION_BALANCE["counterfeitChance"]
            )
            goods_lot = create_goods_lot(caravan, next_week_number, random, appraiser, counterfeit)
            new_goods_lots.append(goods_lot)
            new_logs.append(
                f"Караван В«{_get(caravan, 'name')}В» под командованием {_get(caravan, 'leaderName')} "
                f"благополучно прибыл в {_get(caravan, 'destRegion')}. Инвестиции "
                f"{format_money(_get(caravan, 'investment', 0))} возвращены; товарный лот "
                f"В«{goods_lot.productName}В» оценён в {format_money(goods_lot.appraisedValue)}."
            )
            # A rare special progression item rides along with the caravan and
            # upgrades the pleasure-house track.
            if should_spawn_progression_item(random):
                target_track = hous.PLEASURE_HOUSE_UPGRADE_IDS[math.floor(random() * len(hous.PLEASURE_HOUSE_UPGRADE_IDS))]
                progression_lot = create_progression_lot(caravan, next_week_number, target_track, random)
                new_progression_lots.append(progression_lot)
                new_logs.append(
                    f"С караваном В«{_get(caravan, 'name')}В» прибыл специальный предмет прогрессии "
                    f"В«{progression_lot.productName}В» ({hous.PLEASURE_HOUSE_UPGRADES[target_track].name}). "
                    "Продаётся только на аукционе."
                )
            # The caravan brought back prisoners from the region it travelled out
            # of: unpaid («без работы») labour for the pleasure house.
            origin_region_id = raids.regionNameToId(_get(caravan, "originRegion")) or "03_western_europe"
            for _ in range(3):
                prisoner = generate_slave_character(
                    slave.SlaveCharacterParams(regionId=origin_region_id, quality="medium", origin="caravan_completion"),
                    random,
                )
                new_caravan_prisoners.append(
                    _character_copy(prisoner, acquiredWeek=next_week_number, assignedVenue="unassigned")
                )
            new_logs.append("Из региона прибыло 3 пленника вЂ” обращены в дом удовольствия без работы.")
            updated_caravans.append(
                _caravan_copy(
                    caravan,
                    weeksRemaining=0,
                    raidsTriggered=int(_get(caravan, "raidsTriggered", 0) or 0),
                    status="completed",
                    endWeek=next_week_number,
                )
            )
        else:
            updated_caravans.append(
                _caravan_copy(
                    caravan,
                    weeksRemaining=remaining,
                    raidsTriggered=int(_get(caravan, "raidsTriggered", 0) or 0) + (1 if raid_fired else 0),
                )
            )

    # --- VIP client contracts ---------------------------------------------
    contract_earnings = 0.0
    updated_contracts: list[Any] = []
    reputation = float(game_state.get("reputation", 0) or 0)
    for contract in game_state.get("contracts") or []:
        if _get(contract, "status") != "active":
            updated_contracts.append(contract)
            continue
        remaining = int(_get(contract, "weeksRemaining", 0)) - 1
        if remaining > 0:
            updated_contracts.append(_dict_copy(contract, weeksRemaining=remaining))
            continue

        assigned_ids = _get(contract, "assignedOperativeIds") or []
        assigned = [c for c in roster if getattr(c, "id", None) in set(assigned_ids)]
        if assigned:
            avg_attractiveness = round(
                sum(calculate_attractiveness(c) for c in assigned) / len(assigned)
            )
            avg_skill = round(sum(_attr(c, "skill") for c in assigned) / len(assigned))
        else:
            avg_attractiveness = 0
            avg_skill = 0

        if not assigned:
            penalty = round(_get(contract, "rewardFunds", 0) * 0.3)
            contract_earnings -= penalty
            reputation = max(0, reputation - 5)
            new_logs.append(
                f"VIP-контракт В«{_get(contract, 'title')}В» ПРОВАЛЕН: не назначены оперативники. "
                f"Штраф: -{format_money(penalty)}, репутация -5."
            )
            updated_contracts.append(
                _dict_copy(
                    contract,
                    status="failed",
                    failedReason="Не назначены оперативники",
                    weeksRemaining=0,
                )
            )
        elif avg_attractiveness < _get(contract, "requiredAttractiveness", 0):
            penalty = round(_get(contract, "rewardFunds", 0) * 0.5)
            contract_earnings -= penalty
            reputation = max(0, reputation - 3)
            new_logs.append(
                f"VIP-контракт В«{_get(contract, 'title')}В» ПРОВАЛЕН: назначенные оперативники "
                f"(привлекательность {avg_attractiveness}) не достигли требуемой "
                f"{_get(contract, 'requiredAttractiveness')}. Штраф: -{format_money(penalty)}, репутация -3."
            )
            updated_contracts.append(
                _dict_copy(
                    contract,
                    status="failed",
                    failedReason=(
                        f"Привлекательность {avg_attractiveness} ниже требуемой "
                        f"{_get(contract, 'requiredAttractiveness')}"
                    ),
                    weeksRemaining=0,
                )
            )
        else:
            quality_bonus = min(
                50,
                max(
                    0,
                    (avg_attractiveness - _get(contract, "requiredAttractiveness", 0)) * 0.02
                    + (avg_skill - 50) * 0.01,
                ),
            )
            quality_multiplier = 1 + quality_bonus
            final_reward = round(_get(contract, "rewardFunds", 0) * quality_multiplier)
            final_reputation = round(_get(contract, "rewardReputation", 0) * quality_multiplier)
            contract_earnings += final_reward
            reputation = min(100, reputation + final_reputation)
            new_logs.append(
                f"VIP-контракт В«{_get(contract, 'title')}В» от {_get(contract, 'clientName')} выполнен! "
                f"Оперативников: {len(assigned)} (средняя привлекательность {avg_attractiveness}, "
                f"средний навык {avg_skill}). Награда: {format_money(final_reward)} "
                f"(+{final_reputation} реп.)."
            )
            updated_contracts.append(_dict_copy(contract, status="completed", weeksRemaining=0))

    # Spawn new contracts periodically (30% chance each week, max 5 active)
    if roll_chance(0.3, random) and sum(1 for c in updated_contracts if _get(c, "status") == "active") < 5:
        new_contract = generate_contract(None, random)
        updated_contracts.append(new_contract)
        new_logs.append(
            f"Предложен новый VIP-контракт: В«{_get(new_contract, 'title')}В» от "
            f"{_get(new_contract, 'clientName')}. Срок: {_get(new_contract, 'durationWeeks')} нед. "
            f"Награда: {format_money(_get(new_contract, 'rewardFunds', 0))}."
        )

    # --- Slave-buyer contracts ---------------------------------------------
    updated_slave_contracts: list[Any] = []
    for contract in game_state.get("slaveContracts") or []:
        if _get(contract, "status") != "active":
            updated_slave_contracts.append(contract)
            continue
        remaining = int(_get(contract, "weeksRemaining", 0)) - 1
        if remaining <= 0:
            # Offer expired before it was fulfilled.
            updated_slave_contracts.append(_dict_copy(contract, weeksRemaining=0, status="failed"))
            new_logs.append(
                f"Контракт на пленных В«{_get(contract, 'title')}В» от {_get(contract, 'buyerName')} "
                f"истёк неисполненным ({_get(contract, 'quantityDelivered', 0)}/"
                f"{_get(contract, 'quantityWanted', 0)} чел. поставлено)."
            )
        else:
            updated_slave_contracts.append(_dict_copy(contract, weeksRemaining=remaining))

    # New slave buyers approach each week (50% chance, open market only). Order
    # counts are gated by standing, and a buyer locked out by a scandal is silent.
    standings = game_state.get("buyerStandings") or {}
    market_effects = mimp.marketImprovementEffects(game_state.get("marketImprovements"))

    def try_spawn_slave_offer(channel: str) -> None:
        buyer_type = "Private Estate"
        standing_record = slave.getStanding(standings, buyer_type)
        if slave.isBuyerLocked(standing_record, next_week_number):
            new_logs.append(
                f"Покупатель пленных {buyer_type} избегает вашего синдиката на этой неделе "
                "(недавний скандал)."
            )
            return
        active_for_channel = sum(
            1
            for c in updated_slave_contracts
            if _get(c, "status") == "active" and _get(c, "channel") == channel
        )
        allowed = slave.maxOrdersForStanding(_get(standing_record, "reputation", 0))
        if active_for_channel >= allowed:
            return
        offer = slave.generateSlaveContract(
            channel, _get(standing_record, "reputation", 0), market_effects, None, random
        )
        updated_slave_contracts.append(offer)
        tier = _get(offer, "demandTier")
        badge = " [ВЫСОКИЙ СПРОС]" if tier == "high" else " [НИЗКИЙ СПРОС]" if tier == "low" else ""
        new_logs.append(
            f"Новый покупатель пленных{badge} на глобальном рынке: {_get(offer, 'buyerName')} "
            f"ищет {_get(offer, 'quantityWanted')} пленных по "
            f"{format_money(_get(offer, 'pricePerHead', 0))} за голову."
        )

    if roll_chance(0.5, random):
        try_spawn_slave_offer("market")

    # Standing slave-supply offers won by heavy caravan traffic to one region.
    updated_supply_contracts: list[Any] = []
    completed_supply_rewards: list[Any] = []
    for contract in game_state.get("tradeSupplyContracts") or []:
        if _get(contract, "status") != "active":
            continue
        weeks_remaining = int(_get(contract, "weeksRemaining", 0)) - 1
        if weeks_remaining <= 0:
            total_purchased = int(_get(contract, "totalPurchased", 0) or 0)
            new_logs.append(
                f"Поставка рабов из региона {_get(contract, 'regionName')} закрыта: за срок выкуплено "
                f"{total_purchased} чел. на сумму {format_money(_get(contract, 'totalSpent', 0) or 0)}."
            )
            # Reward: elite (legendary) slaves for a completed supply contract.
            if total_purchased > 0:
                elite_count = max(
                    1,
                    math.floor(total_purchased / 10) + (1 if _get(contract, "quality") == "legendary" else 0),
                )
                for _ in range(elite_count):
                    elite = generate_slave_character(
                        slave.SlaveCharacterParams(
                            regionId=_get(contract, "regionId"),
                            quality="legendary",
                            origin=f"supply_contract_completion:{_get(contract, 'regionId')}",
                        ),
                        random,
                    )
                    completed_supply_rewards.append(
                        _character_copy(elite, acquiredWeek=next_week_number, assignedVenue="unassigned")
                    )
                new_logs.append(
                    f"Награда за выполнение контракта: {elite_count} элитных рабын(ы) из региона "
                    f"{_get(contract, 'regionName')} прибыли в дом удовольствия!"
                )
            continue
        updated_supply_contracts.append(
            _dict_copy(contract, weeksRemaining=weeks_remaining, purchasedThisWeek=0)
        )

    # A week where 5-15 caravans arrived in the same region opens a supply offer.
    for flow in slave.detectCaravanSupplyTriggers(updated_caravans):
        if any(_get(c, "regionId") == _get(flow, "regionId") for c in updated_supply_contracts):
            continue
        offer = slave.generateTradeSupplyContract(
            flow, next_week_number, len(updated_supply_contracts), market_effects
        )
        updated_supply_contracts.append(offer)
        new_logs.append(
            f"ПОСТАВКА ИЗ РЕГИОНА: {_get(flow, 'regionName')} принял {_get(flow, 'caravansDelivered')} "
            f"караванов за неделю и открыл выкуп рабов на глобальном рынке вЂ” до "
            f"{_get(offer, 'weeklyQuantity')} чел./нед. в течение {_get(offer, 'termWeeks')} нед. по "
            f"{format_money(_get(offer, 'pricePerHead', 0))} за голову."
        )

    # Preserve reserved buy-side lots for one weekly refresh, then clear them.
    # Automatic captive-lot generation is disabled to prevent sales of prisoners.
    reserved_lot_ids = set(game_state.get("reservedCaptiveLotIds") or [])
    updated_lots = [
        lot for lot in (game_state.get("captiveLots") or []) if _get(lot, "id") in reserved_lot_ids
    ]

    # --- Beauty salon scheduled treatments ---------------------------------
    salon_treatment_revenue = 0.0
    supplies_used = 0
    updated_treatments: list[Any] = []
    exhaustion_level = int(_get(game_state.get("exhaustionUpgrades") or {}, "beauty_salon", 0) or 0)
    supply_discount = SUPPLY_DISCOUNT[exhaustion_level] if exhaustion_level < len(SUPPLY_DISCOUNT) else 1.0
    salon = _as_dict(game_state.get("beautySalon") or {})
    manager_trait_id = _get(salon, "managerTraitId")
    manager_trait = next((t for t in MANAGER_TRAITS if t.id == manager_trait_id), None) if manager_trait_id else None
    tip_bonus = _get(manager_trait, "tipBonus", 0) or 0
    is_receivership = bool(game_state.get("isReceivership"))

    for item in _get(salon, "scheduledTreatments") or []:
        if int(_get(item, "nextRunWeek", 0)) <= next_week_number:
            if is_receivership and _get(item, "isAutomatic"):
                new_logs.append(
                    f"Внешнее управление остановило автоматические процедуры для "
                    f"{_get(item, 'characterName')}."
                )
                continue
            treatment = next((t for t in TREATMENTS if t.id == _get(item, "treatmentId")), None)
            if treatment is not None:
                salon_treatment_revenue += round(treatment.base_cost * 1.5 * (1 + tip_bonus))
                supplies_used += round(treatment.supplies_consumed * supply_discount)
                new_logs.append(
                    f"Процедура салона выполнена: {treatment.name} для {_get(item, 'characterName')}."
                )
            if _get(item, "isAutomatic"):
                updated_treatments.append(
                    _dict_copy(
                        item,
                        nextRunWeek=next_week_number + int(_get(item, "intervalWeeks", 0)),
                    )
                )
        else:
            updated_treatments.append(item)

    # --- Loyalty, exhaustion and health ------------------------------------
    updated_roster: list[Any] = []
    for character in updated_roster_venues:
        if _get(character, "pregnancy") is not None and _get(_get(character, "pregnancy"), "status") == "hospitalized":
            updated_roster.append(character)
            continue
        # In a ward for treatment: no shifts, so no wear and tear either.
        if getattr(character, "id", None) in hospital_patient_ids:
            updated_roster.append(character)
            continue
        # Resting operatives recover in the rest zone instead of tiring further.
        if getattr(character, "id", None) in resting_ids:
            updated_roster.append(character)
            continue

        venue = getattr(character, "assignedVenue", None)
        old_exhaustion_level = _get(character, "exhaustionLevel")
        off_duty = not worksVenue(venue)
        venue_bump = 8 if venue and venue != "trade" else 4
        venue_upgrade_level = (
            int(_get(game_state.get("exhaustionUpgrades") or {}, venue, 0) or 0)
            if venue in ("beauty_salon", "strip_club", "pleasure_house")
            else 0
        )
        base_bump = round(venue_bump * (1 - venue_upgrade_level * 0.15))
        if venue == "pleasure_house":
            actual_bump = hous.pleasure_house_exhaustion_bump(game_state.get("pleasureHouseUpgrades"), base_bump)
        elif venue == "strip_club":
            actual_bump = strip.strip_club_exhaustion_bump(game_state.get("stripClubUpgrades"), base_bump)
        else:
            actual_bump = base_bump
        # The CEO Office secretary absorbs part of the protagonist's weekly load.
        leadership_relief = building_effects.leadership_relief if _get(character, "role") == "Chief Executive Officer" else 0

        exact_exhaustion = float(_get(character, "exactExhaustion", 0) or 0)
        if off_duty:
            exact_ex = min(100, max(0, exact_exhaustion - (deps.off_duty_exhaustion_recovery or OFF_DUTY_EXHAUSTION_RECOVERY)))
        else:
            exact_ex = min(
                100,
                max(
                    0,
                    exact_exhaustion
                    + math.floor(random() * 10)
                    - 3
                    - leadership_relief
                    + (actual_bump if venue != "trade" else 0),
                ),
            )

        new_exhaustion_desc = "Rested"
        if exact_ex > 75:
            new_exhaustion_desc = "Burned Out"
        elif exact_ex > 50:
            new_exhaustion_desc = "Exhausted"
        elif exact_ex > 25:
            new_exhaustion_desc = "Tired"

        if old_exhaustion_level != new_exhaustion_desc:
            new_logs.append(
                f"Уровень усталости {getattr(character, 'name', '')} изменился: "
                f"{EXHAUSTION_LABELS.get(old_exhaustion_level, old_exhaustion_level)} в†’ "
                f"{EXHAUSTION_LABELS.get(new_exhaustion_desc, new_exhaustion_desc)}."
            )

        # Duty costs health too; the clinic and the rest zone give some of it back.
        old_health_level = _get(character, "healthLevel")
        exact_health = min(
            100,
            max(
                0,
                float(_get(character, "exactHealth", 0) or 0)
                - weekly_health_wear(venue, exact_ex),
            ),
        )
        new_health_level = bld.health_from_exact(exact_health)
        if new_health_level != old_health_level:
            new_logs.append(
                f"{getattr(character, 'name', '')}: здоровье {exact_health:.0f} из 100 "
                f"({HEALTH_LABELS.get(new_health_level, new_health_level)})."
            )

        loyalty_delta = 0
        if new_exhaustion_desc == "Burned Out":
            loyalty_delta -= 5
        elif new_exhaustion_desc == "Exhausted":
            loyalty_delta -= 2
        elif new_exhaustion_desc == "Rested":
            loyalty_delta += 1
        if _get(character, "skinCondition") in ("Flawless", "Clear"):
            loyalty_delta += 1
        else:
            loyalty_delta -= 1
        new_loyalty = min(100, max(10, int(_get(character, "loyalty", 0) or 0) + loyalty_delta))

        new_tan = max(0, int(_get(character, "tanningLevel", 0) or 0) - 3)
        new_skin = _get(character, "skinCondition")
        if worksVenue(venue) and venue != "trade" and random() < 0.35:
            new_skin = {
                "Flawless": "Clear",
                "Clear": "Dry",
                "Dry": "Blemished",
            }.get(new_skin, new_skin)

        updated_roster.append(
            _character_copy(
                character,
                tanningLevel=new_tan,
                skinCondition=new_skin,
                exactExhaustion=exact_ex,
                exhaustionLevel=new_exhaustion_desc,
                exactHealth=exact_health,
                healthLevel=new_health_level,
                loyalty=new_loyalty,
            )
        )

    # --- Rest zone, pregnancy, hospital, psychologist ----------------------
    # Mothers at term are admitted to a bed and delivered by the hospital itself.
    busy_character_ids = [getattr(c, "id", None) for c in roster if cops.isOnCaptureOp(c)]
    attendants = [
        employee
        for employee in (game_state.get("employees") or [])
        if getattr(employee, "id", None) in set(_get(game_state.get("restZone") or {}, "attendantIds") or [])
    ]
    rest_week = rest.advance_rest_zone_week(
        _rest_zone_state(game_state.get("restZone")),
        updated_roster,
        attendants,
        rest.RestZoneAvailability(
            hospitalPatientIds=list(hospital_patient_ids),
            busyCharacterIds=busy_character_ids,
        ),
        next_week_number,
        random,
    )
    new_logs.extend(getattr(rest_week, "logs", []) or [])

    pregnancy_week = preg.advancePregnancyWeek(
        roster,
        rest_week.roster,
        game_state.get("dependents") or [],
        next_week_number,
    )
    new_logs.extend(getattr(pregnancy_week, "logs", []) or [])

    hospital_week = hosp.advanceHospitalWeek(
        pregnancy_week.roster,
        pregnancy_week.dependents,
        _hospital_state(game_state.get("hospital")),
        hosp.HospitalTickOptions(
            week=next_week_number,
            hospitalLevel=deps.hospital_level,
            staff=_hospital_staff(deps),
            restingCharacterIds=resting_ids,
            onNotify=deps.push_hospital_notice,
            random=random,
        ),
    )

    # The psychologist reviews the roster after the ward has taken its cases.
    psychologist_week = psy.advancePsychologistWeek(
        psy.PsychologistWeekOptions(
            week=next_week_number,
            roster=hospital_week.roster,
            hospital=hospital_week.hospital,
            restZone=rest_week.state,
            psychologists=deps.hospital_psychologists_on_duty,
            staff=_hospital_staff(deps),
            busyCharacterIds=busy_character_ids,
            onNotify=deps.push_hospital_notice,
        )
    )
    resting_after_psychology = set(resting_ids) | {
        _get(placement, "characterId")
        for placement in (_get(_as_dict(psychologist_week.restZone) or {}, "placements") or [])
    }

    # Apply clinic effects only while a compatible clinician is assigned.
    clinic_roster = bld.apply_clinic_recovery(
        psychologist_week.roster, building_effects.roster_health_recovery
    )
    # The BDSM Room works the house's captives before the unrest roll.
    bdsm_training = building_effects.bdsm_training
    trained_roster = (
        [slave.applyBdsmTraining(c, bdsm_training) for c in clinic_roster]
        if bdsm_training > 0
        else clinic_roster
    )
    trained_slaves = [c for c in trained_roster if _get(c, "isSlave")]
    unrest = slave.assessSlaveUnrest(trained_slaves, trained_roster)
    guards_on_duty = sum(
        1
        for c in trained_roster
        if not _get(c, "isSlave")
        and getattr(c, "assignedVenue", None) == "trade"
        and getattr(c, "id", None) not in resting_after_psychology
    )
    bdsm_escape_reduction = building_effects.bdsm_escape_reduction * 0.01
    security_factor = max(
        0.45,
        1
        - guards_on_duty * 0.08
        - building_effects.guard_strength * 0.08
        - bdsm_escape_reduction,
    )
    escaped_ids = slave.rollSlaveEscapes(
        [c for c in trained_slaves if getattr(c, "id", None) not in resting_after_psychology],
        unrest.escapeChance,
        security_factor,
        random,
    )
    roster_after_escapes = trained_roster
    if escaped_ids:
        escaped_names = [getattr(c, "name", "") for c in trained_slaves if getattr(c, "id", None) in set(escaped_ids)]
        lost_earnings = sum(
            _get(_get(c, "pleasureStats") or {}, "totalEarnings", 0) or 0
            for c in trained_slaves
            if getattr(c, "id", None) in set(escaped_ids)
        )
        roster_after_escapes = [c for c in trained_roster if getattr(c, "id", None) not in set(escaped_ids)]
        new_logs.append(
            f"БЕСПОРЯДКИ СРЕДИ ПЛЕННЫХ: на этой неделе сбежали пленные вЂ” {len(escaped_names)} чел. "
            f"({', '.join(escaped_names)}). Потеряно за всё время {format_money(lost_earnings)} "
            "заработка, репутация снижена."
        )
    if bdsm_training > 0 and trained_slaves:
        new_logs.append(
            "БДСМ-КОМНАТА: госпожа и мастер провели неделю с рабынями дома удовольствия вЂ” "
            f"покорность +{bdsm_training}, риск побега снижен на "
            f"{building_effects.bdsm_escape_reduction} п.п."
        )

    # --- Roster after capture operations -----------------------------------
    roster_after_capture_ops: list[Any] = []
    for character in roster_after_escapes:
        if getattr(character, "id", None) in lost_squad_ids:
            continue
        cleared = cops.clearCaptureTask(character)
        if getattr(character, "id", None) in wounded_squad_ids:
            cleared = _character_copy(
                cleared,
                exactExhaustion=min(100, float(_get(cleared, "exactExhaustion", 0) or 0) + 30),
                loyalty=max(10, int(_get(cleared, "loyalty", 0) or 0) - 5),
            )
        roster_after_capture_ops.append(cleared)
    # A captured target joins the roster as one prisoner from the target region.
    # Prisoners returned by a caravan and elite supply rewards arrive unpaid too.
    for newcomer in [
        *(seized_targets),
        *(new_caravan_prisoners),
        *(completed_supply_rewards),
    ]:
        roster_after_capture_ops.append(
            _character_copy(newcomer, acquiredWeek=next_week_number, assignedVenue="unassigned")
        )

    rest_zone_upkeep = rest.rest_zone_weekly_upkeep(_rest_zone_state(game_state.get("restZone")))
    staff_slot_upkeep = emp.hiring_slot_upkeep(int(game_state.get("hiringSlots", 0) or 0))
    # Prestige (New Game+) grants a permanent revenue bonus per level.
    prestige_level = int(_get(_get(game_state.get("metaProgress"), "prestige"), "level", 0) or 0)
    prestige_multiplier = _prestige_multiplier(prestige_level)
    if prestige_multiplier > 1:
        venue_revenue = math.floor(venue_revenue * prestige_multiplier)
        caravan_earnings = math.floor(caravan_earnings * prestige_multiplier)
        capture_funds_total = math.floor(capture_funds_total * prestige_multiplier)
        contract_earnings = math.floor(contract_earnings * prestige_multiplier)
        salon_treatment_revenue = math.floor(salon_treatment_revenue * prestige_multiplier)

    net_income = (
        venue_revenue
        + caravan_earnings
        + capture_funds_total
        + contract_earnings
        + salon_treatment_revenue
        - employee_week.wages_paid
        - hospital_week.upkeep
        - rest_zone_upkeep
        - staff_slot_upkeep
        - building_effects.buildings_upkeep
    )
    current_funds += net_income

    if employee_week.wages_paid > 0:
        new_logs.append(f"Выплачена зарплата сотрудникам: {format_money(employee_week.wages_paid)}.")
    if hospital_week.upkeep > 0:
        new_logs.append(f"Содержание палат больницы: -{format_money(hospital_week.upkeep)}.")
    if rest_zone_upkeep > 0:
        new_logs.append(f"Содержание зоны отдыха: -{format_money(rest_zone_upkeep)}.")
    if staff_slot_upkeep > 0:
        new_logs.append(f"Содержание дополнительных мест в штате: -{format_money(staff_slot_upkeep)}.")
    if building_effects.buildings_upkeep > 0:
        new_logs.append(f"Содержание зданий: -{format_money(building_effects.buildings_upkeep)}.")
    new_logs.extend(getattr(employee_week, "logs", []) or [])
    if employee_week.renewed_contracts > 0:
        new_logs.append(f"Продлено контрактов по лояльности: {employee_week.renewed_contracts}.")
    if employee_week.expired_contracts > 0:
        new_logs.append(f"Расторгнуто контрактов из-за низкой морали: {employee_week.expired_contracts}.")
    if building_effects.roster_health_recovery > 0:
        new_logs.append(
            f"Клиника восстановила сотрудникам компании до {building_effects.roster_health_recovery} здоровья."
        )

    # --- Bankruptcy procedure and the loan ---------------------------------
    # A filed case charges weekly lawyer fees, may freeze loan payments
    # (moratorium) and, once its term elapses, restructures the debt.
    updated_bankruptcy_case = game_state.get("bankruptcyCase") or None
    bankruptcy_weekly_fee = 0.0
    bankruptcy_moratorium = False
    bankruptcy_resolved = False
    bankruptcy_haircut = 0.0
    bankruptcy_reputation_penalty = 0.0
    if updated_bankruptcy_case is not None and _get(updated_bankruptcy_case, "status") == "active":
        bankruptcy_result = advance_bankruptcy_week(updated_bankruptcy_case)
        updated_bankruptcy_case = bankruptcy_result.updatedCase
        bankruptcy_weekly_fee = bankruptcy_result.weeklyFee
        bankruptcy_moratorium = bankruptcy_result.loanMoratorium
        bankruptcy_resolved = bankruptcy_result.resolved
        bankruptcy_haircut = bankruptcy_result.debtHaircut
        bankruptcy_reputation_penalty = bankruptcy_result.reputationPenalty
        new_logs.extend(bankruptcy_result.logs)
        if bankruptcy_weekly_fee > 0:
            current_funds -= bankruptcy_weekly_fee

    updated_loan = game_state.get("activeLoan")
    loan_payment = 0.0
    if updated_loan is not None and bankruptcy_moratorium:
        new_logs.append(
            f"МОРАТОРИЙ: платёж по кредиту приостановлен на время процедуры банкротства. "
            f"Остаток долга: {format_money(_get(updated_loan, 'remainingPrincipal', 0))}."
        )
    elif updated_loan is not None:
        loan_payment = min(_get(updated_loan, "weeklyPayment", 0), _get(updated_loan, "remainingPrincipal", 0))
        current_funds -= loan_payment
        new_principal = max(0, _get(updated_loan, "remainingPrincipal", 0) - loan_payment)
        new_weeks_paid = int(_get(updated_loan, "weeksPaid", 0)) + 1
        if new_principal <= 0:
            repaid_amount = _get(updated_loan, "amount", 0)
            updated_loan = None
            new_logs.append(
                f"Кредит на {format_money(repaid_amount)} полностью погашен после "
                f"{new_weeks_paid} еженедельных платежей."
            )
        else:
            updated_loan = _dict_copy(
                updated_loan, remainingPrincipal=new_principal, weeksPaid=new_weeks_paid
            )
            new_logs.append(
                f"Списан платёж по кредиту {format_money(loan_payment)} (неделя {new_weeks_paid}/"
                f"{_get(updated_loan, 'termWeeks')}). Остаток долга: {format_money(new_principal)}."
            )

    # Race stable: resolve due events, charge upkeep, pay purse/bet winnings.
    race_week = races.advance_race_week(races.normalize_race_state(game_state.get("race") or {}), next_week_number, random)
    new_logs.extend(getattr(race_week, "logs", []) or [])

    is_bankrupt = bool(game_state.get("isBankrupt"))
    is_receivership = bool(game_state.get("isReceivership"))
    if current_funds < 0 and not is_bankrupt:
        is_bankrupt = True
        is_receivership = True
        updated_treatments.clear()

    # A bankruptcy case that ran its term restructures the debt and releases the
    # syndicate from bankruptcy back to the board's control.
    if bankruptcy_resolved:
        if updated_loan is not None:
            forgiven = round(_get(updated_loan, "remainingPrincipal", 0) * bankruptcy_haircut)
            restructured = _get(updated_loan, "remainingPrincipal", 0) - forgiven
            if restructured <= 0:
                new_logs.append(
                    f"Долг по кредиту полностью списан в рамках процедуры банкротства "
                    f"({format_money(_get(updated_loan, 'remainingPrincipal', 0))})."
                )
                updated_loan = None
            else:
                remaining_term = max(
                    1, int(_get(updated_loan, "termWeeks", 0)) - int(_get(updated_loan, "weeksPaid", 0))
                )
                weekly_payment = math.ceil(restructured / remaining_term)
                updated_loan = _dict_copy(
                    updated_loan,
                    remainingPrincipal=restructured,
                    weeklyPayment=weekly_payment,
                )
                new_logs.append(
                    f"ДОЛГ РЕСТРУКТУРИРОВАН: списано {format_money(forgiven)} "
                    f"({round(bankruptcy_haircut * 100)}%). Новый остаток: {format_money(restructured)}, "
                    f"платёж {format_money(weekly_payment)}/нед."
                )
        is_bankrupt = False
        is_receivership = False

    # A slave escape damages the syndicate's public standing.
    escape_reputation_penalty = min(6, len(escaped_ids) * 2) if escaped_ids else 0

    # --- Weekly finance report --------------------------------------------
    total_revenue = (
        venue_revenue
        + caravan_earnings
        + capture_funds_total
        + contract_earnings
        + salon_treatment_revenue
        + race_week.revenue
    )
    total_expenses = (
        employee_week.wages_paid
        + hospital_week.upkeep
        + rest_zone_upkeep
        + staff_slot_upkeep
        + building_effects.buildings_upkeep
        + race_week.expenses
    )
    weekly_report = make_weekly_report(
        week=next_week_number,
        revenue={
            "venue": venue_revenue,
            "caravans": caravan_earnings,
            "captureOps": capture_funds_total,
            "contracts": contract_earnings,
            "salon": salon_treatment_revenue,
            "race": race_week.revenue,
        },
        expenses={
            "wages": employee_week.wages_paid,
            "hospital": hospital_week.upkeep,
            "restZone": rest_zone_upkeep,
            "staffSlots": staff_slot_upkeep,
            "buildings": building_effects.buildings_upkeep,
            "loanPayment": loan_payment,
            "race": race_week.expenses,
        },
        netIncome=net_income,
        treasuryAfter=current_funds,
    )
    loan_clause = f" В· платёж по кредиту -{format_money(loan_payment)}" if loan_payment > 0 else ""
    new_logs.append(
        f"ОТЧЕТ ЗА НЕДЕЛЮ {next_week_number}: доходы +{format_money(total_revenue)} В· расходы "
        f"-{format_money(total_expenses)}{loan_clause} В· чистый доход {format_money(net_income)} В· "
        f"казна {format_money(current_funds)}."
    )

    # --- Meta-progress: lifetime stats, achievements, campaign goal --------
    next_reputation = min(
        100,
        max(
            0,
            reputation - escape_reputation_penalty + capture_reputation_total - bankruptcy_reputation_penalty,
        ),
    )
    previous_caravans = {getattr(c, "id", None): c for c in (game_state.get("caravans") or [])}

    def caravan_completed(caravan: Any) -> bool:
        previous = previous_caravans.get(getattr(caravan, "id", None))
        return _get(caravan, "status") == "completed" and _get(previous, "status") == "traveling"

    def caravan_lost(caravan: Any) -> bool:
        previous = previous_caravans.get(getattr(caravan, "id", None))
        return _get(caravan, "status") in ("lost", "raided") and _get(previous, "status") == "traveling"

    previous_ops = {getattr(op, "id", None): op for op in (game_state.get("captureOperations") or [])}
    stats_delta = WeeklyStatsDelta(
        caravansCompleted=sum(1 for c in updated_caravans if caravan_completed(c)),
        caravansLost=sum(1 for c in updated_caravans if caravan_lost(c)),
        raidsSurvived=sum(
            1
            for c in updated_caravans
            if caravan_completed(c) and int(_get(c, "raidsTriggered", 0) or 0) > 0
        ),
        captureOpsCompleted=sum(
            1
            for op in updated_capture_ops
            if _get(op, "status") == "completed"
            and _get(previous_ops.get(getattr(op, "id", None)), "status") == "outbound"
        ),
        slavesAcquired=max(
            0,
            sum(1 for c in roster_after_capture_ops if _get(c, "isSlave") is True)
            - sum(1 for c in roster if _get(c, "isSlave") is True),
        ),
        employeesHired=max(0, len(employee_week.employees) - len(game_state.get("employees") or [])),
        births=max(0, len(hospital_week.dependents) - len(game_state.get("dependents") or [])),
        racesWon=race_week.racesWon,
        raceBestPurse=race_week.bestPurse,
    )
    weekly_meta = apply_weekly_meta_progress(
        WeeklyMetaInput(
            week=next_week_number,
            reputation=next_reputation,
            isBankrupt=is_bankrupt,
            roster=roster_after_capture_ops,
            auxiliaryBuildings=auxiliary_buildings,
            metaProgress=_meta_progress_state(game_state.get("metaProgress")),
        ),
        funds=current_funds,
        employees=employee_week.employees,
        dependents=hospital_week.dependents,
        report=weekly_report,
        statsDelta=stats_delta,
    )
    next_snapshot = weekly_meta.snapshot
    next_meta_progress = weekly_meta.metaProgress
    new_logs.extend(weekly_meta.logs)

    script_snapshot = ScriptSnapshot(
        week=next_snapshot.week,
        funds=next_snapshot.funds,
        reputation=next_snapshot.reputation,
        activeVenues=sum(1 for building in auxiliary_buildings if _building_level(building) > 0),
        employees=len(employee_week.employees) + 1,
        dealsCompleted=(
            next_meta_progress.stats.auctionsCompleted
            + next_meta_progress.stats.caravansCompleted
            + next_meta_progress.stats.captureOpsCompleted
        ),
        isBankrupt=next_snapshot.isBankrupt,
    )
    act_milestones = getCampaignActMilestones(
        createCampaignScript(int(game_state["week"]))
        if not _get(game_state.get("campaignScript"), "actId")
        else ScriptSnapshotScript(game_state["campaignScript"]),
        script_snapshot,
    )
    if act_milestones.completedAct is not None:
        new_logs.append(
            f"Акт {act_milestones.completedAct.number} В«{act_milestones.completedAct.title}В» завершён: "
            "все цели выполнены."
        )
    if act_milestones.enteredAct is not None:
        new_logs.append(
            f"Начался акт {act_milestones.enteredAct.number} В«{act_milestones.enteredAct.title}В»."
        )
    goal_status = weekly_meta.goalStatus
    achievement_evaluation = evaluate_achievements(next_meta_progress, next_snapshot)

    # --- Market restock and demand decay ----------------------------------
    market_refresh = refresh_market_pool(
        game_state.get("marketPool") or [],
        game_state.get("reservedMarketCharacterIds") or [],
        random,
    )

    market_dynamics = mkt.decay_market_dynamics(
        game_state.get("marketDemand") or {},
        game_state.get("regionalStanding") or {},
    )

    # --- Records board and leaderboard ------------------------------------
    weekly_records = record_finished_week(
        records=deps.game_records,
        leaderboard=deps.leaderboard,
        campaignName=game_state.get("campaignName", ""),
        snapshot=next_snapshot,
        metaProgress=next_meta_progress,
        goalStatus=goal_status,
        previousGoalStatus=_get(game_state.get("metaProgress"), "goalStatus", "ongoing"),
        funds=current_funds,
        timestamp=game_state.get("savedAtLabel", ""),
    )

    # Ambushes take priority; on every fourth week preserve the existing auction.
    scheduled_event = (
        None
        if pending_raids
        else pickWeeklyEvent(_with_funds(game_state, current_funds), current_funds, random)
    )
    history = list(game_state.get("eventHistory") or [])
    if scheduled_event is not None:
        kind = "expansion" if _get(scheduled_event, "kind") is not None else (
            "auction" if _get(scheduled_event, "id") == "event_slave_auction" else "legacy"
        )
        history.append({"id": _get(scheduled_event, "id"), "week": next_week_number, "kind": kind})
    next_event_history = history[-40:]

    cooldowns = dict(game_state.get("eventCooldowns") or {})
    cooldown_weeks = _get(scheduled_event, "cooldownWeeks")
    if scheduled_event is not None and _get(scheduled_event, "kind") is not None and cooldown_weeks:
        cooldowns[_get(scheduled_event, "id")] = next_week_number + int(cooldown_weeks)

    # The achievement toast is the caller's to show: the first unlocked one.
    achievement_notify = (
        ACHIEVEMENT_BY_ID[achievement_evaluation[1][0]].title
        if achievement_evaluation[1]
        else None
    )
    ending = (
        {"type": "victory" if goal_status == "victory" else "defeat", "week": next_week_number}
        if weekly_records.ended
        else None
    )

    # --- Next state --------------------------------------------------------
    expired_ids = list(getattr(employee_week, "expiredEmployeeIds", []) or [])
    vacant = emp.get_vacant_specialties(
        _building_states(auxiliary_buildings),
        employee_week.employees,
        rest_week.state.attendantIds,
        rest.recommendedAttendantCount(rest_week.state.seats),
    )
    refreshed_candidates = emp.refresh_employee_candidates(
        list(game_state.get("employeeCandidates") or []),
        next_week_number,
        emp.EMPLOYEE_CANDIDATE_CAP,
        vacant,
        random,
    )
    next_candidates = emp.ensure_employee_candidates_for_vacancies(
        refreshed_candidates, vacant, next_week_number, emp.EMPLOYEE_CANDIDATE_CAP, random
    )

    venue_requests = generate_venue_requests(
        _venue_request_context(
            week=next_week_number,
            funds=current_funds,
            state=game_state,
            report=weekly_report,
            employees=employee_week.employees,
            buildings=auxiliary_buildings,
            roster=roster_after_capture_ops,
            rest_zone=psychologist_week.restZone,
        )
    )
    market_request = mimp.generateMarketImprovementRequest(
        mimp.MarketImprovementContext(
            week=next_week_number,
            funds=current_funds,
            marketImprovements=game_state.get("marketImprovements"),
            lastWeeklyReport=_fill_weekly_report(weekly_report),
        )
    )

    auction_house = _as_dict(game_state.get("auctionHouse") or {})
    auction_house["pendingLots"] = [
        *new_progression_lots,
        *new_goods_lots,
        *(auction_house.get("pendingLots") or []),
    ]

    salon_state = _as_dict(game_state.get("beautySalon") or {})
    salon_level = int(salon_state.get("level", 0) or 0)
    salon_state.update(
        {
            "supplies": max(
                0, int(salon_state.get("supplies", 0) or 0) - supplies_used + salon_level * 20
            ),
            "scheduledTreatments": updated_treatments,
            "totalRevenue": (salon_state.get("totalRevenue", 0) or 0) + salon_treatment_revenue,
        }
    )

    next_state: dict[str, Any] = {
        **game_state,
        "week": next_week_number,
        "funds": current_funds,
        "isBankrupt": is_bankrupt,
        "isReceivership": is_receivership,
        "bankruptcyCase": updated_bankruptcy_case,
        "activeLoan": updated_loan,
        "lastWeeklyReport": _asdict(weekly_report),
        "weeklyReports": [*(game_state.get("weeklyReports") or []), _asdict(weekly_report)][-104:],
        "metaProgress": _meta_progress_dict(next_meta_progress),
        "reputation": next_reputation,
        "roster": roster_after_capture_ops,
        "dependents": hospital_week.dependents,
        "auctionHouse": auction_house,
        "employees": employee_week.employees,
        "auxiliaryBuildings": [
            _building_with_cleared_assignments(building, expired_ids) for building in auxiliary_buildings
        ],
        "employeeCandidates": next_candidates,
        # Keep reserved candidates for one weekly refresh, then reset the list.
        "marketPool": market_refresh,
        "reservedMarketCharacterIds": [],
        "marketDemand": market_dynamics.nextDemand,
        "regionalStanding": market_dynamics.nextStanding,
        "caravans": [
            caravan
            for caravan in updated_caravans
            if _get(caravan, "status") == "traveling"
            or _get(caravan, "endWeek") is None
            or next_week_number - _get(caravan, "endWeek") < 3
        ],
        # Keep a short history of finished operations so the player can read it.
        "captureOperations": updated_capture_ops[-6:],
        "hospital": psychologist_week.hospital,
        "restZone": {
            **_as_dict(psychologist_week.restZone),
            "attendantIds": [
                id_
                for id_ in (_as_dict(psychologist_week.restZone).get("attendantIds") or [])
                if id_ not in expired_ids
            ],
        },
        "contracts": [c for c in updated_contracts if _get(c, "status") == "active"],
        "slaveContracts": [c for c in updated_slave_contracts if _get(c, "status") == "active"],
        "tradeSupplyContracts": [c for c in updated_supply_contracts if _get(c, "status") == "active"],
        "captiveLots": updated_lots,
        "reservedCaptiveLotIds": [],
        "beautySalon": salon_state,
        "eventHistory": next_event_history,
        "eventCooldowns": cooldowns,
        "log": [*new_logs, *(game_state.get("log") or [])][:50],
        # Campaign script follows the week: crossing week 30/60/85 moves the run
        # into the next act, and the log records the transition.
        "campaignScript": _script_as_dict(
            advanceCampaignScript(
                createCampaignScript(int(game_state["week"]))
                if not _get(game_state.get("campaignScript"), "actId")
                else ScriptSnapshotScript(game_state["campaignScript"]),
                next_week_number,
            )
        ),
        "race": race_week.state,
        "venueRequests": venue_requests,
        "marketImprovements": game_state.get("marketImprovements"),
        "marketRequest": market_request,
    }
    if career is not None:
        next_state["shooterCareer"] = career

    loan_clause = f" вЂ” Кредит: -{format_money(loan_payment)}" if loan_payment > 0 else ""
    return WeeklyAdvance(
        next_state=next_state,
        logs=new_logs,
        notify=(
            f"Наступила неделя {next_week_number}. Чистый доход: "
            f"{format_money(net_income)}{loan_clause}"
        ),
        achievement_notify=achievement_notify,
        ending=ending,
        game_records=weekly_records.records,
        leaderboard=weekly_records.leaderboard,
        campaign_ended=weekly_records.ended,
        scheduled_event=scheduled_event,
        pending_raids=pending_raids,
        week_number=next_week_number,
        net_income=net_income,
        loan_payment=loan_payment,
    )

# --------------------------------------------------------------------------- #
# Small helpers used by the week
# --------------------------------------------------------------------------- #
def _cache_list(value: Any) -> list[Any]:
    return list(value or []) if not callable(getattr(value, "cache_info", None)) else list(value())


def _prestige_multiplier(level: int) -> float:
    from emporium_core.engines.meta_progress import prestige_revenue_multiplier

    return prestige_revenue_multiplier(level)


def _raid_tuning(building_effects: Any) -> Any:
    """``RaidDeterrence`` built from the week's building effects."""
    from emporium_core.engines.caravan_raids import RaidDeterrence

    return RaidDeterrence(
        riskReduction=building_effects.raid_risk_reduction,
        victoryBonus=building_effects.raid_victory_bonus,
    )


def _dict_copy(value: Any, **changes: Any) -> Any:
    """Immutable-ish update for dict-like contracts and lots."""
    from dataclasses import replace

    if isinstance(value, dict):
        return {**value, **changes}
    if hasattr(value, "__dataclass_fields__"):
        valid = set(value.__dataclass_fields__)
        return replace(value, **{k: v for k, v in changes.items() if k in valid})
    return value


def _caravan_copy(caravan: Any, **changes: Any) -> Any:
    return _dict_copy(caravan, **changes)


def _operation_copy(operation: Any, **changes: Any) -> Any:
    return _dict_copy(operation, **changes)


def _building_with_cleared_assignments(building: Any, expired_ids: list[str]) -> Any:
    """Free the posts of employees whose contract expired this week."""
    if not expired_ids:
        return building
    assigned = list(getattr(building, "assigned_employee_ids", []) or [])
    cleared = [None if employee_id in expired_ids else employee_id for employee_id in assigned]
    return _dict_copy(building, assignedEmployeeIds=cleared)


def _rest_zone_state(value: Any) -> Any:
    """The save keeps the rest zone as a dict; the engines read ``RestZoneState``."""
    from emporium_core.engines.rest_zone import RestZoneState, create_rest_zone_state

    if value is None:
        return create_rest_zone_state()
    if isinstance(value, RestZoneState):
        return value
    return _fill_dataclass(RestZoneState, value)


def _fill_dataclass(cls: Any, value: Any) -> Any:
    """``cls(**value)`` over the fields the dataclass declares (nested lists kept)."""
    import dataclasses as dc

    if isinstance(value, cls) or not isinstance(value, dict):
        return value
    allowed = {field.name for field in dc.fields(cls)}
    try:
        return cls(**{key: item for key, item in value.items() if key in allowed})
    except TypeError:
        return value


def make_venue_request_context(
    *,
    week: int,
    funds: float,
    state: dict[str, Any],
    report: Any,
    employees: list[Any],
    buildings: list[Any],
    roster: list[Any],
    rest_zone: Any,
) -> Any:
    """Public wrapper for the administrator context (used by ``advance_campaign_week``)."""
    return _venue_request_context(
        week=week,
        funds=funds,
        state=state,
        report=report,
        employees=employees,
        buildings=buildings,
        roster=roster,
        rest_zone=rest_zone,
    )


def _venue_request_context(**values: Any) -> Any:
    from emporium_core.engines.administrator import VenueRequestContext

    state = values.pop("state")
    context = VenueRequestContext(
        week=values["week"],
        funds=values["funds"],
        venueCapacity=_venue_capacity(state),
        lastWeeklyReport=_fill_weekly_report(values["report"]),
        pleasureHouseUpgrades=state.get("pleasureHouseUpgrades") or {},
        stripClubUpgrades=state.get("stripClubUpgrades") or {},
        beautySalon=_salon_state(state.get("beautySalon")),
        employees=list(values["employees"]),
        auxiliaryBuildings=_building_states(values["buildings"]),
        roster=values["roster"],
        restZone=_rest_zone_state(values["rest_zone"]),
    )
    return context


def _fill_weekly_report(report: Any) -> Any:
    """The administrator reads ``report.revenue.venue`` and ``report.expenses.wages``.

    The canonical ``WeeklyFinanceReport`` stores both as plain dicts, so the report
    handed to the administrator gets lightweight attribute views (the TS side reads
    ``report.revenue.venue`` the same way).
    """
    from emporium_core.game_types import WeeklyFinanceReport
    from emporium_core.project.bags import bag

    if report is None:
        return None
    if isinstance(report, WeeklyFinanceReport):
        return WeeklyFinanceReport(
            week=report.week,
            revenue=bag(report.revenue),
            expenses=bag(report.expenses),
            netIncome=report.netIncome,
            treasuryAfter=report.treasuryAfter,
        )
    if not isinstance(report, dict):
        return report
    return WeeklyFinanceReport(
        week=int(report.get("week", 1)),
        revenue=bag(report.get("revenue") or {}),
        expenses=bag(report.get("expenses") or {}),
        netIncome=float(report.get("netIncome") or 0.0),
        treasuryAfter=float(report.get("treasuryAfter") or 0.0),
    )


class _Bag(dict):
    """Deprecated shim: use ``emporium_core.project.bags.Bag``."""

    def __getattr__(self, name: str) -> float:
        return self.get(name, 0.0)


def _venue_capacity(state: dict[str, Any]) -> Any:
    """The save stores capacity per venue; a fresh campaign does not have it yet."""
    from emporium_core.engines import game as game_engine

    stored = state.get("venueCapacity")
    if stored is not None:
        return stored
    create = getattr(game_engine, "create_default_venue_capacity", None) or getattr(
        game_engine, "createDefaultVenueCapacity", None
    )
    return create() if create is not None else {}


def make_weekly_report(
    week: int,
    revenue: dict[str, float],
    expenses: dict[str, float],
    netIncome: float,
    treasuryAfter: float,
) -> Any:
    """``WeeklyFinanceReport`` as a dataclass (the save normalises it back to a dict)."""
    from emporium_core.game_types import WeeklyFinanceReport

    return WeeklyFinanceReport(
        week=week,
        revenue=revenue,
        expenses=expenses,
        netIncome=netIncome,
        treasuryAfter=treasuryAfter,
    )


def _worksVenue(venue: Any) -> bool:
    from emporium_core.project.roster_sort import works_venue

    return works_venue(venue)


def worksVenue(venue: Any) -> bool:
    """Venues that actually take shifts (``TRADE_VENUES`` in ``rosterSort.ts``)."""
    return _worksVenue(venue)


def _evaluateAchievements(meta: Any, snapshot: Any) -> Any:
    from emporium_core.engines.meta_progress import evaluate_achievements

    return evaluate_achievements(meta, snapshot)


def evaluateAchievements(meta: Any, snapshot: Any) -> Any:
    return _evaluateAchievements(meta, snapshot)





# --------------------------------------------------------------------------- #
# Deferred expansion effects on the dict-shaped campaign state
# --------------------------------------------------------------------------- #
_MAX_DEFERRED_EFFECTS = 12


def _apply_deferred_expansion_effects(state: dict[str, Any]) -> dict[str, Any]:
    """Port of ``applyDeferredExpansionEffects`` for the campaign dict.

    Due effects are applied through the engine's own effect handler, so the
    arithmetic stays in one place; the state itself keeps the camelCase keys the
    save uses.
    """
    week = int(state["week"])
    due = [effect for effect in (state.get("deferredEventEffects") or []) if _get(effect, "triggerWeek", 0) <= week]
    pending = [
        effect for effect in (state.get("deferredEventEffects") or []) if _get(effect, "triggerWeek", 0) > week
    ]
    next_state = {**state, "deferredEventEffects": pending[-_MAX_DEFERRED_EFFECTS:]}
    if not due:
        return next_state

    engine_state = xev.ExpansionEffectsState(
        week=week,
        funds=float(state.get("funds", 0) or 0),
        reputation=float(state.get("reputation", 0) or 0),
        log=list(state.get("log") or []),
        employees=list(state.get("employees") or []),
        auxiliary_buildings=list(state.get("auxiliaryBuildings") or []),
        seen_expansion_event_ids=list(state.get("seenExpansionEventIds") or []),
        event_cooldowns=state.get("eventCooldowns") or {},
        deferred_event_effects=due,
    )
    applied = xev.apply_deferred_expansion_effects(engine_state)
    next_state.update(
        {
            "funds": applied.funds,
            "reputation": applied.reputation,
            "employees": applied.employees,
            "auxiliaryBuildings": applied.auxiliary_buildings,
            "log": applied.log,
        }
    )
    return next_state


# --------------------------------------------------------------------------- #
# Buildings: the save keeps plain dicts, the engines want AuxiliaryBuildingState
# --------------------------------------------------------------------------- #
def _building_level(building: Any) -> int:
    return int(_get(building, "level", 0) or 0)


def _building_states(buildings: list[Any]) -> list[Any]:
    """Adapt save-shaped building dicts to ``AuxiliaryBuildingState``."""
    from emporium_core.engines.buildings import AuxiliaryBuildingState

    states: list[Any] = []
    for building in buildings:
        if isinstance(building, AuxiliaryBuildingState):
            states.append(building)
            continue
        assigned = _get(building, "assignedEmployeeIds") or _get(building, "assigned_employee_ids") or []
        states.append(
            AuxiliaryBuildingState(
                id=_get(building, "id"),
                level=_building_level(building),
                assigned_employee_ids=[employee_id for employee_id in assigned if employee_id],
                upgrade_weeks_remaining=_get(building, "upgradeWeeksRemaining", _get(building, "upgrade_weeks_remaining")),
                upgrade_target_level=_get(building, "upgradeTargetLevel", _get(building, "upgrade_target_level")),
            )
        )
    return states


def _building_to_dict(building: Any) -> dict[str, Any]:
    from dataclasses import asdict

    if isinstance(building, dict):
        return dict(building)
    return asdict(building)


def _building_with_cleared_assignments(building: Any, expired_ids: list[str]) -> Any:
    """Free the posts of employees whose contract expired this week."""
    if not expired_ids:
        return building
    if isinstance(building, dict):
        assigned = list(building.get("assignedEmployeeIds") or building.get("assigned_employee_ids") or [])
        return {
            **building,
            "assignedEmployeeIds": [None if employee_id in expired_ids else employee_id for employee_id in assigned],
        }
    from dataclasses import replace

    return replace(
        building,
        assigned_employee_ids=[
            None if employee_id in expired_ids else employee_id
            for employee_id in (building.assigned_employee_ids or [])
        ],
    )


def _rest_zone_state(zone: Any) -> Any:
    """Adapt the save-shaped rest zone dict to ``RestZoneState``."""
    from emporium_core.engines.rest_zone import RestPlacement, RestZoneState

    if isinstance(zone, RestZoneState):
        return zone
    zone = zone or {}
    placements = [
        placement if isinstance(placement, RestPlacement) else RestPlacement(**_placement_values(placement))
        for placement in (zone.get("placements") or [])
    ]
    return RestZoneState(
        seats=int(zone.get("seats", 0) or 0),
        attendantIds=list(zone.get("attendantIds") or []),
        placements=placements,
        totalWeeksHosted=int(zone.get("totalWeeksHosted", 0) or 0),
        totalSpent=float(zone.get("totalSpent", 0) or 0),
    )


def _placement_values(placement: Any) -> dict[str, Any]:
    from dataclasses import fields

    from emporium_core.engines.rest_zone import RestPlacement

    return {f.name: _get(placement, f.name) for f in fields(RestPlacement) if _get(placement, f.name) is not None}


def _hospital_state(state: Any) -> Any:
    """Adapt the save-shaped hospital dict to ``HospitalState``."""
    from emporium_core.engines.hospital import HospitalState

    if isinstance(state, HospitalState):
        return state
    state = state or {}
    return HospitalState(
        wardCounts=dict(state.get("wardCounts") or {}),
        equipment=dict(state.get("equipment") or {}),
        patients=list(state.get("patients") or []),
        ledger=list(state.get("ledger") or []),
    )


def _meta_progress_state(meta: Any) -> Any:
    """Adapt the save-shaped meta-progress dict to ``MetaProgressState``."""
    from dataclasses import fields as dc_fields, is_dataclass

    from emporium_core.engines.meta_progress import (
        MetaProgressState,
        create_initial_meta_progress,
    )

    if isinstance(meta, MetaProgressState):
        return meta
    base = create_initial_meta_progress()
    if not meta:
        return base
    stats_values = {f.name: _get(meta.get("stats"), f.name, getattr(base.stats, f.name)) for f in dc_fields(base.stats) if is_dataclass(base.stats)}
    prestige_values = {
        f.name: _get(meta.get("prestige"), f.name, getattr(base.prestige, f.name)) for f in dc_fields(base.prestige)
    }
    return MetaProgressState(
        achievements=dict(meta.get("achievements") or {}),
        stats=type(base.stats)(**stats_values),
        prestige=type(base.prestige)(**prestige_values),
        goalStatus=meta.get("goalStatus", base.goalStatus),
        endingWeek=meta.get("endingWeek", base.endingWeek),
    )


def _meta_progress_dict(meta: Any) -> dict[str, Any]:
    """Back to the save shape (``save_state`` normalises it again on load)."""
    from dataclasses import asdict

    return asdict(meta) if hasattr(meta, "__dataclass_fields__") else dict(meta or {})


def ScriptSnapshotScript(raw: Any) -> Any:  # noqa: N802 - port name
    """Adapt a save-shaped ``campaignScript`` dict to ``CampaignScriptState``."""
    from emporium_core.campaign.campaign_script import CampaignScriptState

    if isinstance(raw, CampaignScriptState):
        return raw
    return CampaignScriptState(
        actId=_get(raw, "actId"),
        enteredWeek=int(_get(raw, "enteredWeek", 1) or 1),
    )


def _script_as_dict(script: Any) -> dict[str, Any]:
    from dataclasses import asdict

    return asdict(script) if hasattr(script, "__dataclass_fields__") else dict(script or {})


def _campaign_script_state(raw: Any, week: int) -> Any:
    from emporium_core.campaign.campaign_script import createCampaignScript

    if not _get(raw, "actId"):
        return createCampaignScript(week)
    return ScriptSnapshotScript(raw)


def _salon_state(salon: Any) -> Any:
    """Adapt the save-shaped ``beautySalon`` dict to ``BeautySalonState``."""
    from emporium_core.engines.beauty_salon import BeautySalonState

    if isinstance(salon, BeautySalonState):
        return salon
    salon = salon or {}
    known = set(BeautySalonState.__dataclass_fields__)
    return BeautySalonState(**{key: value for key, value in salon.items() if key in known})
