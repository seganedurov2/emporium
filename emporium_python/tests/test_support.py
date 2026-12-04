"""Parity tests for ``emporium_core.support`` (ports of rosterSort,
staffingCalculator, settings, terminology, titleScreen, supplyRisk,
escapeStack, marketRefreshLogic)."""
from __future__ import annotations

from emporium_core.support import shared as s


# ---------------------------------------------------------------- rosterSort


def test_roster_sort_options_order() -> None:
    assert [o.id for o in s.ROSTER_SORT_OPTIONS][:3] == ["none", "value", "pregnancy"]
    assert len(s.ROSTER_SORT_OPTIONS) == 11


def test_roster_sort_by_name_and_health() -> None:
    roster = [
        {"name": "Bob", "exactHealth": 50},
        {"name": "Alice", "exactHealth": 90},
        {"name": "Cid", "exactHealth": 90},
    ]
    out = s.sortRoster(roster, "name", False, s.characterSortValue)
    assert [c["name"] for c in out] == ["Alice", "Bob", "Cid"]
    out2 = s.sortRoster(roster, "health", True, s.characterSortValue)
    # descending health: Alice and Cid (90) before Bob; name tiebreak
    assert [c["name"] for c in out2] == ["Alice", "Cid", "Bob"]


def test_roster_sort_none_keeps_order() -> None:
    roster = [{"name": "B"}, {"name": "A"}]
    assert s.sortRoster(roster, "none", False, s.characterSortValue) is roster


def test_roster_sort_pregnancy_and_idle() -> None:
    roster = [
        {"name": "A", "pregnancy": None, "assignedVenue": "pleasure_house"},
        {"name": "B", "pregnancy": {"status": "pregnant", "daysPregnant": 100}},
        {"name": "C", "assignedVenue": "unassigned"},
    ]
    out = s.sortRoster(roster, "pregnancy", True, s.characterSortValue)
    assert [c["name"] for c in out][0] == "B"
    out2 = s.sortRoster(roster, "idle", True, s.characterSortValue)
    # idle descending puts idle (1) first: B is not assigned a venue either
    assert [c["name"] for c in out2][:2] == ["B", "C"]


def test_works_venue() -> None:
    assert s.worksVenue("pleasure_house") is True
    assert s.worksVenue("unassigned") is False
    assert s.worksVenue(None) is False


# ---------------------------------------------------------------- staffing


def _staffing(roster: list[dict[str, object]] | None = None, patients: list[dict[str, object]] | None = None) -> s.StaffingRecommendation:
    return s.calculateStaffing(
        s.StaffingInput(
            roster=roster or [],
            hospital={"patients": patients or []},
            psychologistsOnDuty=[{"id": "p1", "name": "Psych", "skill": 10}],
        )
    )


def test_staffing_counts_patients() -> None:
    out = _staffing(
        patients=[{"characterId": "c1", "admission": "observation", "weeksRemaining": 1, "characterName": "X", "admittedWeek": 10}]
    )
    assert out.breakdown.hospitalPatients == 1
    assert out.doctors >= 1 and out.nurses >= 1


def test_staffing_waiting_patients() -> None:
    roster = [
        {"name": "Sick", "exactHealth": 30},
        {"name": "Preg", "pregnancy": {"status": "pregnant", "daysPregnant": 150}},
        {"name": "Busy", "assignedTask": "work"},
    ]
    out = _staffing(roster=roster)
    assert out.breakdown.waitingPatients == 2


def test_staffing_psychologist_cases() -> None:
    roster = [
        {"name": "LowSub", "submission": 0, "stress": 0, "trauma": 0},
        {"name": "OK", "submission": 100, "stress": 0, "trauma": 0},
        {"name": "CEO", "role": "Chief Executive Officer", "submission": 0},
    ]
    out = _staffing(roster=roster)
    # CEO is excluded; LowSub counts (submission 0 < 30-10=20)
    assert out.breakdown.psychologistCases == 1


# ---------------------------------------------------------------- settings


class _MemStore:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self.data.get(key)

    def set(self, key: str, value: str) -> None:
        self.data[key] = value

    def remove(self, key: str) -> None:
        self.data.pop(key, None)


def test_settings_defaults() -> None:
    settings = s.defaultSettings()
    assert settings.orientation == "auto"
    assert settings.notifications is True
    assert settings.emporium_3d is False
    assert settings.data_protection.encryption_at_rest is False
    assert settings.theme == "dark"
    assert s.loadSettings(None) == settings


def test_settings_roundtrip() -> None:
    store = _MemStore()
    settings = s.AppSettings(
        orientation="portrait",
        notifications=False,
        emporium_3d=True,
        ar_mode=True,
        data_protection=s.DataProtectionSettings(encryption_at_rest=True, tls_wss=True, audit_log=True),
        theme="light",
    )
    s.saveSettings(settings, store)
    loaded = s.loadSettings(store)
    assert loaded == settings


def test_settings_corrupt_falls_back() -> None:
    store = _MemStore()
    store.set(s._SETTINGS_STORAGE_KEY, "{broken")
    assert s.loadSettings(store) == s.defaultSettings()
    store.set(s._SETTINGS_STORAGE_KEY, "[]")
    assert s.loadSettings(store) == s.defaultSettings()


# ---------------------------------------------------------------- terminology


def test_terminology_platforms() -> None:
    assert s.getTerm("slaves") == "пленники"
    assert s.getTerm("slaves", "tiktok") == "специалисты"
    assert s.getTerm("unknown_key") == "unknown_key"
    assert set(s.TERMINOLOGY) == {"original", "tiktok"}


# ---------------------------------------------------------------- titleScreen


def test_slot_recency() -> None:
    assert s.slotRecency("26.11.2026, 09:00:00") > s.slotRecency("09.11.2026, 23:00:00")
    assert s.slotRecency("") == 0
    assert s.slotRecency("garbage") == 0


def test_pick_saved_slot() -> None:
    slots = {
        1: s.SaveSlotInfo(True, "Кампания А", 12, "09.11.2026, 10:00:00"),
        2: s.SaveSlotInfo(True, "Кампания Б", 40, "26.11.2026, 20:00:00"),
        3: s.SaveSlotInfo(False),
    }
    # no preference -> freshest
    assert s.pickSavedSlot(slots) is not None and s.pickSavedSlot(slots).slot == 2  # type: ignore[union-attr]
    # preference wins over recency
    choice = s.pickSavedSlot(slots, 1)
    assert choice is not None and choice.slot == 1
    # empty -> None
    assert s.pickSavedSlot({3: s.SaveSlotInfo(False)}) is None


def test_describe_saved_slot() -> None:
    choice = s.SavedSlotChoice(2, s.SaveSlotInfo(True, "Империя", 40, "x"))
    assert s.describeSavedSlot(choice) == "Империя · слот 2 · неделя 40"


# ---------------------------------------------------------------- supplyRisk


def test_supply_risk_context() -> None:
    state = {
        "reputation": 50,
        "marketImprovements": {"infoNetwork": True, "smuggling": True},
        "auxiliaryBuildings": [
            {"id": "guard_house", "level": 3},
            {"id": "security_office", "level": 2},
        ],
        "employees": [{"id": "e1", "name": "Escort", "specialty": "escort", "skill": 80, "loyalty": 60}],
    }
    ctx = s.supplyRiskCtx(state)
    assert 0 <= ctx["logisticsHealth"] <= 100
    assert 0 <= ctx["securityLevel"] <= 100
    assert ctx["effects"]["pricePenaltyReduction"] == 0.15
    assert ctx["effects"]["riskReduction"] > 0


# ---------------------------------------------------------------- escapeStack


def test_escape_stack_priority() -> None:
    assert s.resolveEscape({}) is None
    assert s.resolveEscape({"appMenuOpen": True}) == "close_app_menu"
    assert s.resolveEscape({"appMenuOpen": True, "mobileMenuOpen": True}) == "close_mobile_menu"
    assert (
        s.resolveEscape({"appMenuOpen": True, "mobileMenuOpen": True, "notificationsOpen": True})
        == "close_notifications"
    )


# ---------------------------------------------------------------- marketRefresh


def test_market_refresh_replaces_pool() -> None:
    from emporium_core.character_factory import SlaveCharacterParams, generateSlaveCharacter
    from emporium_core.rng import create_seeded_random

    rng = create_seeded_random(5)
    params = SlaveCharacterParams(regionId="north_america", quality="medium", origin="market")
    pool = [generateSlaveCharacter(params, rng), generateSlaveCharacter(params, rng)]
    result = s.triggerWeeklyMarketRefresh(pool, [], rng)
    assert isinstance(result.pool, list)
    assert len(result.pool) >= 2
    assert result.message
