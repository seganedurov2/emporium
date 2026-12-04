# Release Plan 1.0.6 — python_core (Full web migration)

## Overview
Complete migration of Emporium web client (seganedurov2.github.io) into python_core: GUI image integration, asset usage, and parity of all gameplay flows.

## Baseline
- python_core 1.0.5 (34 engines, GUI, assets copied, Emporium.exe)
- Web client: seganedurov2.github.io (React + three.js)

## Goals
1. Integrate copied assets into GUI (portraits, textures, icons).
2. Achieve gameplay parity (city, arena, market, contracts, facilities).
3. Stabilise on Windows 11 (3.14.10 / 3.15.2).
4. Build & smoke-test Emporium.exe.

## Milestones
### M1: Asset integration
- [ ] Load portraits/textures in gui.py
- [ ] Add image widgets to relevant tabs
### M2: Gameplay parity
- [ ] Verify all 34 engines match web logic
- [ ] Fill gaps, add tests
### M3: GUI completeness
- [ ] All tabs functional with images
- [ ] Smoke-test startup
### M4: Build & packaging
- [ ] PyInstaller build with assets
- [ ] Validate Emporium.exe
### M5: Docs
- [ ] Update README, release notes

## Definition of Done
- [ ] Assets used in GUI
- [ ] Gameplay parity verified
- [ ] Emporium.exe builds and launches