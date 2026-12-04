"""Save system and preferences of the desktop app — no Tk, no window.

`CampaignService.save/load/delete` write one JSON file per slot under
`%APPDATA%\\Emporium\\saves`, keep `save_manager.json` metadata, rotate the previous
file to `.bak1` and replace atomically. `preferences.py` owns `settings.json` and
`window.json`. All of it runs against a temporary `APPDATA`, so the player's real
campaign is never touched.
"""
from __future__ import annotations

import json
import os

import pytest

from emporium_core.project.desktop import preferences
from emporium_core.project.desktop.service import VENUES, CampaignService


@pytest.fixture()
def app_data(tmp_path, monkeypatch):
    """Point `%APPDATA%` at a throw-away directory for the whole test."""
    monkeypatch.setenv("APPDATA", str(tmp_path))
    # `saves_dir()` is derived from the env var on every call; nothing is cached.
    directory = tmp_path / "Emporium"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


@pytest.fixture()
def service(app_data) -> CampaignService:
    svc = CampaignService()
    svc.new_game("Проверка сейвов", "medium", pool_size=3)
    return svc


# -- campaign slots -------------------------------------------------------------


def test_save_writes_the_slot_file(app_data, service) -> None:
    ok, message = service.save(1)
    assert ok, message
    slot = app_data / "saves" / "slot_01.json"
    assert slot.is_file()
    payload = json.loads(slot.read_text(encoding="utf-8"))
    assert payload["name"] == "Проверка сейвов"
    assert payload["week"] == 1


def test_save_rotates_the_previous_file(app_data, service) -> None:
    service.save(2)
    service.campaign.week = 5
    service.save(2)
    backup = app_data / "saves" / "slot_02.json.bak1"
    assert backup.is_file()
    assert json.loads(backup.read_text(encoding="utf-8"))["week"] == 1


def test_save_leaves_no_temporary_file(app_data, service) -> None:
    service.save(3)
    assert not list((app_data / "saves").glob("*.tmp"))


def test_roundtrip_keeps_week_funds_and_roster(service) -> None:
    channel = next(iter(VENUES))
    picked = service.campaign.market_pool[0]
    picked.price = 0.0  # the profile itself is free here; the hire fee follows skill
    ok, message = service.hire(picked.id, channel)
    assert ok, message
    service.campaign.funds = 123_456.0
    service.campaign.week = 7
    assert service.save(4)[0]
    before = service.campaign.to_dict()

    other = CampaignService()
    ok, message = other.load(4)
    assert ok, message
    assert other.campaign.week == 7
    assert other.campaign.funds == 123_456.0
    assert len(other.campaign.roster) == 1
    assert other.campaign.roster[0].id == before["roster"][0]["id"]


def test_slot_metadata_is_written(app_data, service) -> None:
    service.save(5)
    manager = app_data / "saves" / "save_manager.json"
    assert manager.is_file()
    metadata = json.loads(manager.read_text(encoding="utf-8"))
    assert metadata["5"]["name"] == "Проверка сейвов"
    assert metadata["5"]["week"] == 1
    listed = next(row for row in service.slots() if row["slot"] == 5)
    assert listed["empty"] is False
    assert listed["name"] == "Проверка сейвов"


def test_slots_lists_ten_entries(service) -> None:
    rows = service.slots()
    assert [row["slot"] for row in rows] == list(range(1, 11))
    assert all(row["empty"] for row in rows)


def test_delete_clears_the_slot_and_its_metadata(app_data, service) -> None:
    service.save(6)
    assert service.delete(6)
    assert not (app_data / "saves" / "slot_06.json").exists()
    listed = next(row for row in service.slots() if row["slot"] == 6)
    assert listed["empty"] is True


def test_load_reports_a_broken_file_without_raising(app_data, service) -> None:
    service.save(7)
    (app_data / "saves" / "slot_07.json").write_text("{not json", encoding="utf-8")
    other = CampaignService()
    ok, message = other.load(7)
    assert ok is False
    assert "Повреждённое" in message
    assert other.campaign is None


def test_load_of_an_empty_slot_says_so(service) -> None:
    ok, message = CampaignService().load(9)
    assert ok is False
    assert message == "Слот пуст"


# -- import / export ------------------------------------------------------------


def test_export_then_import_restores_the_campaign(app_data, service, tmp_path) -> None:
    service.campaign.funds = 42_000.0
    target = tmp_path / "backup.emporium.json"
    ok, message = service.export_campaign(target)
    assert ok, message
    assert target.is_file()

    other = CampaignService()
    ok, message = other.import_campaign(target)
    assert ok, message
    assert other.campaign.name == "Проверка сейвов"
    assert other.campaign.funds == 42_000.0
    assert other.slot is None  # an imported file is not a slot


def test_import_of_a_foreign_file_is_refused(service, tmp_path) -> None:
    foreign = tmp_path / "foreign.json"
    foreign.write_text(json.dumps({"hello": "world"}), encoding="utf-8")
    before = service.campaign
    ok, message = service.import_campaign(foreign)
    assert ok is False
    assert "Повреждённое" in message
    assert service.campaign is before


def test_import_of_garbage_is_refused(service, tmp_path) -> None:
    broken = tmp_path / "broken.json"
    broken.write_text("<<<>>>", encoding="utf-8")
    ok, _message = service.import_campaign(broken)
    assert ok is False


# -- settings and window --------------------------------------------------------


def test_settings_defaults_when_no_file(app_data) -> None:
    settings = preferences.load_settings()
    assert settings.theme == "dark"
    assert settings.language == "ru"
    assert settings.autosave is True


def test_settings_roundtrip(app_data) -> None:
    settings = preferences.Settings(theme="light", language="en", autosave=False, autosave_every_weeks=3)
    assert preferences.save_settings(settings)
    loaded = preferences.load_settings()
    assert loaded.theme == "light"
    assert loaded.language == "en"
    assert loaded.autosave is False
    assert loaded.autosave_every_weeks == 3


def test_settings_clamp_unknown_values(app_data) -> None:
    path = app_data / "settings.json"
    path.write_text(json.dumps({"theme": "neon", "language": "xx", "autosave_every_weeks": 900}), encoding="utf-8")
    loaded = preferences.load_settings()
    assert loaded.theme == "dark"
    assert loaded.language == "ru"
    assert loaded.autosave_every_weeks == 1


def test_settings_survive_a_broken_file(app_data) -> None:
    (app_data / "settings.json").write_text("{oops", encoding="utf-8")
    assert preferences.load_settings().theme == "dark"


def test_window_geometry_roundtrip(app_data) -> None:
    state = preferences.WindowState(width=1600, height=1000, x=40, y=20)
    assert preferences.save_window(state)
    loaded = preferences.load_window()
    assert loaded.geometry() == "1600x1000+40+20"


def test_window_geometry_clamps_tiny_sizes(app_data) -> None:
    state = preferences.WindowState(width=10, height=10).normalized()
    assert state.width == 1120
    assert state.height == 720
    assert state.geometry() == "1120x720"


def test_window_position_may_be_unknown(app_data) -> None:
    assert preferences.WindowState(width=1400, height=900).geometry() == "1400x900"


def test_settings_file_lives_under_appdata(app_data) -> None:
    preferences.save_settings(preferences.Settings())
    assert preferences.settings_path() == app_data / "settings.json"
    assert preferences.settings_path().is_file()
    assert os.path.dirname(str(preferences.settings_path())) == str(app_data)
