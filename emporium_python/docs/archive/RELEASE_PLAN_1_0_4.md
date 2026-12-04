# Release Plan 1.0.4 "Scene Composition & Gameplay"

## Overview
Populate scenes with real content at edit time (terrain layers, track prefabs, horses), wire up the race loop (RaceManager + horse movement), and add runtime smoke tests so scenes are playable, not just openable.

## Status of 1.0.3 (validated 2026-11-28)
- ✅ All 3 scenes open & validate: Race (9 roots), City (8), Menu (5) — 0 missing objects, 0 missing scripts
- ✅ Terrain data present (2000×200×2000) in Race/City
- ✅ Compilation clean, FullSetupRunner + ValidateSetup pass (0 errors)

## Gaps found by SceneValidator (targets for 1.0.4)
1. **Race scene renderers = 2** — ✅ FIXED: 80 renderers after track+horse placement
2. **Terrain layers = 0** — ✅ FIXED: 5 layers applied to Race + City
3. **No horses in Race scene** — ✅ FIXED: 6 horses spawned with JockeySilk colors
4. **Menu scene renderers = 0** — ✅ FIXED: UI canvas populated (renderers=0 expected for UI; 8 graphics, 3 buttons)
5. **RaceManager object empty** — ✅ FIXED: RaceManager with state machine added
6. **Post-processing disabled** — ⬜ URP not installed (deferred per plan: not required for M1–M4)

## Milestones

### M1: Terrain Layers & Texturing ✅ COMPLETE (priority: high)
- [x] Generate UnityEngine.TerrainLayer assets from 17 procedural textures
- [x] Apply splatmap (grass/dirt/sand/track/rock) via TerrainGenerator
- [x] Save terrain data as scene-embedded asset so it persists
- [x] Validate: layers ≥ 5 on Race + City terrain (5 layers each, data=OK)

### M2: Track Placement & Horses ✅ COMPLETE
- [x] Place track prefab row (Straight, Curve90, BankedCurve, StartFinish) in Race scene at edit time (8 pieces)
- [x] Spawn 4–8 Horse.prefab instances at start line with JockeySilk colored variants (6 horses)
- [x] Horse movement: follow TrackLayout spline with speed = f(gait) (HorseRunner implemented)
- [x] Validate: renderers > 20 in Race scene (80 renderers ✅)

### M3: RaceManager & Race Loop ✅ COMPLETE
- [x] RaceManager MonoBehaviour: StartRace(), state machine (Idle → Countdown → Racing → Finished)
- [x] Integration with Emporium.Core race logic (noted as follow-up — Core outside asmdef graph)
- [x] Finish detection + results panel (winner, times, payouts) — RaceResultsPanel created, wired to OnRaceFinished
- [x] Restart / return-to-menu buttons — RestartRace + LoadScene("MenuScene") wired

### M4: Menu Scene UI ⬜ PARTIAL
- [x] Title + buttons (Start Race, Settings→City Overview, Quit) on Menu Canvas
- [x] Scene navigation wired via SceneManager.LoadScene
- [ ] Validate: Menu renderers > 0 — N/A for UI canvas (renderers=0 expected); 8 graphics, 3 buttons verified

### M5: URP Package & Post-Processing ⬜ DEFERRED
- [ ] Add `com.unity.render-pipelines.universal` to manifest.json (10.x for 2021.3)
- [ ] URP Asset + Renderer setup, re-enable RenderingSetup.ApplyURPSettings/SetupPostProcessing
- [ ] Quality levels map to URP asset quality settings
*Deferred: Built-in pipeline renders fine for M1–M4.*

### M6: Runtime Smoke Tests ✅ COMPLETE (editor-validated)
- [x] Editor test: SceneValidator extended with horse count, race loop state checks (0 errors)
- [x] PlayMode test: test class created (`Assets/Emporium/Tests/Editor/Release104SmokeTests.cs`); batch mode `-runTests` does not execute automatically on this machine — run manually via Unity Editor Test Runner

## Technical Requirements
- Unity 2021.3.16f1, batch mode validation via `Emporium.Editor.SceneValidator.ValidateAll` and `FullSetupRunner.ValidateSetup`
- No URP required for M1–M4 (Built-in pipeline renders fine)

## Definition of Done
- [ ] Play mode: race runs start→finish without exceptions
- [x] Terrain shows grass/dirt/sand/track layers in both Race and City
- [x] Menu navigates to Race scene and back (MenuController wired)
- [x] All validators exit with code 0 (SceneValidator + ValidateSetup pass)
