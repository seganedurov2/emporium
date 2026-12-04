"""Tests for caravan raids engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import caravan_raids as cr
from emporium_core.game_types import Caravan


def _caravan(**kw: object) -> Caravan:
    base = dict(
        id="car1", name="Караван", originRegion="03_western_europe",
        destRegion="Восточная Европа и Балканы", leaderName="Вождь",
        investment=1000.0, potentialProfit=5000.0, weeksTotal=3, weeksRemaining=2,
        status="traveling",
    )
    base.update(kw)
    return Caravan(**base)  # type: ignore[arg-type]


def test_region_mapping() -> None:
    assert cr.regionNameToId("Южная Америка") == "02_south_america"
    assert cr.regionNameToId("不存在") is None
    assert cr.dangerForRegion("Центральная Африка") == 1.0
    assert cr.dangerForRegion("unknown") == 0.4


def test_raid_chance_clamped() -> None:
    lo = cr.raidChanceForRoute("Западная Европа и Скандинавия", 55, 0, "caravan")
    hi = cr.raidChanceForRoute("Центральная Африка", 55, 0, "capture")
    assert 0.05 <= lo <= 0.85
    assert hi > lo
    assert cr.raidChanceForRoute("Западная Европа и Скандинавия", 55, 100, "caravan") == 0.05


def test_insurance() -> None:
    assert cr.insurancePremium("none", 1000) == 0
    assert cr.insurancePremium("standard", 1000) == 80
    assert cr.insurancePayout("none", 1000) == 0
    assert cr.insurancePayout("full", 1000) > 0


def test_spawn_raid() -> None:
    raid = cr.trySpawnRaid(_caravan(), None, [], [], cr.RaidDeterrence(), random=lambda: 0.0)
    assert raid is not None
    assert raid.raidId == "car1"
    assert raid.missionKind == "caravan"
    assert raid.enemyType == "bandits"


def test_no_spawn_when_roll_high() -> None:
    raid = cr.trySpawnRaid(_caravan(), None, [], [], cr.RaidDeterrence(), random=lambda: 0.999)
    assert raid is None


def test_resolve_fight_win() -> None:
    raid = cr.trySpawnRaid(_caravan(destRegion="Западная Европа и Скандинавия"), None, [], [], cr.RaidDeterrence(), random=lambda: 0.0)
    assert raid is not None
    out = cr.resolveRaid(raid, "fight", random=lambda: 0.0)
    assert out.success is True
    assert out.capturedSlaves >= 1
    assert out.resultingStatus == "traveling"


def test_build_captured_slaves() -> None:
    out = cr.RaidOutcome(
        success=True, fundsDelta=0, reputationDelta=0, stakeLossFraction=0,
        leaderKilled=False, detachmentWiped=False, capturedSlaves=2,
        slaveQuality="high", resultingStatus="traveling", message="", failureMessage="",
    )
    slaves = cr.buildCapturedSlaves(out, "Восточная Европа и Балканы", random=lambda: 0.5)
    assert len(slaves) == 2
    assert all(s.isSlave for s in slaves)
    assert slaves[0].slaveOrigin == "caravan_raid"