# Release Plan 1.0.4 — python_core (Python 3.15.2)

## Overview
Stabilise the Python port (`python_core`) on Python 3.15.2: bump toolchain targets, close remaining engine gaps, and ship a reproducible Windows build (`Emporium.exe`) plus GUI parity with the React/Vite client.

## Current state (validated 2026-11-29)
- 34/34 engines ported + `engines/game.py` aggregator + `content/expansion_events.py` (11 events)
- Gate green: mypy 89 files, ruff clean, 394 pytest
- GUI: `gui.py` (broken on 3.14+ due to `-zoomed`), `gui_simulator.py` working
- Build: `python_core/dist/Emporium.exe` runs via `gui_simulator.py`

## Goals for 1.0.4
1. Python 3.15.2 as the supported runtime (drop 3.11-only assumptions where safe).
2. GUI fully functional on 3.14+ (replace `-zoomed` window path).
3. Engine parity audit vs TS counterparts (no drift).
4. Reproducible build pipeline for `Emporium.exe`.
5. Test coverage ≥ 420, gate green on 3.15.2.

## Milestones

### M1: Toolchain & Python 3.15.2 baseline
- [ ] Update `pyproject.toml`: `requires-python = ">=3.15"`, ruff `target-version = "py315"`, mypy `python_version = "3.15"`
- [ ] Run full gate on 3.15.2 interpreter; fix deprecations (typing, collections, datetime)
- [ ] Update CI/dev docs with 3.15.2 setup

### M2: GUI fix (3.14+ `-zoomed` bug)
- [ ] Replace `-zoomed` window flag in `gui.py` with cross-version geometry handling
- [ ] Verify `gui.py` launches on 3.14+ and 3.15.2
- [ ] Keep `gui_simulator.py` as fallback; document both paths

### M3: Engine parity audit
- [ ] Compare each `src/emporium_core/engines/*.py` against TS `*Engine.ts` exports
- [ ] Close any missing helpers/constants; add regression tests
- [ ] Re-run 394+ tests, target 420

### M4: Build & packaging
- [ ] Pin PyInstaller spec for 3.15.2
- [ ] Produce `dist/Emporium.exe`; smoke-test launch
- [ ] Document build command in `python_core/README.md`

### M5: GUI parity with React client
- [ ] Map key tabs (Facilities, Staff, Buildings, Market, Arena) to GUI views
- [ ] Wire GUI to `engines/game.py` aggregator
- [ ] Add smoke tests for GUI startup

## Technical requirements
- Python 3.15.2, pytest, ruff, mypy strict
- Windows build via PyInstaller; exe at `python_core/dist/Emporium.exe`

## Definition of Done
- [ ] `pytest` ≥ 420 passing on 3.15.2
- [ ] `ruff` + `mypy` clean on 3.15.2
- [ ] `gui.py` launches without `-zoomed` error
- [ ] `Emporium.exe` built and launches
- [ ] Release notes in `docs/` updated