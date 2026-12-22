# Technical status

**Phase:** 2 — Android utility integration and validation  
**Deployment intent:** Android ARM64, landscape-only  
**Playable status in this repository:** not independently verified; no release APK produced by this branch.

## Integrated source changes

- Pinned PES 2017 Xbox 360 → Android ARM64 app remains the base; upstream MainActivity, install flow, runtime loading, graphics settings, driver manager and gameplay are retained.
- Original matchday launcher resources applied to the actual app source during the build.
- All app activities are patched to fixed landscape orientation.
- FusionHUD library pinned as a separate submodule; optional in-game overlay with six layouts, size/position/lock persistence, and app-fed periodic native FPS samples.
- User-supplied data-only mod patch manager with manifest validation, per-payload/base SHA-256, path/extension checks, pre-apply backups, integrity verification and modified-target-safe restore.
- Quick Graphics supports up to six named profiles stored in app-private preferences, with save/load/delete and the existing Apply & restart handoff.
- The in-game pause menu can suspend/resume the pinned runtime's optical-flow x2 frame generation live using its documented external-files override.
- The running game can create a shareable diagnostics report with live performance stats, renderer/engine status and redacted recent logs.
- The launcher includes compact ARM64/Vulkan/x2 capability tags, and Settings has a restrained red/gold broadcast accent.
- **New session panel:** restrained black/white/red styling, smooth page transitions, D-pad focus feedback, app-level pause/resume, Main Menu return, Exit Game, staged settings, game details, diagnostics, full settings, save manager and driver manager entry points.
- **Controller utility:** the Xbox 360 page can refresh the connected USB/Bluetooth controller list without leaving the paused session.
- **Launcher icon:** supplied PES 2017 artwork is installed as legacy and adaptive launcher resources, preserving the source artwork in the legacy variant.
- **Xbox 360 controls:** new preferences default to Xbox ABXY legends; existing saved PlayStation legends remain respected. Existing Android physical gamepad mapping is retained, with connected-device details and optional START-to-app-pause.
- **Settings handoff:** full Settings, Driver Manager and Controls Editor return typed preference snapshots to the paused game process. Save & Restart forwards the complete snapshot to the launcher.
- **Save safety:** the Save Manager handoff stops the game process and waits for it to disappear before opening the existing save backup/restore screen.
- FusionHUD attribution is retained in source headers, project documentation and an in-app settings credits panel.

## Existing upstream systems retained

Device presets, render scaling, FSR, MSAA, built-in x2 frame generation, frame-rate cap, thermal/load scaling, shader prewarming/cache clear, saves backup/restore, touch/gamepad controls, driver screen, log/capture tools remain upstream-owned behavior.

## Validation gates

Latest previous CI evidence: [run 51144436969](https://github.com/worstpossibleuserlol/PES2017-Recompiled/actions/runs/51144436969) — successful pinned submodule checkout, resource/source integration, and Gradle Android app + FusionHUD Kotlin/resource compilation before the new session-panel/gamepad changes. A new CI run is required to validate this batch. Neither run can prove device-level behavior.

| Area | Required evidence | Current status |
|---|---|---|
| Submodules | Both exact pinned commits checked out recursively | Previous CI check |
| Resource overlay | Launcher ID/string/style checks and file copy verification | Previous CI check |
| Existing feature integration | Manifest/layout/source anchors and module/dependency wiring | Previous CI check |
| Session panel and preference handoff | New Kotlin integration compile and task/lifecycle checks | Awaiting CI + device tests |
| Xbox 360 touch/physical pad | Default legends, event mapping and START pause shortcut | Awaiting CI + device tests |
| Save Manager handoff | Game process stopped before save restore screen | Awaiting device test |
| Kotlin/resources | Gradle compile of app and FusionHUD dependency | Previous CI pass; new batch not yet verified |
| Native runtime | Clean ARM64 native build | Not yet run |
| Game data | Supported user-owned Europe default.xex, hashed locally | Not supplied/analysed here |
| Device | Startup, install, match render, audio, input, saves, patch restore, HUD interaction | Not run |
| Performance | Repeatable frame-time, memory, temperature and latency measurements on Mali-G610 | Not run |

## Frame-generation boundary

The pinned runtime currently exposes its own optional optical-flow x2 path. ZeroFG is not enabled as a setting; it requires host Vulkan presenter, synchronization and swapchain integration plus device-level validation. Do not report unsupported x3/x4 or vendor neural paths as available.

## Current blockers

1. The earlier Android/Kotlin integration workflow passed before the session-panel/gamepad additions. The next CI run must verify the current generated sources and resources.
2. Native ARM64 runtime build and packaging have not been reproduced by this top-level project.
3. No supported game input has been analyzed or used for a native build.
4. No physical-device launch, gameplay, pause/resume, controller mapping, save import, patch rollback or FusionHUD interaction test has been performed.
5. Mali-G610 performance and frame-generation latency/thermal costs are unknown.

## Next engineering actions

1. Run the Android integration compile and fix all generated-source/resource failures.
2. Validate Main Menu/Exit/Restart task routing, pause/resume and preference snapshots on a physical device.
3. Validate Xbox touch and physical gamepads, driver selection, and save import after the game process stops.
4. Reproduce the native ARM64 build using the supported input without committing proprietary bytes.
5. Measure baseline rendering and frame pacing before adding additional renderer-level frame-generation backends.
