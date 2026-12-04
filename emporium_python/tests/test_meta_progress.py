"""Parity tests for meta_progress — mirror of src/metaProgressEngine.test.ts."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Any

import pytest

from emporium_core.engines import meta_progress as mp
from emporium_core.game_types import WeeklyFinanceReport

BASE_SNAPSHOT = mp.CampaignSnapshot(
    week=1, funds=1000, reputation=80, isBankrupt=False,
    rosterSize=2, slaveCount=0, employeeCount=0, buildingCount=0, dependentsCount=0,
)


def _report(**over: Any) -> WeeklyFinanceReport:
    revenue: dict[str, float] = {"venue": 5000.0, "caravans": 3000.0, "captureOps": 0.0, "contracts": 2000.0, "salon": 1000.0}
    expenses: dict[str, float] = {"wages": 2000.0, "hospital": 500.0, "restZone": 300.0, "staffSlots": 100.0, "loanPayment": 0.0}
    revenue.update(over.get("revenue", {}))
    expenses.update(over.get("expenses", {}))
    return WeeklyFinanceReport(
        week=int(over.get("week", 2)),
        revenue=revenue,
        expenses=expenses,
        netIncome=float(over.get("netIncome", 7900)),
        treasuryAfter=float(over.get("treasuryAfter", 9100)),
    )


def test_starts_empty() -> None:
    meta = mp.create_initial_meta_progress()
    assert meta.achievements == {}
    assert meta.stats.totalRevenue == 0
    assert meta.prestige.level == 0
    assert meta.goalStatus == "ongoing"
    assert meta.endingWeek is None


def test_unique_achievements() -> None:
    ids = [d.id for d in mp.ACHIEVEMENTS]
    assert len(set(ids)) == len(ids)
    for aid in ("first_auction_sale", "week_100", "bankruptcy", "campaign_victory"):
        assert aid in ids


def test_accumulates_lifetime_stats() -> None:
    meta = mp.create_initial_meta_progress()
    meta = mp.apply_weekly_stats(meta, _report(), mp.WeeklyStatsDelta(
        caravansCompleted=1, raidsSurvived=1, captureOpsCompleted=1,
        slavesAcquired=2, employeesHired=1, births=1,
    ))
    assert meta.stats.totalRevenue == 11000
    assert meta.stats.totalExpenses == 2900
    assert meta.stats.totalNetIncome == 7900
    assert meta.stats.peakFunds == 9100
    assert meta.stats.peakWeek == 2
    assert meta.stats.caravansCompleted == 1
    assert meta.stats.raidsSurvived == 1
    assert meta.stats.captureOpsCompleted == 1
    assert meta.stats.slavesAcquired == 2
    assert meta.stats.employeesHired == 1
    assert meta.stats.births == 1

    meta = mp.apply_weekly_stats(meta, _report(week=3, treasuryAfter=20000))
    assert meta.stats.totalRevenue == 22000
    assert meta.stats.peakFunds == 20000
    assert meta.stats.peakWeek == 3


def test_registers_between_week_events() -> None:
    meta = mp.create_initial_meta_progress()
    meta = mp.register_auction_sale(meta, 75000)
    meta = mp.register_auction_sale(meta, 120000)
    meta = mp.register_caravan_dispatched(meta)
    meta = mp.register_building_constructed(meta)
    meta = mp.register_loan_taken(meta)
    meta = mp.register_loan_taken(meta)
    meta = mp.register_loan_repaid(meta)
    assert meta.stats.auctionsCompleted == 2
    assert meta.stats.auctionBestSale == 120000
    assert meta.stats.caravansDispatched == 1
    assert meta.stats.buildingsConstructed == 1
    assert meta.stats.loansTaken == 2
    assert meta.stats.loansRepaid == 1


def test_unlocks_week_and_fortune() -> None:
    meta = mp.create_initial_meta_progress()
    snap = _snap(week=10, funds=150000)
    newly = mp.evaluate_achievements(meta, snap)[1]
    assert "week_10" in newly
    assert "tycoon_100k" in newly
    assert "week_50" not in newly
    assert "tycoon_1m" not in newly


def _snap(**over: Any) -> mp.CampaignSnapshot:
    base: dict[str, Any] = dict(week=1, funds=1000, reputation=80, isBankrupt=False,
                 rosterSize=2, slaveCount=0, employeeCount=0, buildingCount=0, dependentsCount=0)
    base.update(over)
    return mp.CampaignSnapshot(**base)


def test_unlocks_auction_and_caravan() -> None:
    meta = mp.create_initial_meta_progress()
    meta = mp.register_auction_sale(meta, 600000)
    meta = mp.apply_weekly_stats(meta, _report(), mp.WeeklyStatsDelta(
        caravansDispatched=1, caravansCompleted=1, raidsSurvived=1))
    newly = mp.evaluate_achievements(meta, BASE_SNAPSHOT)[1]
    for aid in ("first_auction_sale", "auction_whale", "first_caravan", "raid_survivor"):
        assert aid in newly


def test_bankruptcy_achievement_sticky() -> None:
    meta = mp.create_initial_meta_progress()
    first = mp.evaluate_achievements(meta, _snap(isBankrupt=True))
    assert "bankruptcy" in first[1]
    second = mp.evaluate_achievements(replace(meta, achievements=first[0]), _snap(isBankrupt=True))
    assert "bankruptcy" not in second[1]


def test_build_snapshot() -> None:
    snap = mp.build_snapshot(mp.CampaignBuildInput(
        week=5, funds=20000, reputation=90, isBankrupt=False,
        roster=[SimpleNamespace(isSlave=True), SimpleNamespace(isSlave=False), SimpleNamespace(isSlave=True)],
        employees=[object(), object()],
        auxiliaryBuildings=[SimpleNamespace(level=0), SimpleNamespace(level=2)],
        dependents=[object()],
    ))
    assert snap.week == 5
    assert snap.slaveCount == 2
    assert snap.employeeCount == 2
    assert snap.buildingCount == 1
    assert snap.dependentsCount == 1


def test_victory_conditions() -> None:
    meta = mp.create_initial_meta_progress()
    assert mp.check_campaign_goal(_snap(week=mp.CAMPAIGN_GOAL_WEEK, funds=mp.CAMPAIGN_GOAL_FUNDS, reputation=50), meta) == "victory"
    assert mp.check_campaign_goal(_snap(week=mp.CAMPAIGN_GOAL_WEEK, funds=mp.CAMPAIGN_GOAL_FUNDS - 1, reputation=50), meta) == "ongoing"
    assert mp.check_campaign_goal(_snap(week=mp.CAMPAIGN_GOAL_WEEK - 1, funds=mp.CAMPAIGN_GOAL_FUNDS, reputation=50), meta) == "ongoing"
    assert mp.check_campaign_goal(_snap(week=mp.CAMPAIGN_GOAL_WEEK, funds=mp.CAMPAIGN_GOAL_FUNDS, reputation=49), meta) == "ongoing"


def test_defeat_sticky() -> None:
    meta = mp.create_initial_meta_progress()
    assert mp.check_campaign_goal(_snap(isBankrupt=True), meta) == "defeat"
    defeated = replace(meta, goalStatus="defeat")
    assert mp.check_campaign_goal(_snap(isBankrupt=False, funds=10_000_000), defeated) == "defeat"
    victorious = replace(meta, goalStatus="victory")
    assert mp.check_campaign_goal(_snap(isBankrupt=True), victorious) == "victory"


def test_prestige_multipliers() -> None:
    assert mp.prestige_revenue_multiplier(0) == 1
    assert mp.prestige_revenue_multiplier(1) == 1.25
    assert mp.prestige_revenue_multiplier(4) == 2
    assert mp.prestige_starting_funds(100000, 0) == 100000
    assert mp.prestige_starting_funds(100000, 2) == 200000


def test_progression_items() -> None:
    meta = mp.create_initial_meta_progress()
    assert meta.stats.progressionItemsSold == 0
    meta = mp.register_progression_sale(meta)
    assert meta.stats.progressionItemsSold == 1
    first = mp.evaluate_achievements(meta, BASE_SNAPSHOT)
    assert "first_progression" in first[1]
    assert "progression_master" not in first[1]
    for _ in range(9):
        meta = mp.register_progression_sale(meta)
    assert meta.stats.progressionItemsSold == 10
    assert "progression_master" in mp.evaluate_achievements(meta, BASE_SNAPSHOT)[1]


def test_race_wins() -> None:
    meta = mp.create_initial_meta_progress()
    meta = mp.register_race_win(meta, 4000)
    assert meta.stats.racesWon == 1
    assert meta.stats.raceEarnings == 4000
    assert meta.stats.raceBestPurse == 4000
    first = mp.evaluate_achievements(meta, BASE_SNAPSHOT)
    assert "first_race" in first[1]
    assert "derby" not in first[1]
    meta = mp.register_race_win(meta, 12000)
    assert meta.stats.racesWon == 2
    assert meta.stats.raceBestPurse == 12000
    assert "derby" in mp.evaluate_achievements(meta, BASE_SNAPSHOT)[1]


def test_folds_race_revenue() -> None:
    race = _report(week=3, revenue={"race": 7000}, expenses={"race": 2000})
    meta = mp.apply_weekly_stats(mp.create_initial_meta_progress(), race,
                                 mp.WeeklyStatsDelta(racesWon=1, raceBestPurse=12000))
    expected_rev = 5000 + 3000 + 0 + 2000 + 1000 + 7000
    assert meta.stats.totalRevenue == expected_rev
    base_exp = 2000 + 500 + 300 + 100 + 0
    assert meta.stats.totalExpenses == base_exp + 2000
    assert meta.stats.racesWon == 1
    assert meta.stats.raceBestPurse == 12000


def test_progression_revenue_multiplier() -> None:
    assert mp.progression_revenue_multiplier(0) == 1
    assert mp.progression_revenue_multiplier(4) == 1
    assert mp.progression_revenue_multiplier(5) == pytest.approx(1.1)
    assert mp.progression_revenue_multiplier(9) == pytest.approx(1.1)
    assert mp.progression_revenue_multiplier(10) == pytest.approx(1.2)
    assert mp.progression_revenue_multiplier(-3) == 1


def test_merges_records() -> None:
    records = mp.update_game_records(mp.create_empty_records(), _snap(week=42, funds=500000), "Синдикат А")
    assert records.bestWeek == 42
    assert records.peakFunds == 500000
    better = mp.update_game_records(records, _snap(week=10, funds=900000), "Синдикат Б")
    assert better.bestWeek == 42
    assert better.bestWeekCampaign == "Синдикат А"
    assert better.peakFunds == 900000
    assert better.peakFundsCampaign == "Синдикат Б"


def test_leaderboard_sort() -> None:
    defeat = mp.LeaderboardEntry("Б", "defeat", 200, 10, 10, 0, "")
    victory = mp.LeaderboardEntry("A", "victory", 100, 5, 5, 0, "")
    entries = mp.record_campaign_result([defeat], victory)
    assert entries[0].result == "victory"
    assert len(entries) == 2


def test_storage_round_trip() -> None:
    mp._STORE.clear()
    records = mp.GameRecords(77, "Тест", 12345, "Тест", 2, 1)
    mp.save_game_records(records)
    assert mp.load_game_records() == records
    entries = [mp.LeaderboardEntry("Тест", "victory", 100, 1000000, 500000, 1, "сегодня")]
    mp.save_leaderboard(entries)
    assert mp.load_leaderboard() == entries


def test_corrupt_storage() -> None:
    mp._STORE.clear()
    mp._STORE[mp.RECORDS_STORAGE_KEY] = "{not json"
    assert mp.load_game_records() == mp.create_empty_records()
    mp._STORE[mp.LEADERBOARD_STORAGE_KEY] = "[]"
    assert mp.load_leaderboard() == []