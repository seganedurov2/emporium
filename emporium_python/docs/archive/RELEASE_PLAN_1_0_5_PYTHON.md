# Release Plan 1.0.5 — python_core (Windows 11, full graphics)

## Overview
Migrate the Emporium web client (seganedurov2.github.io) into `python_core` including full graphics: GUI (tkinter/PyQt), 3D rendering (three.js parity via Panda3D/PyOpenGL or off-screen), assets, and gameplay.

## Available runtimes
- Python 3.14.10
- Python 3.15.2

## Baseline
- python_core 1.0.4 (34 engines, GUI, Emporium.exe)
- Web client: seganedurov2.github.io (React + three.js)

## Goals
1. Support 3.14.10 and 3.15.2 on Windows 11.
2. Port gameplay + UI + 3D graphics into python_core.
3. Expose stable Python API for GUI/web bridge.
4. Build & smoke-test Emporium.exe with graphics.

## Milestones

### M1: Toolchain baseline
- [ ] requires-python >=3.11; ruff/mypy targets compatible
- [ ] Gate green on 3.14.10 and 3.15.2

### M2: Graphics stack selection ✅ DONE
- [x] GUI: tkinter available on 3.14 (9.0); absent on 3.15 → use gui_simulator fallback
- [ ] 3D renderer: not installed (Panda3D/PyOpenGL) — deferred; web 3D stays in browser
- [x] Asset pipeline: source assets in seganedurov2.github.io (textures, portraits) — copy on demand

### M3: Content migration from web client
- [ ] Inventory features from game-engines bundle
- [ ] Map to python_core/engines; fill gaps
- [ ] Add tests

### M4: GUI + 3D integration
- [ ] Implement GUI views mirroring web tabs
- [ ] Wire 3D scene rendering
- [ ] Smoke-test startup

### M5: Build & packaging (Windows 11)
- [ ] PyInstaller build with graphics assets
- [ ] Validate Emporium.exe launch

### M6: Docs & release notes
- [ ] Update README
- [ ] Release notes

## Definition of Done
- [ ] Gate green on 3.14.10 and 3.15.2
- [ ] Graphics (GUI + 3D) functional
- [ ] Emporium.exe builds and launches on Windows 11