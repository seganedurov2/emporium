# Plan: tests, CI and quality gate

## Gate (must be green before a tag)

| Step | Command | Current result (2026-11-30) |
|---|---|---|
| Unit tests | `py -3.15 -m pytest tests -q` | **493 passed**, 7 warnings |
| Lint | `ruff check emporium_core app tests` | to be wired |
| Types | `mypy emporium_core` | to be wired (non-strict at first) |
| Smoke | `Emporium.exe --smoke` | works (exit 0) |

## Test layout (60 files in tests/)

```
tests/
├─ test_engines.py … test_wound.py     # engine tests
├─ test_administrator.py               # administrator
├─ test_arena_*.py (7 files)           # arena career, leaderboard, match, replay, season, types, weapons
├─ test_asset_url.py                   # asset URL resolution
├─ test_auction_house.py               # auction
├─ test_bankruptcy.py                  # bankruptcy
├─ test_beauty_salon.py                # beauty salon
├─ test_buildings.py                   # buildings
├─ test_campaign_modules.py            # campaign modules
├─ test_campaign_script.py             # campaign script
├─ test_capture_ops.py                 # capture operations
├─ test_caravan_raids.py               # caravan raids
├─ test_chief_doctor.py                # chief doctor
├─ test_contracts.py                   # contracts
├─ test_correction.py                  # correction center
├─ test_currency.py                    # currency
├─ test_day_calendar.py                # day calendar
├─ test_decrees.py                     # decrees
├─ test_employees.py                   # employees
├─ test_event.py / test_events.py      # events
├─ test_exhaustion.py                  # exhaustion
├─ test_expansion_events.py            # expansion events
├─ test_game.py                        # game engine
├─ test_gui.py / test_gui_simulator.py # GUI
├─ test_hierarchy.py                   # hierarchy
├─ test_hospital.py                    # hospital
├─ test_market_economy.py              # market
├─ test_market_improvements.py         # market improvements
├─ test_match_engine.py                # match engine
├─ test_meta_progress.py               # meta progression
├─ test_navigation.py                  # navigation table
├─ test_pleasure_house.py              # pleasure house
├─ test_pregnancy.py                   # pregnancy
├─ test_prisoner_narrative.py          # prisoner narrative
├─ test_project_saves.py               # project saves
├─ test_project_state.py               # project state
├─ test_psychologist.py                # psychologist
├─ test_race.py                        # race
├─ test_rest_zone.py                   # rest zone
├─ test_rng_lcg.py                     # RNG LCG
├─ test_save_state.py                  # save state
├─ test_school.py                      # school
├─ test_self_development.py            # self development
├─ test_slave_contracts.py             # slave contracts
├─ test_strip_club.py                  # strip club
├─ test_support.py                     # support
├─ test_synergy.py                     # synergy
├─ test_tab_coverage.py                # tab coverage
├─ test_threat_analysis.py             # threat analysis
├─ test_types.py                       # types
├─ test_week_fixtures.py               # week fixtures
├─ test_week_parity.py                 # week parity
├─ test_wound.py                       # wound
└─ week_fixtures.py                    # shared fixtures
```

GUI tests never open a visible window. Each tab exposes `view_*` helpers that return
data only (rows, stats, cards), tested without Tk. A single `test_gui.py` creates a
hidden `Tk()` (`app.withdraw()`), builds the shell once and destroys it.

## Known issues to fix while wiring the gate

1. `requirements.txt` pins `flask`, `jinja2`, `python-dotenv`, `gunicorn` but **not
   `pydantic`** although `app/models/game_state.py` imports it. Add `pydantic>=2.9`
   and `pillow>=12` (or use `requirements-desktop.txt`).
2. Pydantic deprecation warnings (`class Config`, `.dict()`): switch to `ConfigDict`
   and `model_dump()`. Target: zero warnings.
3. `emporium_core/save/` is empty — logic in `save_state.py`. Create the package
   and move code (SAVE_SYSTEM_PLAN.md).

## CI (GitHub Actions, `windows-latest`)

```yaml
- uses: actions/setup-python@v5
  with: { python-version: '3.15' }
- run: pip install -r requirements-build.txt
- run: ruff check .
- run: pytest tests -q
- run: python tools/prepare_assets.py --check
- run: .\build_offline.ps1
```

Artifacts: `Emporium-<version>-win64.zip`, `smoke.log`, `pytest-junit.xml`.

## Definition of Done

- [ ] `pytest` ≥ 520 passing (493 + new UI/save/validators/parity tests), 0 warnings.
- [ ] `ruff` clean, `mypy` without new errors.
- [ ] CI green on `windows-latest`, zip artifact attached to the release.