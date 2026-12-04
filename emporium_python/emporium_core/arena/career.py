"""Arena career — port of ``src/shooter/career.ts`` (TS).

Deterministic headless port:
- ``Date.now()``/``Math.random()`` (in ``addMatchHistory`` and the challenge
  generators) are injected as ``now_ms`` / ``random`` keyword arguments.
- ``integrateWithEmporium``/``getEmporiumBonuses`` work against a plain dict
  mirroring the TS ``ManagedCampaignState`` fields they touch; the campaign
  package will hand them the real state.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Any, Literal

from emporium_core.arena.types import (
    CareerProfile,
    CareerStats,
    Loadout,
    LoadoutPreset,
    MatchHistoryEntry,
    MatchMode,
)
from emporium_core.arena.weapons import getWeaponConfig

# ---------------------------------------------------------------- career save


@dataclass
class ShooterCareerSave:
    profile: CareerProfile
    matchHistory: list[MatchHistoryEntry] | None = None
    season: "ArenaSeasonState | None" = None
    challenges: dict[str, Any] | None = None


@dataclass
class SeasonReward:
    rankThreshold: int
    reward: dict[str, Any]


@dataclass
class ChallengeObjective:
    type: str
    params: dict[str, Any] | None = None


@dataclass
class Challenge:
    id: str
    name: str
    description: str
    type: Literal["daily", "weekly", "seasonal"]
    objective: ChallengeObjective
    progress: int
    target: int
    reward: dict[str, Any]
    expiresAt: float
    completed: bool
    claimed: bool
    currencyReward: int | None = None


@dataclass
class SeasonData:
    id: str
    name: str
    startDate: float
    endDate: float
    rank: int
    rankPoints: float
    highestRank: int
    rewards: list[SeasonReward]


@dataclass(frozen=True)
class UnlockableItem:
    id: str
    name: str
    description: str
    type: Literal["weapon", "attachment", "skin", "character", "emote", "title", "map", "mode"]
    cost: float
    currencyType: Literal["credits", "tokens", "prestige"]
    requiredRank: int | None = None
    requiredLevel: int | None = None
    prerequisites: list[str] | None = None
    category: str = ""


UNLOCKABLE_ITEMS: list[UnlockableItem] = [
    UnlockableItem("binder_ar_precision", "Precision Binding Rifle", "Long-range binding specialist", "weapon", 5000, "credits", requiredRank=5, category="rifles"),
    UnlockableItem("binder_ar_burst", "Burst Binding Rifle", "Three-round burst for controlled binding", "weapon", 4000, "credits", requiredRank=3, category="rifles"),
    UnlockableItem("binder_smg_compact", "Compact Binding SMG", "Close-quarters binding machine", "weapon", 3000, "credits", requiredRank=2, category="smgs"),
    UnlockableItem("binder_shotgun", "Binding Shotgun", "Wide-spread net launcher", "weapon", 3500, "credits", requiredRank=4, category="shotguns"),
    UnlockableItem("binder_pistol_heavy", "Heavy Binding Revolver", "High-damage cuff launcher", "weapon", 2500, "credits", requiredRank=3, category="pistols"),
    UnlockableItem("binder_pistol_machine", "Machine Binding Pistol", "Full-auto tape dispenser", "weapon", 2800, "credits", requiredRank=4, category="pistols"),
    UnlockableItem("binder_grenade_emp", "EMP Binding Grenade", "Gravity field disabler", "weapon", 1500, "credits", requiredRank=6, category="grenades"),
    UnlockableItem("binder_grenade_smoke", "Smoke Binding Grenade", "Concealment and binding", "weapon", 1200, "credits", requiredRank=4, category="grenades"),
    UnlockableItem("binder_mine_proximity", "Proximity Binding Mine", "Chain-binding trap", "weapon", 1800, "credits", requiredRank=5, category="mines"),
    UnlockableItem("binder_trap_tripwire", "Tripwire Trap", "Classic rope trap", "weapon", 1000, "credits", requiredRank=2, category="traps"),
    UnlockableItem("binder_melee_whip", "Binding Whip", "Mid-range melee binder", "weapon", 2000, "credits", requiredRank=3, category="melee"),
    UnlockableItem("binder_melee_bolas", "Bolas", "Thrown chain binder", "weapon", 2200, "credits", requiredRank=4, category="melee"),
    UnlockableItem("scope_4x", "4x Tactical Scope", "Long-range precision", "attachment", 800, "credits", requiredRank=4, prerequisites=["scope_2x"], category="scopes"),
    UnlockableItem("barrel_long", "Extended Barrel", "Increased velocity and range", "attachment", 600, "credits", requiredRank=3, category="barrels"),
    UnlockableItem("barrel_suppressed", "Suppressed Barrel", "Reduced noise signature", "attachment", 1000, "credits", requiredRank=5, category="barrels"),
    UnlockableItem("mag_drum", "Drum Magazine", "Double capacity", "attachment", 1200, "credits", requiredRank=6, category="magazines"),
    UnlockableItem("ammo_binding_enhanced", "Enhanced Binding Rounds", "Longer bind duration", "attachment", 1500, "credits", requiredRank=7, category="ammo"),
    UnlockableItem("skin_digital_camo", "Digital Camo", "Urban pattern", "skin", 500, "credits", requiredRank=2, category="weapon_skins"),
    UnlockableItem("skin_neon_pulse", "Neon Pulse", "Animated energy pattern", "skin", 2000, "tokens", requiredRank=10, category="weapon_skins"),
    UnlockableItem("skin_gold_plated", "Gold Plated", "Prestige finish", "skin", 5000, "tokens", requiredRank=20, category="weapon_skins"),
    UnlockableItem("skin_chrome", "Chrome", "Mirror finish", "skin", 3000, "tokens", requiredRank=15, category="weapon_skins"),
    UnlockableItem("character_elite_agent", "Elite Agent", "Special forces operative", "character", 10000, "credits", requiredRank=15, category="characters"),
    UnlockableItem("character_scientist", "Rogue Scientist", "Tech specialist", "character", 8000, "credits", requiredRank=10, category="characters"),
    UnlockableItem("character_celebrity", "Celebrity Contestant", "Show favorite", "character", 15000, "tokens", requiredRank=25, category="characters"),
    UnlockableItem("emote_victory_pose", "Victory Pose", "Strike a pose", "emote", 300, "credits", requiredRank=1, category="emotes"),
    UnlockableItem("emote_taunt_bind", "Bind Taunt", "You're mine", "emote", 500, "credits", requiredRank=5, category="emotes"),
    UnlockableItem("emote_dance", "Celebration Dance", "Full body dance", "emote", 800, "tokens", requiredRank=10, category="emotes"),
    UnlockableItem("title_binder_novice", "Novice Binder", "First steps", "title", 0, "credits", requiredRank=1, category="titles"),
    UnlockableItem("title_rope_master", "Rope Master", "1000 binds", "title", 0, "credits", requiredRank=10, category="titles"),
    UnlockableItem("title_arena_champion", "Arena Champion", "Season winner", "title", 0, "credits", requiredRank=30, category="titles"),
    UnlockableItem("title_inescapable", "Inescapable", "Never escaped from", "title", 0, "credits", requiredRank=50, category="titles"),
]

XP_PER_RANK: list[int] = [
    0, 1000, 2500, 5000, 9000, 14000, 20000, 27000, 35000, 44000, 54000,
    65000, 77000, 90000, 104000, 119000, 135000, 152000, 170000, 189000,
    209000, 230000, 252000, 275000, 299000, 324000, 350000, 377000, 405000,
    434000, 464000,
]


def calculateRank(xp: float) -> int:
    for i in range(len(XP_PER_RANK) - 1, -1, -1):
        if xp >= XP_PER_RANK[i]:
            return i
    return 0


def calculateXpForNextRank(rank: int) -> int:
    if rank >= len(XP_PER_RANK) - 1:
        return 0
    return XP_PER_RANK[rank + 1]


def calculateMatchRewards(
    matchData: dict[str, Any],
    currentRank: int,
) -> dict[str, float]:
    xp = 0.0
    currency = 0.0

    xp += 100  # baseXp
    currency += 50  # baseCurrency

    if matchData["result"] == "win":
        xp += 200
        currency += 150
    elif matchData["result"] == "draw":
        xp += 100
        currency += 75
    else:
        xp += 50
        currency += 25

    xp += matchData["score"] * 2
    xp += matchData["kills"] * 25
    xp += matchData["binds"] * 30
    xp += matchData["revives"] * 40
    xp += matchData["captures"] * 50

    if matchData["mvp"]:
        xp += 100
        currency += 100

    durationBonus = min(matchData["duration"] / 60, 10) * 10
    xp += durationBonus

    # `currentRank * 0.02` leaves a binary fraction tail (6 * 0.02 =
    # 0.12000000000000001), so Math.round could drift between engines — and the
    # week became non-deterministic. The integer form gives the same value with
    # no accumulated error and matches the C# port bit-for-bit.
    rankScale = 100 + currentRank * 2  # 100 = 1.00, 2 = 0.02 per rank
    xp = round((xp * rankScale) / 100)
    currency = round((currency * rankScale) / 100)

    modeMultipliers: dict[str, float] = {
        "team_deathmatch": 1.0,
        "battle_royale": 1.5,
        "capture_flag": 1.2,
        "control_points": 1.1,
        "hostage_rescue": 1.3,
        "one_vs_all": 1.4,
        "custom": 0.8,
    }

    # Mode multipliers are tenths, so they too use integer hundredths:
    # 0.1/0.2 have the same binary tail as 0.02.
    modeScale = round(modeMultipliers.get(matchData["mode"], 1) * 100)
    xp = round((xp * modeScale) / 100)
    currency = round((currency * modeScale) / 100)

    return {"xp": xp, "currency": currency}


def getWeaponRef(weapon_id: str) -> Any:
    """Test helper: resolve a weapon from the database by id."""
    return _find_weapon(weapon_id)


def _find_weapon(weapon_id: str) -> Any:
    w = getWeaponConfig(weapon_id)
    assert w is not None, weapon_id
    return w


def generateDailyChallenges(_profile: CareerProfile, now_ms: float = 0) -> list[Challenge]:
    templates = [
        ("binds", 10, 500, 200),
        ("kills", 5, 400, 150),
        ("wins", 2, 600, 300),
        ("revives", 3, 500, 250),
        ("matches", 3, 300, 100),
    ]
    return [
        Challenge(
            id=f"daily_{now_ms}_{i}",
            name=f"Daily: {t[0].capitalize()}",
            description=f"Achieve {t[1]} {t[0]} in matches today",
            type="daily",
            objective=ChallengeObjective(t[0]),
            progress=0,
            target=t[1],
            reward={"type": "xp", "value": t[2]},
            expiresAt=now_ms + 24 * 60 * 60 * 1000,
            completed=False,
            claimed=False,
            currencyReward=t[3],
        )
        for i, t in enumerate(templates)
    ]


def generateWeeklyChallenges(_profile: CareerProfile, now_ms: float = 0) -> list[Challenge]:
    templates: list[tuple[str, dict[str, Any] | None, int, int, int]] = [
        ("binds", None, 50, 2000, 1000),
        ("wins", None, 10, 2500, 1500),
        ("weapon_binds", {"weaponCategory": "binding_rifle"}, 30, 2000, 1000),
        ("mode_wins", {"mode": "battle_royale"}, 3, 3000, 2000),
        ("captures", None, 10, 2500, 1500),
    ]

    def title(name: str) -> str:
        # JS: replace('_',' ').replace(/\b\w/g, c => c.toUpperCase())
        return " ".join(word.capitalize() for word in name.split("_"))

    return [
        Challenge(
            id=f"weekly_{now_ms}_{i}",
            name=f"Weekly: {title(t[0])}",
            description=f"Achieve {t[2]} {t[0].replace('_', ' ')} this week",
            type="weekly",
            objective=ChallengeObjective(t[0], t[1]),
            progress=0,
            target=t[2],
            reward={"type": "xp", "value": t[3]},
            expiresAt=now_ms + 7 * 24 * 60 * 60 * 1000,
            completed=False,
            claimed=False,
            currencyReward=t[4],
        )
        for i, t in enumerate(templates[:3])
    ]


def createDefaultCareerProfile(playerId: str) -> CareerProfile:
    return CareerProfile(
        playerId=playerId,
        rank=1,
        xp=0,
        currency=10000,
        unlockedWeapons=[
            "binder_ar_standard", "binder_pistol_standard", "binder_grenade_standard",
            "binder_mine_standard", "binder_trap_pressure", "binder_melee_whip",
        ],
        unlockedAttachments=[],
        unlockedSkins=["skin_digital_camo"],
        unlockedMaps=["arena_classic", "maze_complex"],
        unlockedModes=["team_deathmatch", "battle_royale"],
        statistics=CareerStats(
            matchesPlayed=0,
            matchesWon=0,
            totalBinds=0,
            totalRevives=0,
            totalCaptures=0,
            favoriteWeapon="binder_ar_standard",
            favoriteMode="team_deathmatch",
            kdRatio=0,
            winRate=0,
            longestBindStreak=0,
        ),
        loadoutPresets=[
            LoadoutPreset(
                id="preset_assault",
                name="Assault",
                loadout=Loadout(
                    primary=_find_weapon("binder_ar_standard"),
                    secondary=_find_weapon("binder_pistol_standard"),
                    grenade=_find_weapon("binder_grenade_standard"),
                    mine=None,
                    trap=None,
                    melee=_find_weapon("binder_melee_whip"),
                    armor=None,
                    consumables=[],
                ),
                mode="all",
            ),
            LoadoutPreset(
                id="preset_sniper",
                name="Sniper",
                loadout=Loadout(
                    primary=_find_weapon("binder_ar_precision"),
                    secondary=_find_weapon("binder_pistol_heavy"),
                    grenade=_find_weapon("binder_grenade_emp"),
                    mine=_find_weapon("binder_mine_proximity"),
                    trap=None,
                    melee=None,
                    armor=None,
                    consumables=[],
                ),
                mode="all",
            ),
            LoadoutPreset(
                id="preset_trapper",
                name="Trapper",
                loadout=Loadout(
                    primary=_find_weapon("binder_shotgun"),
                    secondary=_find_weapon("binder_pistol_machine"),
                    grenade=_find_weapon("binder_grenade_smoke"),
                    mine=_find_weapon("binder_mine_standard"),
                    trap=_find_weapon("binder_trap_tripwire"),
                    melee=_find_weapon("binder_melee_bolas"),
                    armor=None,
                    consumables=[],
                ),
                mode="all",
            ),
        ],
        matchHistory=[],
        activeLoadoutId="preset_assault",
    )


def createShooterCareerSave(playerId: str = "player_1", now_ms: float = 0) -> ShooterCareerSave:
    profile = createDefaultCareerProfile(playerId)
    season = createSeasonState()
    return ShooterCareerSave(
        profile=profile,
        matchHistory=profile.matchHistory,
        season=season,
        challenges={
            "daily": generateDailyChallenges(profile, now_ms=now_ms),
            "weekly": generateWeeklyChallenges(profile, now_ms=now_ms),
            # No week number is known here; the tick stamps the real one.
            "issuedWeek": 0,
        },
    )


def integrateWithEmporium(
    emporiumState: dict[str, Any],
    shooterCareer: Any,
) -> dict[str, Any]:
    """TS works on ``ManagedCampaignState``; the headless core treats it as a
    dict of the fields this function touches (roster, funds, metaProgress)."""
    stats = shooterCareer.profile.statistics
    rank = shooterCareer.profile.rank

    roster: list[dict[str, Any]] = []
    for character in emporiumState.get("roster", []):
        traits = list(character.get("traits") or [])
        if rank >= 10:
            traits.append("ambitious")
        if stats.totalRevives >= 50:
            traits.append("loyal")
        if stats.totalCaptures >= 20:
            traits.append("cunning")
        traits = list(dict.fromkeys(traits))

        roster.append(
            {
                **character,
                "skill": min(100, character.get("skill", 0) + stats.totalBinds // 10),
                "loyalty": min(100, character.get("loyalty", 0) + rank // 2),
                "exactHealth": min(100, character.get("exactHealth", 0) + rank),
                "traits": traits,
            }
        )

    metaProgress = dict(emporiumState.get("metaProgress") or {})
    prestige = dict(metaProgress.get("prestige") or {})
    prestige["progressionPoints"] = (metaProgress.get("prestige", {}).get("progressionPoints") or 0) + rank
    metaProgress["prestige"] = prestige

    return {
        **emporiumState,
        "roster": roster,
        "funds": emporiumState.get("funds", 0) + shooterCareer.profile.currency,
        "metaProgress": metaProgress,
    }


def getEmporiumBonuses(emporiumState: dict[str, Any]) -> dict[str, Any]:
    bonuses: dict[str, Any] = {
        "startingCurrency": 0,
        "xpBoost": 1.0,
        "currencyBoost": 1.0,
        "unlockedContent": [],
    }

    buildings = emporiumState.get("auxiliaryBuildings", [])
    hospital = next((b for b in buildings if b.get("id") == "hospital"), None)
    if hospital is not None and hospital.get("level", 0) >= 2:
        bonuses["xpBoost"] += 0.1
        bonuses["unlockedContent"].append("advanced_medical")
    if hospital is not None and hospital.get("level", 0) >= 4:
        bonuses["currencyBoost"] += 0.15
        bonuses["unlockedContent"].append("elite_training")

    school = next((b for b in buildings if b.get("id") == "school"), None)
    if school is not None and school.get("level", 0) >= 2:
        bonuses["xpBoost"] += 0.15
        bonuses["unlockedContent"].append("tactical_training")
    if school is not None and school.get("level", 0) >= 4:
        bonuses["unlockedContent"].append("specialist_courses")

    restZone = emporiumState.get("restZone") or {}
    seats = restZone.get("seats", 0)
    if seats >= 4:
        bonuses["currencyBoost"] += 0.1
    if seats >= 8:
        bonuses["startingCurrency"] += 5000

    bdsmRoom = next((b for b in buildings if b.get("id") == "bdsm_room"), None)
    if bdsmRoom is not None and bdsmRoom.get("level", 0) >= 2:
        bonuses["unlockedContent"].append("advanced_binding")
    if bdsmRoom is not None and bdsmRoom.get("level", 0) >= 4:
        bonuses["unlockedContent"].append("master_binder")

    phUpgrades = emporiumState.get("pleasureHouseUpgrades") or {}
    if (phUpgrades.get("room_upgrades") or 0) >= 3:
        bonuses["startingCurrency"] += 10000

    scUpgrades = emporiumState.get("stripClubUpgrades") or {}
    if (scUpgrades.get("vip_zones") or 0) >= 3:
        bonuses["currencyBoost"] += 0.1

    return bonuses


def applyPrestige(career: CareerProfile) -> CareerProfile:
    newRank = career.rank + 1
    prestigeBonus = newRank * 1000

    return replace(
        career,
        rank=1,
        xp=0,
        currency=career.currency + prestigeBonus,
        statistics=replace(career.statistics, matchesPlayed=0, matchesWon=0),
    )


def canUnlockItem(profile: CareerProfile, itemId: str) -> bool:
    item = next((i for i in UNLOCKABLE_ITEMS if i.id == itemId), None)
    if item is None:
        return False
    if (
        itemId in profile.unlockedWeapons
        or itemId in profile.unlockedAttachments
        or itemId in profile.unlockedSkins
    ):
        return True
    if item.requiredRank is not None and profile.rank < item.requiredRank:
        return False
    if item.requiredLevel is not None and profile.statistics.matchesPlayed < item.requiredLevel:
        return False
    if item.prerequisites is not None and not all(
        p in profile.unlockedWeapons or p in profile.unlockedAttachments
        for p in item.prerequisites
    ):
        return False
    if profile.currency < item.cost:
        return False
    return True


def unlockItem(profile: CareerProfile, itemId: str) -> CareerProfile:
    item = next((i for i in UNLOCKABLE_ITEMS if i.id == itemId), None)
    if item is None or not canUnlockItem(profile, itemId):
        return profile

    newProfile = replace(profile, currency=profile.currency - item.cost)

    if item.type == "weapon":
        newProfile.unlockedWeapons = [*newProfile.unlockedWeapons, itemId]
    elif item.type == "attachment":
        newProfile.unlockedAttachments = [*newProfile.unlockedAttachments, itemId]
    elif item.type == "skin":
        newProfile.unlockedSkins = [*newProfile.unlockedSkins, itemId]
    elif item.type == "character":
        newProfile.unlockedMaps = [*newProfile.unlockedMaps, itemId]

    return newProfile


def addMatchHistory(
    profile: CareerProfile,
    entry: dict[str, Any],
    *,
    now_ms: float,
    random: Any,
) -> CareerProfile:
    from emporium_core.arena.weapons import _as_fn, _id_suffix

    newEntry = MatchHistoryEntry(
        matchId=f"match_{now_ms}_{_id_suffix(_as_fn(random))}",
        timestamp=now_ms,
        mode=entry["mode"],
        mapId=entry["mapId"],
        team=entry.get("team", "alpha"),
        result=entry["result"],
        score=entry["score"],
        kills=entry["kills"],
        binds=entry["binds"],
        revives=entry["revives"],
        captures=entry["captures"],
        xpEarned=entry["xpEarned"],
        currencyEarned=entry["currencyEarned"],
        mvp=entry["mvp"],
        duration=entry["duration"],
        loadoutUsed=entry["loadoutUsed"],
    )

    newProfile = replace(
        profile,
        matchHistory=[newEntry, *profile.matchHistory][:100],
    )

    stats = replace(newProfile.statistics)
    stats.matchesPlayed += 1
    if entry["result"] == "win":
        stats.matchesWon += 1
    stats.totalBinds += entry["binds"]
    stats.totalRevives += entry["revives"]
    stats.totalCaptures += entry["captures"]
    stats.winRate = stats.matchesWon / stats.matchesPlayed if stats.matchesPlayed > 0 else 0
    stats.kdRatio = (entry["kills"] + entry["binds"]) / max(1, stats.matchesPlayed) if stats.totalBinds > 0 else 0

    return replace(newProfile, statistics=stats)


def getMatchHistory(
    profile: CareerProfile,
    filters: dict[str, Any] | None = None,
) -> list[MatchHistoryEntry]:
    history = profile.matchHistory
    filters = filters or {}

    if filters.get("mode"):
        history = [m for m in history if m.mode == filters["mode"]]
    if filters.get("mapId"):
        history = [m for m in history if m.mapId == filters["mapId"]]
    if filters.get("result"):
        history = [m for m in history if m.result == filters["result"]]
    if filters.get("limit"):
        history = history[: filters["limit"]]

    return history


# ---------------------------------------------------------------------------
# 0.9.5 — arena seasons, challenge progress and match settlement.
#
# Everything below is pure: the weekly campaign tick and the match result screen
# call these, so the formulas are testable without React or localStorage.
# ---------------------------------------------------------------------------

# Weeks in one arena season. Season rewards are paid out at the end.
SEASON_LENGTH_WEEKS = 8

# Season reward ladder. Reaching the rank pays the currency once per season.
SEASON_REWARD_LADDER: list[SeasonReward] = [
    SeasonReward(1, {"type": "currency", "value": 1000}),
    SeasonReward(2, {"type": "currency", "value": 2000}),
    SeasonReward(4, {"type": "currency", "value": 5000}),
    SeasonReward(6, {"type": "title", "value": "Кандидат сезона"}),
    SeasonReward(9, {"type": "currency", "value": 12000}),
    SeasonReward(12, {"type": "title", "value": "Чемпион арены"}),
    SeasonReward(15, {"type": "currency", "value": 30000}),
]

# Season rank thresholds are tight on purpose: a season is 8 campaign weeks,
# so a ladder starting at rank 3 would be unreachable for a fresh profile.
SEASON_MAX_REACHABLE_RANK = 15


@dataclass
class MatchOutcome:
    mode: MatchMode
    mapId: str
    result: Literal["win", "loss", "draw"]
    score: float
    kills: int
    binds: int
    revives: int
    captures: int
    # Match length in seconds.
    duration: float
    mvp: bool
    loadoutUsed: str | None = None


def rewardsForOutcome(outcome: MatchOutcome, currentRank: int) -> dict[str, float]:
    return calculateMatchRewards(
        {
            "mode": outcome.mode,
            "result": outcome.result,
            "score": outcome.score,
            "kills": outcome.kills,
            "binds": outcome.binds,
            "revives": outcome.revives,
            "captures": outcome.captures,
            "duration": outcome.duration,
            "mvp": outcome.mvp,
        },
        currentRank,
    )


def rankForSeasonXp(seasonXp: float) -> int:
    return max(0, calculateRank(max(0, math.floor(seasonXp))))


@dataclass
class ArenaSeasonState:
    season: int
    seasonXp: float
    # Highest season rank reached, used to detect newly crossed rewards.
    seasonRank: int
    # Season week, 1-based; rolls over into the next season.
    week: int
    # Reward ladder indices that were already paid this season.
    paidRewards: list[int]
    # Matches finished during this season (final prizes).
    matches: int = 0
    # Matches won during this season (final prizes).
    wins: int = 0
    # Summary of the season that just ended, written on rollover and dismissed
    # by the UI. Absent while no season is being summarised.
    lastFinale: "SeasonFinale | None" = None


@dataclass(frozen=True)
class SeasonFinaleTier:
    minRank: int
    label: str
    currency: float


SEASON_FINALE_TIERS: list[SeasonFinaleTier] = [
    SeasonFinaleTier(12, "Чемпион арены", 50000),
    SeasonFinaleTier(9, "Призёр сезона", 25000),
    SeasonFinaleTier(6, "Участник финала", 10000),
    SeasonFinaleTier(3, "Начинающий боец", 4000),
    SeasonFinaleTier(0, "Новичок сезона", 1000),
]


@dataclass
class SeasonFinale:
    season: int
    rank: int
    xp: float
    matches: int
    wins: int
    tier: str
    currency: float


def createSeasonState(season: int = 1) -> ArenaSeasonState:
    return ArenaSeasonState(
        season=season, seasonXp=0, seasonRank=0, week=1,
        paidRewards=[], matches=0, wins=0, lastFinale=None,
    )


def seasonFinalePrize(rank: int) -> dict[str, Any]:
    tier = next(
        (t for t in SEASON_FINALE_TIERS if rank >= t.minRank),
        SEASON_FINALE_TIERS[-1],
    )
    return {"tier": tier.label, "currency": tier.currency}


def finishSeason(season: ArenaSeasonState) -> tuple[ArenaSeasonState, SeasonFinale]:
    """Closes a season: builds the finale summary, pays the placement prize and
    starts the next season. Pure — the caller banks ``finale.currency``."""
    prize = seasonFinalePrize(season.seasonRank)
    finale = SeasonFinale(
        season=season.season,
        rank=season.seasonRank,
        xp=season.seasonXp,
        matches=season.matches,
        wins=season.wins,
        tier=prize["tier"],
        currency=prize["currency"],
    )
    next_season = createSeasonState(season.season + 1)
    next_season.lastFinale = finale
    return next_season, finale


def acknowledgeSeasonFinale(season: ArenaSeasonState) -> ArenaSeasonState:
    """Dismisses the finale banner after the player read it."""
    return replace(season, lastFinale=None)


def advanceCareerAfterMatch(
    profile: CareerProfile,
    outcome: MatchOutcome,
    options: dict[str, Any] | None = None,
    *,
    now_ms: float = 0,
    random: Any = None,
) -> dict[str, Any]:
    """Adds match rewards to the season and settles the career profile.
    Returns the updated profile, the season, and the amounts credited."""
    options = options or {}
    xpBoost = options.get("xpBoost") or 0
    currencyBoost = options.get("currencyBoost") or 0
    xpBoost = xpBoost if xpBoost > 0 else 1
    currencyBoost = currencyBoost if currencyBoost > 0 else 1
    rankBefore = profile.rank
    base = rewardsForOutcome(outcome, rankBefore)
    xp = max(0, round(base["xp"] * xpBoost))
    currency = max(0, round(base["currency"] * currencyBoost))
    xpTotal = profile.xp + xp
    rankAfter = calculateRank(xpTotal)
    withHistory = addMatchHistory(
        replace(profile, xp=xpTotal, rank=rankAfter, currency=profile.currency + currency),
        {
            "mode": outcome.mode,
            "mapId": outcome.mapId,
            "team": "alpha",
            "result": outcome.result,
            "score": outcome.score,
            "kills": outcome.kills,
            "binds": outcome.binds,
            "revives": outcome.revives,
            "captures": outcome.captures,
            "xpEarned": xp,
            "currencyEarned": currency,
            "mvp": outcome.mvp,
            "duration": outcome.duration,
            "loadoutUsed": outcome.loadoutUsed or profile.activeLoadoutId,
        },
        now_ms=now_ms,
        random=random,
    )
    season: ArenaSeasonState = options.get("season") or createSeasonState()
    seasonXp = season.seasonXp + xp
    seasonRank = rankForSeasonXp(seasonXp)
    return {
        "profile": withHistory,
        "season": replace(
            season,
            seasonXp=seasonXp,
            seasonRank=max(season.seasonRank, seasonRank),
            matches=season.matches + 1,
            wins=season.wins + (1 if outcome.result == "win" else 0),
        ),
        "xp": xp,
        "currency": currency,
        "rankBefore": rankBefore,
        "rankAfter": rankAfter,
    }


def applyMatchToChallenges(challenges: list[Challenge], outcome: MatchOutcome) -> list[Challenge]:
    """Applies one match to every challenge it can count. Challenges already
    completed keep their progress; the returned list is a new list."""

    def progressFor(challenge: Challenge) -> int:
        objective = challenge.objective
        t = objective.type
        if t == "matches":
            return 1
        if t == "wins":
            return 1 if outcome.result == "win" else 0
        if t == "binds":
            return outcome.binds
        if t == "kills":
            return outcome.kills
        if t == "revives":
            return outcome.revives
        if t == "captures":
            return outcome.captures
        if t == "mode_wins":
            return 1 if outcome.result == "win" and (objective.params or {}).get("mode") == outcome.mode else 0
        if t == "weapon_binds":
            # The weapon category is not tracked per bind yet, so any bind
            # counts; the challenge still completes, just without the filter.
            return outcome.binds if outcome.binds > 0 else 0
        return 0

    result: list[Challenge] = []
    for challenge in challenges:
        if challenge.claimed:
            result.append(challenge)
            continue
        increment = progressFor(challenge)
        if increment <= 0:
            result.append(challenge)
            continue
        progress = min(challenge.target, challenge.progress + increment)
        result.append(replace(challenge, progress=progress, completed=progress >= challenge.target))
    return result


def claimChallengeReward(
    profile: CareerProfile,
    challenge: Challenge,
) -> dict[str, Any]:
    """Claims a completed challenge once. Returns the updated profile plus the
    XP and credits granted (the campaign banks the credits into the treasury)."""
    if not challenge.completed or challenge.claimed:
        return {"profile": profile, "xp": 0, "credits": 0}
    xp = challenge.reward.get("value", 0) if challenge.reward.get("type") == "xp" and isinstance(challenge.reward.get("value"), (int, float)) else 0
    credits = max(0, round(challenge.currencyReward or 0))
    if xp <= 0 and credits <= 0:
        return {"profile": profile, "xp": 0, "credits": 0}
    xpTotal = profile.xp + xp
    return {
        "profile": replace(
            profile,
            xp=xpTotal,
            rank=calculateRank(xpTotal),
            currency=profile.currency + credits,
        ),
        "xp": xp,
        "credits": credits,
    }


def pendingSeasonRewards(season: ArenaSeasonState) -> list[dict[str, Any]]:
    """Season rewards crossed by ``seasonRank`` that were not paid yet. Pure:
    the caller decides where the money goes."""
    return [
        {"index": index, "reward": reward}
        for index, reward in enumerate(SEASON_REWARD_LADDER)
        if reward.rankThreshold <= season.seasonRank and index not in season.paidRewards
    ]


def markSeasonRewardsPaid(season: ArenaSeasonState, indices: list[int]) -> ArenaSeasonState:
    paidRewards = sorted(set([*season.paidRewards, *indices]))
    return replace(season, paidRewards=paidRewards)


def advanceSeasonWeek(season: ArenaSeasonState) -> tuple[ArenaSeasonState, bool]:
    """Advances the season by one campaign week. Past the last week the season
    rolls over: XP, rank and paid rewards reset, the season number grows."""
    nextWeek = season.week + 1
    if nextWeek > SEASON_LENGTH_WEEKS:
        nextSeason, _finale = finishSeason(season)
        return nextSeason, True
    return replace(season, week=nextWeek), False


def seasonRewardCurrency(season: ArenaSeasonState) -> float:
    total = 0.0
    for pending in pendingSeasonRewards(season):
        reward = pending["reward"]
        value = reward.reward.get("value")
        if reward.reward.get("type") == "currency" and isinstance(value, (int, float)):
            total += value
    return total


def setActiveLoadout(profile: CareerProfile, loadoutId: str) -> CareerProfile:
    if not any(p.id == loadoutId for p in profile.loadoutPresets):
        return profile
    return replace(profile, activeLoadoutId=loadoutId)


def getActiveLoadout(profile: CareerProfile) -> LoadoutPreset | None:
    return next((p for p in profile.loadoutPresets if p.id == profile.activeLoadoutId), None)


WeaponSlot = Literal["primary", "secondary", "grenade", "mine", "trap", "melee"]

# Weapon slots of a loadout. Armor and consumables have no picker yet.
WEAPON_SLOTS: list[str] = ["primary", "secondary", "grenade", "mine", "trap", "melee"]

# Which weapon category may sit in a slot.
SLOT_CATEGORIES: dict[str, str] = {
    "primary": "binding_rifle",
    "secondary": "binding_pistol",
    "grenade": "binding_grenade",
    "mine": "binding_mine",
    "trap": "binding_trap",
    "melee": "melee_binder",
}


def loadoutWeapon(preset: LoadoutPreset, slot: str) -> Any:
    """Weapon assigned to a slot, or ``None`` when the slot is empty."""
    return getattr(preset.loadout, slot, None)


def setLoadoutWeapon(
    profile: CareerProfile,
    presetId: str,
    slot: str,
    weapon: Any,
) -> CareerProfile:
    """Puts a weapon into a slot of a preset. The weapon has to belong to the
    slot's category; anything else is ignored so a preset cannot end up with a
    rifle in the grenade slot."""
    if weapon is not None and weapon.category != SLOT_CATEGORIES[slot]:
        return profile
    if not any(p.id == presetId for p in profile.loadoutPresets):
        return profile
    return replace(
        profile,
        loadoutPresets=[
            (
                replace(
                    preset,
                    loadout=replace(preset.loadout, **{slot: weapon}),
                )
                if preset.id == presetId
                else preset
            )
            for preset in profile.loadoutPresets
        ],
    )
