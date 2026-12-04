"""Parity tests for ``emporium_core.arena.career`` (port of ``src/shooter/career.ts``)."""
from __future__ import annotations

from emporium_core.arena import career as c
from emporium_core.arena.career import MatchOutcome, createSeasonState
from emporium_core.rng import create_seeded_random


def _profile() -> c.CareerProfile:
    return c.createDefaultCareerProfile("player_1")


def _outcome(**over: object) -> MatchOutcome:
    base = dict(
        mode="team_deathmatch",
        mapId="arena_classic",
        result="win",
        score=10,
        kills=3,
        binds=2,
        revives=1,
        captures=0,
        duration=300,
        mvp=False,
    )
    base.update(over)
    return MatchOutcome(**base)  # type: ignore[arg-type]


# ---------------------------------------------------------------- ranks


def test_calculate_rank() -> None:
    assert c.calculateRank(0) == 0
    assert c.calculateRank(999) == 0
    assert c.calculateRank(1000) == 1
    assert c.calculateRank(464000) == 30
    assert c.calculateRank(10**9) == 30
    assert len(c.XP_PER_RANK) == 31


def test_calculate_xp_for_next_rank() -> None:
    assert c.calculateXpForNextRank(0) == 1000
    assert c.calculateXpForNextRank(29) == 464000
    assert c.calculateXpForNextRank(30) == 0


# ---------------------------------------------------------------- rewards


def test_calculate_match_rewards_win() -> None:
    out = c.calculateMatchRewards(
        {"mode": "team_deathmatch", "result": "win", "score": 10, "kills": 2,
         "binds": 1, "revives": 0, "captures": 0, "duration": 120, "mvp": False},
        0,
    )
    # 100 + 200 + 20 + 50 + 30 + 0 + 0 + durationBonus min(2,10)*10=20 = 420
    assert out["xp"] == 420
    assert out["currency"] == 200


def test_calculate_match_rewards_rank_scale() -> None:
    loss_rank0 = c.calculateMatchRewards(
        {"mode": "team_deathmatch", "result": "loss", "score": 0, "kills": 0,
         "binds": 0, "revives": 0, "captures": 0, "duration": 0, "mvp": False},
        0,
    )
    # 100 + 50 = 150
    assert loss_rank0["xp"] == 150 and loss_rank0["currency"] == 75

    loss_rank6 = c.calculateMatchRewards(
        {"mode": "team_deathmatch", "result": "loss", "score": 0, "kills": 0,
         "binds": 0, "revives": 0, "captures": 0, "duration": 0, "mvp": False},
        6,
    )
    # rankScale=112 -> 150*112/100 = 168
    assert loss_rank6["xp"] == 168 and loss_rank6["currency"] == 84


def test_calculate_match_rewards_mode_multiplier() -> None:
    out = c.calculateMatchRewards(
        {"mode": "battle_royale", "result": "loss", "score": 0, "kills": 0,
         "binds": 0, "revives": 0, "captures": 0, "duration": 0, "mvp": False},
        0,
    )
    # 150 * 1.5 = 225
    assert out["xp"] == 225
    out2 = c.calculateMatchRewards(
        {"mode": "custom", "result": "loss", "score": 0, "kills": 0,
         "binds": 0, "revives": 0, "captures": 0, "duration": 0, "mvp": False},
        0,
    )
    assert out2["xp"] == 120  # 150 * 0.8


# ---------------------------------------------------------------- challenges


def test_generate_daily_challenges() -> None:
    ch = c.generateDailyChallenges(_profile(), now_ms=1000)
    assert len(ch) == 5
    assert ch[0].type == "daily"
    assert ch[0].objective.type == "binds" and ch[0].target == 10
    assert ch[0].reward == {"type": "xp", "value": 500}
    assert ch[0].currencyReward == 200
    assert ch[0].expiresAt == 1000 + 24 * 60 * 60 * 1000
    assert all(not x.completed and not x.claimed for x in ch)


def test_generate_weekly_challenges() -> None:
    ch = c.generateWeeklyChallenges(_profile(), now_ms=0)
    assert len(ch) == 3  # slice(0, 3)
    assert ch[2].objective.type == "weapon_binds"
    assert ch[2].objective.params == {"weaponCategory": "binding_rifle"}
    assert ch[0].name == "Weekly: Binds"


def test_default_profile() -> None:
    p = _profile()
    assert p.rank == 1 and p.currency == 10000
    assert len(p.unlockedWeapons) == 6
    assert len(p.loadoutPresets) == 3
    assert p.activeLoadoutId == "preset_assault"
    assert p.statistics.matchesPlayed == 0


def test_apply_prestige() -> None:
    p = _profile()
    p.rank = 4
    p.xp = 9000
    p.currency = 100
    out = c.applyPrestige(p)
    assert out.rank == 1 and out.xp == 0
    assert out.currency == 100 + 5000  # newRank 5 * 1000
    assert out.statistics.matchesPlayed == 0


def test_unlock_items() -> None:
    p = _profile()
    # rank 1 < requiredRank 5 -> cannot unlock
    assert c.canUnlockItem(p, "binder_ar_precision") is False
    p.rank = 5
    assert c.canUnlockItem(p, "binder_ar_precision") is True
    p2 = c.unlockItem(p, "binder_ar_precision")
    assert p2.currency == 10000 - 5000
    assert "binder_ar_precision" in p2.unlockedWeapons
    # already unlocked -> canUnlock true even with no currency
    assert c.canUnlockItem(p2, "binder_ar_precision") is True
    # unknown item
    assert c.canUnlockItem(p, "nope") is False


def test_add_match_history_caps_at_100() -> None:
    p = _profile()
    for i in range(105):
        p = c.addMatchHistory(
            p,
            {"mode": "team_deathmatch", "mapId": "m", "team": "alpha", "result": "win",
             "score": 1, "kills": 1, "binds": 1, "revives": 0, "captures": 0,
             "xpEarned": 10, "currencyEarned": 5, "mvp": False, "duration": 60,
             "loadoutUsed": "preset_assault"},
            now_ms=i,
            random=create_seeded_random(i + 1),
        )
    assert len(p.matchHistory) == 100
    assert p.statistics.matchesPlayed == 105
    assert p.statistics.matchesWon == 105
    assert p.statistics.totalBinds == 105
    assert p.statistics.winRate == 1.0


def test_match_history_filters() -> None:
    p = _profile()
    p = c.addMatchHistory(
        p,
        {"mode": "team_deathmatch", "mapId": "m1", "team": "alpha", "result": "win",
         "score": 1, "kills": 1, "binds": 1, "revives": 0, "captures": 0,
         "xpEarned": 10, "currencyEarned": 5, "mvp": False, "duration": 60,
         "loadoutUsed": "x"},
        now_ms=1, random=create_seeded_random(1),
    )
    p = c.addMatchHistory(
        p,
        {"mode": "battle_royale", "mapId": "m2", "team": "alpha", "result": "loss",
         "score": 0, "kills": 0, "binds": 0, "revives": 0, "captures": 0,
         "xpEarned": 5, "currencyEarned": 2, "mvp": False, "duration": 60,
         "loadoutUsed": "x"},
        now_ms=2, random=create_seeded_random(2),
    )
    assert len(c.getMatchHistory(p, {"mode": "team_deathmatch"})) == 1
    assert len(c.getMatchHistory(p, {"result": "loss"})) == 1
    assert len(c.getMatchHistory(p, {"limit": 1})) == 1
    assert len(c.getMatchHistory(p)) == 2


# ---------------------------------------------------------------- seasons


def test_create_season_state() -> None:
    s = createSeasonState()
    assert s.season == 1 and s.week == 1
    assert s.seasonXp == 0 and s.seasonRank == 0
    assert s.paidRewards == [] and s.lastFinale is None


def test_season_finale_prize() -> None:
    assert c.seasonFinalePrize(12) == {"tier": "Чемпион арены", "currency": 50000}
    assert c.seasonFinalePrize(9) == {"tier": "Призёр сезона", "currency": 25000}
    assert c.seasonFinalePrize(0) == {"tier": "Новичок сезона", "currency": 1000}


def test_finish_season() -> None:
    s = createSeasonState()
    s.seasonRank = 9
    s.seasonXp = 5000
    s.matches = 10
    s.wins = 6
    next_season, finale = c.finishSeason(s)
    assert finale.season == 1 and finale.rank == 9
    assert finale.tier == "Призёр сезона" and finale.currency == 25000
    assert next_season.season == 2 and next_season.week == 1
    assert next_season.seasonXp == 0 and next_season.lastFinale == finale


def test_acknowledge_season_finale() -> None:
    s = createSeasonState()
    s2, _ = c.finishSeason(s)
    assert s2.lastFinale is not None
    s3 = c.acknowledgeSeasonFinale(s2)
    assert s3.lastFinale is None


def test_advance_career_after_match() -> None:
    p = _profile()
    season = createSeasonState()
    out = c.advanceCareerAfterMatch(
        p, _outcome(), {"season": season}, now_ms=100, random=create_seeded_random(1)
    )
    assert out["rankBefore"] == 1
    # XP after a single win match is below rank-1 threshold (1000)
    assert out["rankAfter"] == 0
    assert out["xp"] > 0 and out["currency"] > 0
    assert out["profile"].xp == out["xp"]
    assert len(out["profile"].matchHistory) == 1
    assert out["season"].matches == 1 and out["season"].wins == 1
    assert out["season"].seasonXp == out["xp"]


def test_advance_career_after_match_boosts() -> None:
    p = _profile()
    out = c.advanceCareerAfterMatch(
        p, _outcome(), {"xpBoost": 2, "currencyBoost": 2},
        now_ms=0, random=create_seeded_random(1),
    )
    out1 = c.advanceCareerAfterMatch(p, _outcome(), {}, now_ms=0, random=create_seeded_random(1))
    assert out["xp"] == out1["xp"] * 2
    assert out["currency"] == out1["currency"] * 2


def test_apply_match_to_challenges() -> None:
    ch = c.generateWeeklyChallenges(_profile(), now_ms=0)
    # binds challenge (first) target 50; outcome has 2 binds
    out = c.applyMatchToChallenges(ch, _outcome(binds=2, kills=3, revives=1, result="win"))
    assert out[0].progress == 2  # binds
    assert out[1].progress == 1  # wins
    assert not out[0].completed
    # claimed challenges untouched (TS: claimed rows return unchanged)
    ch[0].claimed = True
    out2 = c.applyMatchToChallenges(ch, _outcome(binds=100))
    assert out2[0].progress == 0 and not out2[0].completed


def test_apply_match_to_challenges_completes() -> None:
    ch = c.generateDailyChallenges(_profile(), now_ms=0)  # matches target 3
    out = ch
    for _ in range(3):
        out = c.applyMatchToChallenges(out, _outcome())
    assert out[4].progress == 3 and out[4].completed


def test_claim_challenge_reward() -> None:
    p = _profile()
    ch = c.generateDailyChallenges(p, now_ms=0)[0]
    ch.completed = True
    out = c.claimChallengeReward(p, ch)
    assert out["xp"] == 500 and out["credits"] == 200
    assert out["profile"].currency == 10200
    # TS parity: claim does not mark the challenge as claimed; a second claim
    # on the same completed row pays out again (caller is responsible for the
    # claimed flag via applyMatchToChallenges/save state).
    out2 = c.claimChallengeReward(out["profile"], ch)
    assert out2["xp"] == 500
    # incomplete challenge -> no-op
    ch2 = c.generateDailyChallenges(p, now_ms=0)[1]
    out3 = c.claimChallengeReward(p, ch2)
    assert out3["xp"] == 0 and out3["credits"] == 0


def test_season_rewards_flow() -> None:
    s = createSeasonState()
    s.seasonRank = 2
    pending = c.pendingSeasonRewards(s)
    assert [p["index"] for p in pending] == [0, 1]
    assert c.seasonRewardCurrency(s) == 3000
    s2 = c.markSeasonRewardsPaid(s, [0])
    assert s2.paidRewards == [0]
    assert [p["index"] for p in c.pendingSeasonRewards(s2)] == [1]
    # sorted dedupe
    s3 = c.markSeasonRewardsPaid(s2, [1, 0])
    assert s3.paidRewards == [0, 1]
    assert c.pendingSeasonRewards(s3) == []


def test_advance_season_week_rollover() -> None:
    s = createSeasonState()
    season, rolled = c.advanceSeasonWeek(s)
    assert rolled is False and season.week == 2
    season.week = 8
    season2, rolled2 = c.advanceSeasonWeek(season)
    assert rolled2 is True and season2.season == 2 and season2.week == 1
    assert season2.seasonXp == 0


# ---------------------------------------------------------------- loadouts


def test_loadout_helpers() -> None:
    p = _profile()
    assert c.getActiveLoadout(p).name == "Assault"
    assert c.loadoutWeapon(c.getActiveLoadout(p), "primary").id == "binder_ar_standard"
    p2 = c.setActiveLoadout(p, "preset_sniper")
    assert p2.activeLoadoutId == "preset_sniper"
    assert c.setActiveLoadout(p, "nope") is p


def test_set_loadout_weapon_category_guard() -> None:
    p = _profile()
    rifle = c.getWeaponRef("binder_ar_precision")
    # rifle into grenade slot -> ignored
    out = c.setLoadoutWeapon(p, "preset_assault", "grenade", rifle)
    assert out is p
    # correct slot -> applied
    out2 = c.setLoadoutWeapon(p, "preset_assault", "primary", rifle)
    assert c.loadoutWeapon(c.getActiveLoadout(out2), "primary").id == "binder_ar_precision"
    # unknown preset -> untouched
    out3 = c.setLoadoutWeapon(p, "nope", "primary", rifle)
    assert out3 is p
    # null clears the slot
    out4 = c.setLoadoutWeapon(p, "preset_assault", "melee", None)
    assert c.loadoutWeapon(c.getActiveLoadout(out4), "melee") is None
