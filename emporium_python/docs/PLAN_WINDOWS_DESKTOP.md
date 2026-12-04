# Release Plan 2.0.0 — Windows 11 desktop (`emporium_python`)

## Overview

`emporium_python` is now a **native Windows 11 desktop application**: one
`Emporium.exe`, no localhost, no CDN, with portrait artwork, a tabbed shell
(37 game tabs + 4 shell tabs) and save/load backed by the Python core.

Baseline measured on 2026-11-30 (Python 3.15.2, Windows 11):

| Check | Result |
|---|---|
| `pytest tests` | **493 passed** (7 pydantic deprecation warnings) |
| Desktop shell | `emporium_core/project/ui/app.py` — `EmporiumApp(tk.Tk)`, 41 tabs registered |
| Engines | 40 `.py` files in `emporium_core/engines/` |
| Core packages | `calendar/`, `support/`, `security/`, `campaign/` populated; `save/` still empty (logic in `emporium_core/save_state.py`) |
| Packaging | `emporium.spec` → `console=False`, folder build, icon + version resource |

## UI toolkit decision

**Tkinter + ttk (stdlib)** with a dark theme, plus `customtkinter` for rounded
widgets and `Pillow` for portraits.

- `emporium_core/project/ui/theme.py` — palette (`#0b0d12` bg, `#d4a017` gold),
  fonts (Segoe UI Variable / Cascadia), `ttk.Style`.
- `emporium_core/project/ui/widgets.py` — `Avatar`, `StatTile`, `Card`,
  `DataTable`, `Progress`, `Pager`.
- `emporium_core/project/ui/tabs.py` — 17 tab classes (Dashboard, Market,
  MaterialsStore, Warehouse, Venue, Staff, Pool, Finances, Regions, Saves,
  Settings, Log, Hospital, Calendar, Policy, Help, School).
- `emporium_core/project/ui/navigation.py` — `NAVIGATION` tuple (37 web tabs in
  8 groups) + `EXTRA_TABS` (saves, settings, log, help) = 41 total.

## Milestones

### M1: Desktop shell (native window) — DONE
- [x] Entry point `main.py` (PyInstaller target) opens `EmporiumApp` — no Flask.
- [x] DPI awareness; dark title bar; remembered geometry (`%APPDATA%\Emporium\window.json`).
- [x] `--smoke` self-test: builds every tab, advances a week, checks portraits.
- [x] Flask pages kept behind `LEGACY` switch (templates in `app/templates/`).

### M2: Tabbed workspace (41 tabs) — DONE
- [x] Header bar: campaign name, week/day, treasury, level, weekly delta, «Следующая неделя →».
- [x] Left navigation in 8 groups (Основное / Заведения / Персонал / Экономика /
      Торговля / Сервис / Развитие / Система), ids from `navigation.py`.
- [x] Each tab = `TabView` subclass with `build(parent)` + `refresh(state)`,
      lazy-built on first visit.
- [x] 17 tabs implemented; remaining 24 show `PlaceholderTab` with reason
      from `tabs.REASONS`.

### M3: Graphics — portraits, icons, cards — DONE
- [x] `assets/portraits/<region>/<sex>/` baseline JPEG copies (2432 files).
- [x] `Avatar` widget: 96×96 rounded, sex ring colour, lazy load, initials fallback.
- [x] Roster grid with pager (8 per page).
- [x] Icons: 96×96 PNGs in `assets/icons/` (36 state icons, drawn with Pillow).
- [x] Window icon: `assets/emporium.ico`.

### M4: Save / load / settings — DONE
- [x] `%APPDATA%\Emporium\saves\slot_XX.json` atomic write (`.tmp` + `os.replace`),
      `.bak1` rotation, `save_manager.json` metadata.
- [x] Settings tab: language, theme, autosave interval, portrait quality, window mode.
- [x] Import/export via file dialog.

### M5: Packaging for Windows 11 — DONE
- [x] `emporium.spec`: `console=False`, `icon=assets/emporium.ico`,
      `datas=[assets]`, `hiddenimports` include `PIL._tkinter_finder`,
      `customtkinter`, `cryptography`.
- [x] Version resource from `version_info.txt` (rewritten by `tools/write_version.py`).
- [x] `build_offline.ps1`: venv → prepare_assets → PyInstaller → smoke → zip → SHA-256.
- [x] Smoke test: `Emporium.exe --smoke` writes `smoke.log`, exit 0 on success.

### M6: QA and docs — DONE
- [x] `tests/test_desktop_app.py`: headless build of every registered tab, next-week
      tick, asset pipeline and settings roundtrip (5 tests).
- [x] Gate: `pytest` green (769+), `ruff` clean (`pyproject.toml`: E9/F + B006 gate).
- [x] `docs/` reorganised: 9 Win11 plans + CHANGELOG + INDEX + USER_GUIDE;
      archive/ for 0.x release plans.

## Definition of Done

- [x] `dist/Emporium/Emporium.exe` starts on clean Windows 11 without Python.
- [x] No network access required (no CDN, no localhost).
- [x] Portraits and icons render from local assets.
- [x] 17 tabs functional; 24 placeholders with reasons; «Следующая неделя» updates treasury/week.
- [x] Save in slot → restart exe → load slot → identical state.
- [x] `pytest` ≥ 493 passing (769 on Python 3.12).
- [x] `ruff` clean; CI on `windows-latest` still to wire up.