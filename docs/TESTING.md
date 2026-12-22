# Testing strategy

## Automated Android integration

The CI workflow checks out the pinned PES runtime and FusionHUD submodules, validates the upstream revisions and expected source anchors, applies resource overlays, patches the workspace and runs the Gradle app/Kotlin compile. This checks Android resource resolution and the FusionHUD dependency graph, but not the native runtime or game.

## Feature validation matrix

1. **Session menu and pause:** start gameplay, tap the upper-right gear, verify the app-owned overlay appears and native rendering/audio pause without opening the PES match-pause UI. Resume, Back, outside-dismiss and reopen. Repeat with the gear at upper-left.
2. **Main Menu return:** select Main Menu, verify the game process ends and the original launcher becomes visible without immediately auto-launching the game. Launch again from the launcher.
3. **Exit Game:** select Exit Game and verify the task is removed, GameService stops and the app returns to the Android launcher.
4. **Session settings:** change x2 frame generation, display refresh preference, audio, HUD and controller settings. Resume without saving to verify the staged draft is discarded; Save & Restart to verify the values persist in the new run.
5. **Cross-process settings:** from the session panel, open each Settings tab, Driver Manager and Controls Editor. Change a setting, return to the still-paused panel, and confirm the snapshot is reflected. Save & Restart and verify the same values in the next run.
6. **Save manager:** open Save Manager/Import Save. Verify the game process stops before Settings → Files appears. Back up a save, import a valid backup, reject an invalid archive, and confirm the game can start again afterward.
7. **Xbox 360 touch gamepad:** on a new preference store, verify Xbox ABXY labels and colors are the default. Exercise d-pad, both sticks, triggers, bumpers, face buttons, stick clicks and menu buttons. Verify the PlayStation legend remains selectable.
8. **Physical gamepads:** connect supported Bluetooth and USB controllers. Verify Android device enumeration, ABXY, d-pad, axes and trigger ranges. Verify the optional START-to-app-pause setting opens and closes the session panel and that controller input does not leak through the panel.
9. **Controller configuration:** toggle touch controls, physical pad input, vibration and START-to-pause; edit the touch layout; Save & Restart and verify persistence.
10. **Game details and diagnostics:** verify device/API, game path, button style and renderer/engine data are shown. Open diagnostics and confirm path redaction and explicit share confirmation.
11. **FusionHUD:** verify opt-in and opt-out, all six sizes, tap-to-cycle, drag, long-press lock, position/size persistence, stale FPS clearing and no duplicate built-in HUD.
12. **Patch manager:** verify malformed ZIP rejection, unsupported file extension rejection, path traversal rejection, SHA mismatch rejection, duplicate target rejection, successful apply, backup creation, integrity success, modified/missing-file reporting, restore refusal for a modified target before any file is changed, recovery of a missing target, rollback and rollback after an interrupted/failed application.
13. **Graphics profiles:** save six named profiles, replace one by reusing its name, reject blank/overlong names, load every value into the controls, delete profiles and verify persistence after process restart. Confirm loaded values are only applied to the game after Apply & restart.
14. **Live frame generation:** start with the saved x2 option enabled, suspend and resume it from the native pause menu, confirm the external-files override is polled live, and verify a new game run clears the previous run's override. Confirm the renderer still declines generation outside the half-refresh cadence.
15. **Existing app behavior:** verify game install and hash checks, driver manager, graphics settings, controller mapping, sound, saves, captures and logs are unchanged.

## Required native/device test layers

1. **Native build:** reproducible ARM64 CMake/NDK build from the pinned source.
2. **Game input:** exact supported user-owned Europe executable validated locally; proprietary bytes stay out of the repository.
3. **Graphics:** shader/resource correctness, Vulkan validation, synchronization, device-loss handling and match render.
4. **Real device:** startup, install, gameplay, audio, touch/controller input, saves, patch rollback, HUD interaction, stability and thermal behavior.
5. **Performance:** average/1%/0.1% frame times, CPU/GPU time, memory, temperatures, clocks, latency and repeatable test scenes.

## Reporting

Every report distinguishes built versus not built, tests passed versus not run, CI versus physical device, launcher versus actual gameplay, measured performance versus estimates, and existing upstream features versus new project integration.
