"""Tests for the slave contracts engine (no upstream vitest; validates the port)."""

from __future__ import annotations

import random

import pytest

from emporium_core.engines import slave_contracts as sc
from emporium_core.game_types import Character
from emporium_core.rng import create_seeded_random


def _char(**kw: object) -> Character:
    base = dict(id="c1", name="Пленник", gender="women", isSlave=True, submission=50, skill=50, loyalty=50)
    base.update(kw)
    return Character(**base)  # type: ignore[arg-type]


def test_demand_tier_and_price() -> None:
    assert sc.demandTier("05_middle_east") == "high"
    assert sc.demandTier("08_central_africa") == "low"
    cheap = sc.regionalSlavePrice("08_central_africa", "low")
    rich = sc.regionalSlavePrice("05_middle_east", "low")
    assert rich > cheap


def test_slave_quality_and_requirement() -> None:
    assert sc.slaveQualityOf(_char(submission=100, skill=100)) == "legendary"
    assert sc.slaveQualityOf(_char(submission=0, skill=0)) == "low"
    assert sc.meetsQualityRequirement(_char(submission=100, skill=100), "high") is True
    assert sc.meetsQualityRequirement(_char(submission=0, skill=0), "high") is False
    assert sc.meetsQualityRequirement(_char(submission=0, skill=0), "any") is True


def test_market_value_within_tier() -> None:
    v = sc.marketValueOf(_char(submission=100, skill=100))
    assert v > 0


def test_generate_contract_seeded() -> None:
    rng = create_seeded_random(42).random
    c = sc.generateSlaveContract("market", week=3, random=rng)
    assert c.id.startswith("slavecontract_")
    assert c.quantityWanted >= 1
    assert c.pricePerHead >= 1
    assert c.status == "active"
    assert c.startWeek == 3
    assert c.deadlineWeek == 3 + c.weeksRemaining
    c2 = sc.generateSlaveContract("market", week=3, random=create_seeded_random(42).random)
    assert c2.pricePerHead == c.pricePerHead


def test_eligible_and_cap() -> None:
    contract = sc.generateSlaveContract("market", random=create_seeded_random(1).random)
    roster = [_char(id="a", submission=100, skill=100), _char(id="b", submission=0, skill=0)]
    eligible = sc.eligibleSlaves(roster, contract)
    assert all(e.isSlave for e in eligible)
    assert sc.contractOverdeliveryCap(contract) >= 1


def test_deliver_wanted_and_over() -> None:
    contract = sc.generateSlaveContract("market", random=create_seeded_random(2).random)
    contract.minQuality = "any"
    contract.quantityWanted = 2
    roster = [_char(id=f"s{i}", submission=100, skill=100) for i in range(5)]
    res = sc.deliverSlaves(contract, roster)
    assert res.contract.quantityDelivered == 2
    assert res.contract.status == "completed"
    assert len(res.deliveredIds) == 2
    over = sc.deliverSlaves(contract, roster, allowOverdelivery=True)
    assert over.overdelivery >= 0


def test_claim_kpi_once() -> None:
    contract = sc.generateSlaveContract("market", random=create_seeded_random(3).random)
    contract.quantityDelivered = contract.quantityWanted
    contract.status = "completed"
    r1 = sc.claimContractKpi(contract, contract.deadlineWeek or 1)
    assert r1.reward is not None
    assert r1.reward.deadlineMet is True
    r2 = sc.claimContractKpi(r1.contract, contract.deadlineWeek or 1)
    assert r2.reward is None


def test_detect_supply_triggers() -> None:
    caravans = [{"destRegion": "Западная Европа и Скандинавия", "status": "completed"} for _ in range(6)]
    caravans.append({"destRegion": "Центральная Африка", "status": "traveling"})
    flows = sc.detectCaravanSupplyTriggers(caravans)
    assert len(flows) == 1
    assert flows[0].regionId == "03_western_europe"
    assert flows[0].caravansDelivered == 6


def test_trade_supply_contract_and_risk() -> None:
    flow = sc.CaravanRegionFlow("03_western_europe", "Западная Европа и Скандинавия", 10)
    c = sc.generateTradeSupplyContract(flow, week=5)
    assert c.channel == "market"
    assert c.signed is False
    assert c.weeklyQuantity >= 1
    risk = sc.supplyContractRisk(c)
    assert 0 <= risk.percent <= 80
    signed = sc.signTradeSupplyContract(c, sc.SupplyRiskContext(logisticsHealth=90, securityLevel=80))
    assert signed.signed is True


def test_buy_from_supply(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(random, "random", lambda: 0.999)
    flow = sc.CaravanRegionFlow("03_western_europe", "Западная Европа и Скандинавия", 10)
    c = sc.signTradeSupplyContract(sc.generateTradeSupplyContract(flow, week=5))
    res = sc.buyFromSupplyContract(c, funds=10_000_000, week=5)
    assert res.disrupted is False
    assert len(res.bought) == res.contract.purchasedThisWeek
    assert res.cost > 0


def test_captive_lot() -> None:
    lot = sc.generateCaptiveLotOffer()
    assert lot.id.startswith("lot_")
    assert lot.quantity in (1, 2)
    assert lot.cost > 0


def test_standing() -> None:
    assert sc.standingTier(6) == "favoured"
    assert sc.standingTier(0) == "cold"
    assert sc.maxOrdersForStanding(6) == 3
    assert sc.getStanding(None, "X").reputation == 0
    m = sc.applyStandingOutcome(None, "X", completed=True, scandal=False, week=1)
    assert m["X"].reputation == 1
    m2 = sc.applyStandingOutcome(m, "X", completed=False, scandal=True, week=2)
    assert m2["X"].lockedUntilWeek == 6
    assert sc.isBuyerLocked(m2["X"], 3) is True
    decayed = sc.decayBuyerStandings(m2, week=10)
    assert decayed["X"].reputation <= m2["X"].reputation


def test_risk_percent() -> None:
    contract = sc.generateSlaveContract("black_market", random=create_seeded_random(4).random)
    base = contract.riskPercent
    reduced = sc.effectiveRiskPercent(contract, reductionPoints=5)
    assert reduced == max(0, base - 5)
    assert "база" in sc.contractRiskReason(contract)


def test_unrest_and_escapes() -> None:
    empty = sc.assessSlaveUnrest([], [])
    assert empty.unrestIndex == 0
    slaves = [_char(id="u1", loyalty=0, exhaustionLevel="Burned Out", healthLevel="Critical") for _ in range(6)]
    unrest = sc.assessSlaveUnrest(slaves, slaves)
    assert unrest.unrestIndex > 0
    assert sc.rollSlaveEscapes(slaves, escapeChance=50, random=lambda: 0.0) == [s.id for s in slaves]
    assert sc.rollSlaveEscapes(slaves, escapeChance=50, random=lambda: 1.0) == []


def test_breaking_and_training() -> None:
    c = _char(submission=10, loyalty=10)
    broken = sc.applySlaveBreaking(c)
    assert broken.submission >= 13
    trained = sc.applyBdsmTraining(c, 5)
    assert trained.submission == 15
    assert sc.applyBdsmTraining(_char(isSlave=False), 5).submission == 50


def test_lifetime_revenue() -> None:
    assert sc.lifetimeSlaveRevenue([_char(), _char()]) == 0


def test_sponsorship() -> None:
    offer = sc.generateSponsorshipOffer(arenaRank=10, weeklyMatches=3, week=1)
    assert offer.status == "offered"
    assert offer.weeklyPayout > 0
    accepted = sc.acceptSponsorship([offer], offer.id)
    assert accepted[0].status == "active"
    rejected = sc.rejectSponsorship([offer], offer.id)
    assert rejected == []
    adv = sc.advanceSponsorshipWeek(accepted, currentArenaRank=10, _week=2)
    assert adv.revenue == offer.weeklyPayout
    assert sc.shouldOfferSponsorship(10, 3, existingActive=3) is False