# Emporium Changelog

## Unreleased

### Android 15 client (Kivy)
- New `mobile/` package: command centre, weekly report, roster/market, venues,
  cash desk, save slots and a «Ещё» list for sections that stay on Windows.
- `main.py` is now the Kivy entry point and no longer imports `tkinter`; it
  reuses the headless `CampaignService`, so the weekly economy is identical.
- Saves are written to the app-private folder through `mobile/storage.py`
  (Android has no `%APPDATA%`).
- `buildozer.spec`: API 35, `arm64-v8a`, `minSdk 24`, Kivy only (pydantic and
  cryptography dropped), 186 MB web portraits excluded.
- `.github/workflows/android.yml` builds a debug APK on Ubuntu and uploads it
  as the `emporium-android-debug` artifact.

### Documentation reorganisation (Windows 11)
- `docs/` trimmed to 9 actual Win11 plans + `CHANGELOG.md` + `INDEX.md` + new
  `WINDOWS11_USER_GUIDE.md` (installation, launch, saves, DPI, hotkeys, build).
- 46 archive files (release plans 0.x, `PLAN_PYTHON_PORT`, `UNITY_PORT_PLAN`,
  `WEB_MIGRATION_INVENTORY`, `RACE_PLAN`, `RC_0.9.0_RUN_REPORT`, changelogs
  `APOCALYPTIC_WORLD`, safety/ops docs) moved to `docs/archive/`.
- 68 `.py` wrapper modules removed; only `docs/__init__.py` (rewritten with
  `archive/` support) and `docs/__main__.py` kept.
- `INDEX.md` synchronised with actual root scripts (`launch_emporium.bat/.ps1`,
  `build_offline.ps1/.cmd`, `main.py`, `emporium.spec`).
- All 9 Win11 plans updated to reflect measured code state: 40 engines,
  17 implemented tabs + 24 placeholders, `console=False` spec, `build_offline.ps1`
  as the real build script, `save/` still empty (logic in `save_state.py`).

### Title screen
- «Продолжить кампанию» / «Новая игра» replace the two identical «Emporium»
  buttons; the continue button looks in all four slots, shows the campaign name,
  slot and week, and says so when no save exists
  (logic in `app/src/titleScreen.ts`, covered by `titleScreen.test.ts`)
- Subtitle version comes from `__APP_VERSION__` instead of a hardcoded `v1.0.2`
- Multiplayer room name is validated (1–32 chars, `[A-Za-z0-9_-]`), marked BETA,
  and the missing-hub case is stated instead of silently opening a room
- «Установить приложение» is always shown until installed and falls back to
  manual browser instructions when no install prompt was captured

### Deployment
- The live site is `https://seganedurov.github.io/`
  (`seganedurov/seganedurov.github.io`, branch `main`)
- `pages-site/` restaged from the v1.0.2 build; `app/tools/publish-pages-site.mjs`
  now publishes it there without a local clone (`PAGES_REPO` / `PAGES_BRANCH`)
- Custom domain dropped: no `CNAME` in `pages-site/`, `app/public/` or `dist/`
- `app/DEPLOYMENT.md` rewritten for the real hosting, including the credential
  requirement (the repo belongs to `seganedurov`, the machine is logged into
  `seganedurov2`, which is read-only)

---

## v1.0.2 — 2026-11-23

### Version Sync
- Updated all 63 Godot engine projects (`emporium-app-*`) from `0.1.0` to `1.0.2`
- Frontend `app/package.json` already at `1.0.2`
- In-game version display now shows `v1.0.2 Web` in footer and title screen

### UI Updates
- Title screen: "Глобальная стратегия и торговая симуляция v1.0.2"
- Footer badge: "Emporium Web Edition v1.0.2 Web"

### Deployment
- Production web build via `npm run build:web`
- Deployed to GitHub Pages (`gh-pages` branch); the custom domain mentioned here
  was later dropped — see *Unreleased*

### Build
- Vite 8.3.5 + Rolldown bundler
- React 19 + TypeScript 6 + Tailwind 4
- Code-split chunks (vendor, react-vendor, three-stdlib, game-engines, etc.)

---

## v1.0.1 — (unreleased / internal)

### Fixes
- Version drift between frontend and Godot engines resolved
- Hardcoded `v0.9.5` in footer replaced with build-time injection

---

## v1.0.0 — (unreleased / internal)

### Major
- Migration to React 19, TypeScript 6, Vite 8
- Actor-based game state architecture
- 63 modular Godot engine projects mirroring TS engines
- Capacitor Android support

### Features
- Venue tabs: Pleasure House, Strip Club, Beauty Salon, Security Service
- City economy, caravans, capture ops, auction house
- Hospital, rest zone, boiler house, warehouse mezzanine
- Meta-progression, achievements, prestige
- Campaign script with acts and events

---

## v0.90b — 2026-11-07 (in-game version)

### Features
- Night exploration system (torches, lanterns, headlights)
- NPC personality traits affecting work/skills/happiness
- Strip poker mini-game
- Night school for adult guests
- Feral NPC language recovery
- Allied settlement leader overnight visits
- Breeder mechanics (high relationship, low submission)
- Sickness outbreak event
- Gone in the night event
- Loyalty trial event
- Blair storyline expansions (bounty, mother, house rules, school date)
- Library events
- Cheat menu improvements
- Achievement hints

### Fixes
- Virgin guests now agree to sex at relationship 70+ and 5+ orgasms
- Feral NPCs assignable to Milk Barn
- Nightclub manager persistence
- Skip week confirmation
- Blair wedding/family data fixes
- Base attack 60-day delay working
- Custom portrait validation
- Nursery request timing
- Basement pregnancy stats
- Allied settlement call-for-help fixes
- Garage fuel consumption

---

*Generated 2026-11-23*