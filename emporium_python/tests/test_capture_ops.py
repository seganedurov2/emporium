"""Tests for capture ops engine (no upstream vitest; validates the port)."""

from __future__ import annotations

from emporium_core.engines import capture_ops as co
from emporium_core.game_types import Character


def _op(**kw: object) -> Character:
    base = dict(id="s1", name="Боец", skill=60, loyalty=60)
    base.update(kw)
    return Character(**base)  # type: ignore[arg-type]


def test_task_helpers() -> None:
    c = _op()
    assert co.isOnCaptureOp(c) is False
    c.assignedTask = co.captureTaskId("op1")
    assert co.isOnCaptureOp(c) is True
    cleared = co.clearCaptureTask(c)
    assert cleared.assignedTask is None
    assert c.assignedTask is not None  # original untouched


def test_bounty_and_danger() -> None:
    assert co.baseBountyFor("elite") == 95000
    assert co.routeDanger("08_central_africa") == 1.0
    assert co.routeDanger("unknown") == 0.4


def test_recommended_budget_and_chance() -> None:
    rb = co.recommendedBudget("high", "05_middle_east")
    assert rb % 500 == 0
    chance = co.captureChanceFor("high", [_op(), _op()], "05_middle_east", rb)
    assert 5 <= chance <= 95


def test_generate_codename() -> None:
    name = co.generateCodename([], random=lambda: 0.0)
    assert " " in name
    # deterministic with fixed rng
    assert co.generateCodename([], random=lambda: 0.0) == name


def test_create_operation() -> None:
    params = co.CaptureDispatchParams(
        codename="Операция Тест", targetRegionId="05_middle_east",
        targetRegionName="Ближний Восток и Кавказ", targetQuality="high",
        budget=30000.0, squad=[_op(), _op()],
    )
    op = co.createCaptureOperation(params, random=lambda: 0.5)
    assert op.status == "outbound"
    assert op.squadSize == 2
    assert op.weeksTotal == co.CAPTURE_OPERATION_WEEKS
    assert op.bounty > 0


def test_resolve_success() -> None:
    params = co.CaptureDispatchParams(
        codename="Операция", targetRegionId="03_western_europe",
        targetRegionName="Западная Европа и Скандинавия", targetQuality="elite",
        budget=90000.0, squad=[_op(), _op()],
    )
    op = co.createCaptureOperation(params, random=lambda: 0.5)
    res = co.resolveCaptureArrival(op, random=lambda: 0.0)  # success
    assert res.success is True
    assert res.captured is not None
    assert res.captured.name == op.targetName
    assert res.status == "completed"
    assert res.fundsDelta == op.bounty


def test_resolve_failure() -> None:
    params = co.CaptureDispatchParams(
        codename="Операция", targetRegionId="03_western_europe",
        targetRegionName="Западная Европа и Скандинавия", targetQuality="low",
        budget=1000.0, squad=[_op(), _op()],
    )
    op = co.createCaptureOperation(params, random=lambda: 0.5)
    res = co.resolveCaptureArrival(op, random=lambda: 0.999)  # fail, no wipeout
    assert res.success is False
    assert res.status in ("failed", "lost")


def test_committed_spend() -> None:
    params = co.CaptureDispatchParams(
        codename="Операция", targetRegionId="03_western_europe",
        targetRegionName="Западная Европа и Скандинавия", targetQuality="low",
        budget=5000.0, squad=[_op(), _op()],
    )
    op = co.createCaptureOperation(params, random=lambda: 0.5)
    assert co.committedCaptureSpend([op]) == 5000.0
    op.status = "completed"
    assert co.committedCaptureSpend([op]) == 0.0