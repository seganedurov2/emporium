# Plan: state, save system and the core packages

The engines are ported, and most core packages are now populated. This plan
tracks what remains so the desktop app works on real campaigns.

## Current state (measured 2026-11-30)

| Package under `emporium_core/` | Content |
|---|---|
| `engines/` | 40 `.py` files — all ported |
| `calendar/` | `day_calendar.py`, `day_calendar_tabs.py` — ported |
| `support/` | `portrait.py`, `shared.py` — ported |
| `security/` | `threat_analysis.py` — ported |
| `campaign/` | `campaign_script.py`, `campaign_goal_advance.py`, `campaign_persistence.py`, `arena_season.py` — ported |
| `save/` | **empty directory** (no `__init__.py`) |
| `arena/` | `types.py` + runtime (career, match_engine, weapons, scoreboard) |

Save logic currently lives in `emporium_core/save_state.py` (≈660 lines, ports
`migrateCampaignState`) and is called from
`emporium_core/project/desktop/service.py` (`save`, `load`, `_slot_path`).

## State model

`Campaign` (in `emporium_core/project/desktop/service.py:155`) is the single source
of truth:

```
name, week, funds, reputation, is_bankrupt,
roster, market_pool, employees, employee_candidates, hiring_slots,
auxiliary_buildings, last_weekly_report, weekly_reports, log, …
```

One mutable object, passed to pure engine functions; the UI never mutates it directly —
it calls `CampaignService` methods (`new_game`, `next_week`, `save`, `load`).

## Save format

- JSON, one file per slot: `%APPDATA%\Emporium\saves\slot_XX.json`.
- Top-level keys mirror the TS schema (`version`, `week`, `funds`, `roster`, …) so the
  web export/import stays compatible.
- Atomic write: `slot_XX.json.tmp` → `os.replace`, previous file rotated to `.bak1`
  (implemented in `service.py:583`).
- `save_manager.json` keeps slot metadata (name, week, funds, updated_at).
- Reading a broken file never crashes the app: `load()` returns
  `(False, "Повреждённое сохранение")` and the UI offers «Скачать копию».

## Migration

`save_state.py` ports the chain `0.1.0 → 1.0.5` from `migrateCampaignState`:
unknown enum values → defaults, missing lists → `[]`, NaN/Infinity → 0, duplicate ids →
deduplicated, out-of-range numbers clamped. Every step is idempotent and covered by a
fixture test.

## What the Flask port does today (and what replaces it)

`app/models/game_state.py` + `app/services/game_service.py` keep a `city_economy` dict,
`market_demand`, three venue dicts and an employee list — roughly 8 % of `Campaign`.
They are replaced, not extended:

| Flask today | Desktop v2.0.0 |
|---|---|
| `GameState.city_economy.funds` | `Campaign.funds` |
| `GameState.pleasure_house/strip_club/beauty_salon` | venue engines + roster `assigned_venue` |
| `GameState.characters` | `market_pool` |
| `app/engines/save_state.py` (10 JSON files in `~/.emporium`) | `emporium_core/save_state.py` in `%APPDATA%\Emporium\saves` |
| `GameService.advance_week` (wages + market decay only) | `CampaignService.next_week` (full tick) |

Keep `app/` as a legacy read-only viewer; the desktop app never imports it.

## Weekly tick (`CampaignService.next_week`, service.py:465)

1. day/calendar tick (`calendar`), weather and date;
2. building upkeep and staff wages (`buildings`, `employees`);
3. venue income (`pleasure_house`, `strip_club`, `beauty_salon`);
4. market decay and prices (`market_economy`);
5. hospital, rest zone, exhaustion, wound, pregnancy;
6. contracts, caravans, auctions, slave market;
7. campaign script act/goal advance, expansion events;
8. build `WeeklyReport`, append to `weekly_reports`, update `funds`;
9. autosave if enabled.

Each step is a separate function with its own test; the tick itself is tested by a
golden fixture (same seed + same state → same report).

## Definition of Done

- [ ] `emporium_core/save/` package created with `save_slot`, `load_slot`, `list_saves`,
      `migrate` (currently in `save_state.py`).
- [x] `emporium_core/campaign/` implements `advance_week`, `advance_goal`, `script_state`.
- [x] `calendar`, `support`, `security` packages ported with tests.
- [x] 10-slot save UI in the desktop app reads/writes these files.
- [ ] One campaign survives: new game → 20 weeks → save → restart → load → 1 more week.
- [ ] `pytest` green, no warnings from the new packages.