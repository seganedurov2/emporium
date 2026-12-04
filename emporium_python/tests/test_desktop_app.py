"""Headless desktop QA gate (plan M6 / W7).

Builds every registered tab of the Tk shell against a sandbox campaign,
advances a week and re-checks the asset pipeline — the same checks as
`main.py --smoke`, but as pytest tests so the quality gate covers the GUI.

Requires a display (runs on the dev machine and windows-latest runners;
on truly headless CI these tests are skipped).
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("tkinter")

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def app():
    pytest.importorskip("customtkinter")
    from emporium_core.project.desktop.service import CampaignService
    from emporium_core.project.ui.app import EmporiumApp

    service = CampaignService()
    service.new_game("Кампания теста", "medium")
    instance = EmporiumApp(service)
    yield instance
    instance.destroy()


def test_all_tabs_registered(app):
    from emporium_core.project.ui.app import TAB_TITLES
    from emporium_core.project.ui.navigation import EXTRA_TABS, NAVIGATION

    registered: set[str] = set()
    for _, entries in NAVIGATION:
        registered |= {tab_id for tab_id, _, _ in entries}
    registered |= {entry.id for entry in EXTRA_TABS}
    assert set(TAB_TITLES) == registered


def test_build_every_tab(app):
    from emporium_core.project.ui.app import TAB_TITLES

    broken: list[str] = []
    for tab_id in TAB_TITLES:
        try:
            app.show_tab(tab_id)
            app.update_idletasks()
        except Exception as exc:  # pragma: no cover - reported below
            broken.append(f"{tab_id}: {exc}")
    assert not broken, "tabs failed to build:\n" + "\n".join(broken)


def test_next_week_updates_state(app):
    service = app.service
    week_before = service.campaign.week
    service.next_week()
    app.refresh_all()
    assert service.campaign.week == week_before + 1


def test_asset_pipeline():
    pytest.importorskip("PIL")
    from emporium_core.project.ui.widgets import asset_root, photo, portrait_path

    root = asset_root()
    assert root.is_dir(), f"assets dir missing: {root}"
    portraits = root / "portraits"
    assert portraits.is_dir()
    first = next(portraits.rglob("*.jpg"), None)
    assert first is not None, "no baseline portrait shipped"
    ref = f"/portraits/{first.relative_to(portraits).as_posix()}"
    resolved = portrait_path(ref)
    assert resolved is not None and resolved.is_file()
    # ImageTk needs a default Tk root; the module-scoped app fixture provides one.
    assert photo(resolved, 96) is not None


def test_settings_roundtrip(tmp_path):
    os.environ["APPDATA"] = str(tmp_path)
    from emporium_core.project.desktop.preferences import load_settings, save_settings

    settings = load_settings()
    settings.autosave_every_weeks = 3
    settings.theme = "light"
    assert save_settings(settings)
    again = load_settings()
    assert (again.autosave_every_weeks, again.theme) == (3, "light")
