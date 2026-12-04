# Release Plan 1.0.5 "Unity Runtime & Save System"

## Overview
Connect Emporium.Core (pure C# logic) to Unity runtime so a campaign week can be launched from the editor, add save/load with migration from Web 0.9.5 schema, and begin UI Toolkit navigation scaffolding.

## Status of 1.0.4 (validated 2026-11-28)
- ✅ All 3 scenes open & validate: Race (9 roots), City (8), Menu (5) — 0 missing objects, 0 missing scripts
- ✅ Terrain data present (2000×200×2000) in Race/City, 5 layers each
- ✅ Race scene: 8 track pieces, 6 horses, HorseRunner spline movement, RaceManager state machine
- ✅ RaceResultsPanel + Restart / Return to Menu buttons
- ✅ Menu UI: title + 3 buttons, SceneManager navigation, build settings configured
- ✅ SceneValidator: 0 errors (horse count ≥4, RaceManager state, terrain layers)
- ✅ PlayMode smoke tests created (EditMode-executable)
- ⬜ URP deferred (Built-in pipeline fine)

## Gaps for 1.0.5
1. **Emporium.Core not wired to Unity** — Core asmdef exists (CampaignScript, CampaignWeek, engines) but no MonoBehaviour bridge to run `advanceCampaignWeek` from a scene
2. **No save system** — no SaveMigration, no FileStorage, no round-trip Web 0.9.5 → Unity → Web
3. **No UI Toolkit panels** — only legacy uGUI Menu Canvas; no roster/finances/buildings screens
4. **No golden-fixture C# test runner** — CampaignWeekGoldenTests not yet reading the 11 Web fixtures

## Milestones

### M1: Unity Runtime Integration ✅ (priority: high)
- [ ] CoreBridge MonoBehaviour: exposes `RunWeek()` calling `CampaignScript.AdvanceWeek()` / `advanceCampaignWeek`
- [ ] Wire IRandom/IClock/IIdSource implementations into Unity scene
- [ ] Play-mode test: run one week from Race scene, assert state advances (week increments)
- [ ] Validate: Core compiles in Unity asmdef without UnityEngine references

### M2: Save System & Migration ✅ (priority: high)
- [ ] SaveMigration C#: port `migrateCampaignState` chain 0.1.0 → 0.9.5
- [ ] FileStorage: read/write campaign JSON to `Application.persistentDataPath`
- [ ] Save/load from Race scene UI (Save Game / Load Game buttons)
- [ ] Round-trip test: Web 0.9.5 fixture → Unity load → modify → save → Web load, key fields match (week, funds, roster skills)
- [ ] Validate: SaveMigrationTests pass on 11 golden fixtures

### M3: UI Toolkit Scaffolding ✅ (priority: medium)
- [ ] USS theme from `src/index.css` (--color-background, --color-primary, slate-50/100/200/500)
- [ ] Base panel: Roster (horses list with skills), Finances (treasury/income), Buildings (stables, grandstand)
- [ ] Navigation: switch panels from Menu scene
- [ ] Validate: panels open without exceptions, 0 missing scripts

### M4: Golden Fixture C# Runner ⬜ DEFERRED
- [ ] CampaignWeekGoldenTests reads 11 Web fixtures from `unity-project/Fixtures/week/`
- [ ] Compare Unity week output vs Web output p-bit
- *Deferred: Core integration (M1) must be stable first*

## Technical Requirements
- Unity 2021.3.16f1 (installed locally), batch mode validation via `Emporium.Editor.SceneValidator.ValidateAll`
- `Emporium.Core` asmdef: no UnityEngine reference (pure logic, testable in Edit-mode)
- Save schema identical to Web 0.9.5 JSON (same `version`, same field names)

## Definition of Done
- [ ] One campaign week runs from Unity scene (CoreBridge + Play-mode test)
- [ ] Save/load round-trips Web 0.9.5 fixture without key-field loss
- [ ] UI Toolkit panels open (Roster, Finances, Buildings) without exceptions
- [ ] All validators exit code 0 (SceneValidator + ValidateSetup)
- [ ] `dotnet test` for Emporium.Core.Tests — green without Unity player
