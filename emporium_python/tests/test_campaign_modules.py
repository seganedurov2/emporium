"""Parity tests for ``emporium_core.campaign`` (ports of campaignWeekConstants,
campaignGoalAdvance, campaignPersistence)."""
from __future__ import annotations

from emporium_core.campaign import campaign_constants as cc
from emporium_core.campaign import campaign_goal_advance as ga
from emporium_core.campaign import campaign_persistence as cp
from emporium_core.engines.meta_progress import (
    CampaignBuildInput,
    GameRecords,
    LeaderboardEntry,
    MetaProgressState,
    WeeklyFinanceReport,
    create_initial_meta_progress,
)


# ---------------------------------------------------------------- constants


def test_off_duty_recovery_and_labels() -> None:
    assert cc.OFF_DUTY_EXHAUSTION_RECOVERY == 8
    assert cc.exhaustionLabel("Rested") == "Отдохнувший"
    assert cc.exhaustionLabel("Burned Out") == "Выгоревший"
    assert cc.healthLabel("Critical") == "Критическое"
    # unknown passthrough
    assert cc.exhaustionLabel("Zzz") == "Zzz"


# ---------------------------------------------------------------- goal advance


def _meta() -> MetaProgressState:
    return create_initial_meta_progress()


def _report(week: int = 5) -> WeeklyFinanceReport:
    return WeeklyFinanceReport(
        week=week,
        revenue={"venue": 700, "caravans": 300},
        expenses={"wages": 250, "hospital": 150},
        netIncome=600,
        treasuryAfter=600,
    )


def _snapshot_input(week: int = 5, funds: float = 600, roster: int = 3) -> CampaignBuildInput:
    return CampaignBuildInput(
        week=week,
        funds=funds,
        reputation=40,
        isBankrupt=False,
        roster=[object() for _ in range(roster)],
        employees=[],
        auxiliaryBuildings=[],
        dependents=[],
    )


def test_apply_weekly_meta_progress_accumulates() -> None:
    result = ga.applyWeeklyMetaProgress(
        ga.WeeklyMetaInput(
            week=5, reputation=40, isBankrupt=False,
            roster=[], auxiliaryBuildings=[], metaProgress=_meta(),
        ),
        funds=600,
        employees=[],
        dependents=[],
        report=_report(week=5),
    )
    assert result.metaProgress.stats.totalNetIncome == 600
    # revenue/expense dicts sum into the lifetime totals
    assert result.metaProgress.stats.totalRevenue == 1000
    assert result.metaProgress.stats.totalExpenses == 400
    assert result.metaProgress.stats.peakFunds == 600
    assert result.metaProgress.stats.peakWeek == 5
    assert result.goalStatus == "ongoing"
    assert result.snapshot.week == 5
    assert result.logs == []


def test_goal_flip_and_ending_week() -> None:
    meta = _meta()
    # Bankrupt -> defeat
    result = ga.applyWeeklyMetaProgress(
        ga.WeeklyMetaInput(
            week=3, reputation=0, isBankrupt=True,
            roster=[], auxiliaryBuildings=[], metaProgress=meta,
        ),
        funds=0, employees=[], dependents=[], report=_report(week=3),
    )
    assert result.goalStatus == "defeat"
    assert result.metaProgress.goalStatus == "defeat"
    assert result.metaProgress.endingWeek == 3


def test_record_finished_week_win() -> None:
    records = GameRecords()
    leaderboard: list[LeaderboardEntry] = []
    meta = _meta()
    meta.stats.peakFunds = 5000
    result = ga.recordFinishedWeek(
        records, leaderboard, "Империя", ga.build_snapshot(_snapshot_input(week=10, funds=9000)),
        meta, "victory", "ongoing", 9000, timestamp="26.11.2026, 20:00",
    )
    assert result.ended is True
    assert result.records.campaignsCompleted == 1
    assert result.records.campaignsWon == 1
    assert len(result.leaderboard) == 1
    assert result.leaderboard[0].campaignName == "Империя"
    assert result.leaderboard[0].result == "victory"
    assert result.leaderboard[0].week == 10


def test_record_finished_week_ongoing_not_counted() -> None:
    result = ga.recordFinishedWeek(
        GameRecords(), [], "Империя", ga.build_snapshot(_snapshot_input()),
        _meta(), "ongoing", "ongoing", 600,
    )
    assert result.ended is False
    assert result.records.campaignsCompleted == 0
    assert result.leaderboard == []


# ---------------------------------------------------------------- persistence


class _Store:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    def getItem(self, key: str) -> str | None:
        return self.data.get(key)

    def setItem(self, key: str, value: str) -> None:
        self.data[key] = value

    def removeItem(self, key: str) -> None:
        self.data.pop(key, None)


class _PlainDp:
    """Data-protection stub: no encryption, audited actions recorded."""

    def __init__(self) -> None:
        self.audit_log: list[str] = []

    def audit(self, action: str, detail: str = "") -> None:
        self.audit_log.append(f"{action}:{detail}")

    def loadDataProtection(self) -> dict[str, object]:
        return {"encryption_at_rest": False, "tls_wss": False, "audit_log": True}

    def hasSessionKey(self) -> bool:
        return False

    def encrypt(self, plaintext: str) -> str:
        return plaintext

    def decrypt(self, payload: str) -> str:
        return payload

    def now(self) -> str:
        return "26.11.2026, 21:00:00"


def test_slot_key_and_legacy_fallback() -> None:
    assert cp.getSlotKey(1) == "emporium_save_slot_1"
    assert cp.getSlotKey(4) == "emporium_save_slot_4"
    assert cp.LEGACY_SLOT_1_KEY == "emporium_save_06"
    store = _Store()
    store.setItem(cp.LEGACY_SLOT_1_KEY, '{"week": 7}')
    assert cp.readSlotText(1, store) == '{"week": 7}'
    assert cp.readSlotText(2, store) is None


def test_write_and_read_slot_roundtrip() -> None:
    store = _Store()
    state = {"campaignName": "Империя", "week": 12, "funds": 5000}
    cp.writeSlot(2, state, store)
    info = cp.getSlotInfo(2, store)
    assert info.exists is True
    assert info.campaignName == "Империя" and info.week == 12
    assert info.funds == 5000
    result = cp.readSlot(2, store, _PlainDp())
    assert result.ok is True and result.data["week"] == 12  # type: ignore[union-attr]


def test_read_empty_slot() -> None:
    result = cp.readSlot(3, _Store())
    assert result.ok is False and result.reason == "empty"  # type: ignore[union-attr]


def test_read_corrupt_slot() -> None:
    store = _Store()
    store.setItem(cp.getSlotKey(1), "{broken json")
    result = cp.readSlot(1, store, _PlainDp())
    assert result.ok is False and result.reason == "corrupt"  # type: ignore[union-attr]


def test_backup_and_restore() -> None:
    store = _Store()
    state = {"campaignName": "A", "week": 3}
    cp.writeSlot(1, state, store)
    assert cp.backupSlot(1, store) is True
    # overwrite the slot, then restore from the backup
    cp.writeSlot(1, {"campaignName": "B", "week": 9}, store)
    assert cp.getSlotInfo(1, store).campaignName == "B"
    assert cp.restoreSlotFromBackup(1, store) is True
    assert cp.getSlotInfo(1, store).campaignName == "A"
    # backup consumed
    assert store.getItem(cp.getSlotKey(1) + ".bak") is None


def test_backup_empty_slot_is_noop() -> None:
    assert cp.backupSlot(4, _Store()) is False
    assert cp.restoreSlotFromBackup(4, _Store()) is False


def test_delete_slot() -> None:
    store = _Store()
    cp.writeSlot(2, {"week": 1}, store)
    cp.deleteSlot(2, store)
    assert cp.getSlotInfo(2, store).exists is False


def test_autosave_sets_timestamp_and_audits() -> None:
    store = _Store()
    dp = _PlainDp()
    cp.autosaveCampaign({"campaignName": "X", "week": 5, "slot": 2}, store, dp)
    result = cp.readSlot(2, store, dp)
    assert result.ok is True  # type: ignore[union-attr]
    assert result.data["timestamp"] == "26.11.2026, 21:00:00"  # type: ignore[union-attr]
    assert "campaign_auto_save:slot 2" in dp.audit_log


def test_manual_save_audits() -> None:
    store = _Store()
    dp = _PlainDp()
    cp.saveCampaignToSlot(3, {"week": 1}, store, dp)
    cp.auditSlotLoad(3, dp)
    assert "campaign_save_slot:3" in dp.audit_log
    assert "campaign_load_slot:3" in dp.audit_log


def test_slot_recency_key() -> None:
    fresh = cp.getSlotInfo(1, _Store())
    assert cp.slotRecencyKey(fresh) == 0
    import emporium_core.support.shared as shared

    assert cp.slotRecencyKey(
        cp.SaveSlotInfo(1, "A", 1, 0, "26.11.2026, 20:00:00", True)
    ) == shared.slotRecency("26.11.2026, 20:00:00")
