# Emporium Python Port

Python port of the Emporium strategy simulation game — a headless core with Flask web UI.

## Overview

This is a Python migration of the Emporium web client (React + TypeScript + Vite) and Godot engines. The port includes:

- **Core game engines** (ported from GDScript/TypeScript):
  - `game_engine.py` — Character generation, regions, names
  - `venue_engines.py` — Pleasure House, Strip Club, Beauty Salon
  - `market_economy.py` — Global market, arbitrage calculator
  - `city_economy.py` — City funds, treasury, levels
  - `employees.py` — Hiring, specializations, contracts
  - `save_state.py` — Campaign save/load system

- **Web UI** (Flask + Jinja2 + Tailwind CSS):
  - Dashboard with weekly reports
  - Venue management
  - Global market with arbitrage calculator
  - Employee management
  - Character pool
  - Save/load campaigns

## Quick Start

```bash
cd emporium_python
pip install -r requirements.txt
python -m app.main
```

Then open http://localhost:8000

## Project Structure

```
emporium_python/
├── app/
│   ├── main.py                 # Flask application
│   ├── engines/                # Game logic engines
│   │   ├── __init__.py
│   │   ├── game_engine.py
│   │   ├── venue_engines.py
│   │   ├── market_economy.py
│   │   ├── city_economy.py
│   │   ├── employees.py
│   │   └── save_state.py
│   ├── models/
│   │   └── game_state.py       # Pydantic v1 game state
│   ├── services/
│   │   └── game_service.py     # Business logic
│   └── templates/              # Jinja2 templates
├── tests/
│   └── test_engines.py         # 28 passing tests
├── docs/                       # Documentation
├── requirements.txt
└── README.md
```

## Running Tests

```bash
cd emporium_python
python -m pytest tests/ -v
```

## Android 15 (Honor X5c)

The mobile client is a Kivy app in `mobile/`, started by `main.py`. It reuses the
headless `emporium_core` campaign service, so the weekly economy is the same as
on Windows; only the interface is written for a phone.

- Target: Android 15 (API 35), `arm64-v8a`, `minSdk 24`, portrait.
- Offline: no permissions, saves live in the app's private folder.
- Screens: command centre, weekly report, roster/market, venues, cash desk,
  saves; everything else is listed in «Ещё» as in development.

Preview the UI on a desktop:

```bash
pip install -r requirements-android.txt
python main.py
```

Build the debug APK in the cloud: `.github/workflows/android.yml` at the
repository root runs Buildozer on Ubuntu and uploads the artifact
`emporium-android-debug`. Locally the same command works on Linux/WSL:

```bash
buildozer -v android debug
```

Install on the phone:

```bash
adb install -r bin/emporium-1.0.7-arm64-v8a-debug.apk
```

The 186 MB `portraits/` folder is not shipped: the phone UI draws initials
badges, and `assets/portraits` (4.2 MB) stays for the Windows build.

## Game Features

### Venues
- **Pleasure House** — Capacity 20
- **Strip Club** — Capacity 16  
- **Beauty Salon** — Capacity 12

### Global Market
- 17 regions with dynamic demand/standing
- Arbitrage calculator for profitable trade routes
- Market tiers: Source, Neutral, Premium

### Employees
- 20+ specializations (teacher, clinician, guard, financier, etc.)
- Skill progression, morale, contracts
- Hiring slots with increasing costs

### Campaign System
- Weekly progression with treasury delta
- Save/load (10 slots)
- Auto-save support

## Architecture

The Python port follows the same architecture as the original:
- **Actor-based state** — GameState holds all mutable state
- **Deterministic engines** — Pure functions for game logic
- **Service layer** — GameService coordinates weekly advancement
- **Flask routes** — Thin HTTP layer over service calls

## Migration Notes

This port was created by migrating from:
- **React/TypeScript frontend** (`app/`) → Flask + Jinja2
- **Godot GDScript engines** (`emporium-app-*`) → Python modules
- **Unity subproject** (`unity/`) — Removed (not needed for headless core)

Key design decisions:
- Pydantic v1 for data models (compatibility with Python 3.14)
- Plain classes for performance-critical engines (Profile, VenueEngine)
- No external database — JSON file saves in `~/.emporium/saves/`
- Tailwind CSS via CDN for styling

## Documentation

See `docs/` for:
- `PLAN_PYTHON_PORT.md` — Full migration plan
- `RELEASE_PLAN_1_0_6_PYTHON.md` — Release milestones
- `WEB_MIGRATION_INVENTORY.md` — Asset migration tracking
- `CHANGELOG.md` — Version history
- Safety checklists (mezzanine, boiler, network, Debian setup)

## License

Proprietary — Emporium Global Syndicate