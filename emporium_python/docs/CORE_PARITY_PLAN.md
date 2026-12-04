# Plan: core parity (`emporium_core` ↔ TypeScript engines)

The Python port must produce the same numbers as the web client for the same input.
This document defines what "same" means, how it is measured, and the order of work.

## Inventory (measured 2026-11-30)

| Side | Count |
|---|---|
| `app/src/*Engine.ts` (+ logic `.ts`) | 106 files |
| `emporium_core/engines/*.py` | 40 files |
| `app/python_core/src/emporium_core/engines/*.py` | 35 files (older copy) |
| Ported with tests (either copy) | 40 |
| Missing entirely | arena runtime (partially in `campaign/arena_season.py`) |

The two Python copies have **drifted**: `emporium_python/emporium_core` is the
canonical copy (newer, 40 engines, has the GUI and campaign/save scaffolding).
`app/python_core/src/emporium_core` is an older snapshot (35 engines).

## Decision: one canonical copy

`emporium_python/emporium_core` is canonical. `app/python_core/src/emporium_core`
is a stale snapshot kept only for reference; `tools/sync_core.py` can refresh it
(`--check` fails on drift). The desktop app is built from the canonical copy.

## Determinism rules

1. Every engine that rolls dice takes `random: RandomFn` (`emporium_core/rng.py`
   `SeededRandom`) — the same LCG as the web `weekRandom.ts`.
2. No `random.choice`, `random.random` or `time.time()` inside engines; `uuid4` is
   allowed only for new ids and must go through `IdSource`.
3. Collection ordering is explicit: sort keys before iterating dicts.
4. Floats are compared with `math.isclose(rel_tol=1e-9)` in parity tests; money is
   integer where the TS side is integer.

## Parity harness

- `tests/parity/fixtures/<engine>/<case>.json`: `{input, seed, expected}` exported once
  from the web bundle (`app/src/*.test.ts` already builds most of these states).
- `tests/test_parity_<engine>.py` loads the fixture, runs the Python engine, compares.
- Golden week: `tests/weekFixtures.py` mirrors the 11 web fixtures — extend it
  with the campaign tick.

## Order of work

| # | Work | Why first | Status |
|---|---|---|---|
| 1 | Canonical copy = `emporium_python/emporium_core` | avoids double fixes | Done |
| 2 | `save_state.py` (`migrateCampaignState`) | everything needs state | Done |
| 3 | `campaign_week`, `campaign_script`, `campaign_goal_advance` | the weekly tick | Done |
| 4 | `calendar` (`day_calendar`, `day_calendar_tabs`) | days drive events | Done |
| 5 | `support` (`portrait`, `shared`) | used by several tabs | Done |
| 6 | `arena` runtime (`career`, `match_engine`, `weapons`, `scoreboard`) | the Arena tab | Partial |
| 7 | `security` (`threat_analysis`) + remaining engines | fill untested ports | Done |

## Definition of Done

- [x] One canonical `emporium_core`, no drift.
- [ ] ≥ 40 engines with a parity fixture, diff = 0.
- [ ] Golden week: identical treasury, week and report lines to the web build.
- [ ] All engines seeded; `grep -r "random\." emporium_core/engines` returns nothing
      except `emporium_core/rng.py`.