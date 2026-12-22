# Testing strategy

## Automated Android integration

The CI workflow checks out the pinned PES runtime and FusionHUD submodules, validates the upstream revisions and expected source anchors, applies resource overlays, patches the workspace and runs the Gradle app/Kotlin compile. This checks Android resource resolution and the FusionHUD dependency graph, but not the native runtime or game.

## Feature validation matrix

1. **Landscape:** verify launcher, settings, installer, file browser, driver manager, patch manager and gameplay all remain landscape through rotation, resume and activity navigation.
2. **FusionHUD:** verify opt-in and opt-out, all six sizes, tap-to-cycle, drag, long-press lock, position/size persistence, stale FPS clearing and no duplicate built-in HUD.
3. **Patch manager:** verify malformed ZIP rejection, unsupported file extension rejection, path traversal rejection, SHA mismatch rejection, duplicate target rejection, successful apply, backup creation, integrity success, modified/missing-file reporting, restore refusal for a modified target before any file is changed, recovery of a missing target, rollback and rollback after an interrupted/failed application.
4. **Graphics profiles:** save six named profiles, replace one by reusing its name, reject blank/overlong names, load every value into the controls, delete profiles and verify persistence after process restart. Confirm loaded values are only applied to the game after Apply & restart.
5. **Existing app behavior:** verify game install and hash checks, driver manager, graphics settings, controller mapping, sound, saves, captures and logs are unchanged.
5. **Live frame generation:** start with the saved x2 option enabled, suspend and resume it from the pause menu, confirm the external-files override is polled live, and verify a new game run clears the previous run's override. Confirm the renderer still declines generation outside the half-refresh cadence.
6. **Diagnostics:** open Share performance report in a running match, inspect device/stats/renderer/engine/log sections, verify known game/app paths are redacted, and confirm Android's share chooser opens only after explicit confirmation.
7. **Frame-generation quality:** compare the existing x2 option off/on for frame pacing, artifacts, input latency, GPU load, heat and battery. Do not infer displayed FPS from generated frames unless the presenter reports it directly.

## Required native/device test layers

1. **Native build:** reproducible ARM64 CMake/NDK build from the pinned source.
2. **Game input:** exact supported user-owned Europe executable validated locally; proprietary bytes stay out of the repository.
3. **Graphics:** shader/resource correctness, Vulkan validation, synchronization, device-loss handling and match render.
4. **Real device:** startup, install, gameplay, audio, touch/controller input, saves, patch rollback, HUD interaction, stability and thermal behavior.
5. **Performance:** average/1%/0.1% frame times, CPU/GPU time, memory, temperatures, clocks, latency and repeatable test scenes.

## Reporting

Every report distinguishes built versus not built, tests passed versus not run, CI versus physical device, launcher versus actual gameplay, measured performance versus estimates, and existing upstream features versus new project integration.
