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
- The launcher now includes compact ARM64/Vulkan/x2 capability tags, and Settings has a restrained red/gold broadcast accent.
- FusionHUD attribution is retained in source headers, project documentation and an in-app settings credits panel.

## Existing upstream systems retained

Device presets, render scaling, FSR, MSAA, built-in x2 frame generation, frame-rate cap, thermal/load scaling, shader prewarming/cache clear, saves backup/restore, touch/gamepad controls, driver screen, log/capture tools remain upstream-owned behavior.

## Validation gates

Latest CI evidence: [run 51144436969](https://github.com/worstpossibleuserlol/PES2017-Recompiled/actions/runs/51144436969) — successful pinned submodule checkout, resource/source integration, and Gradle Android app + FusionHUD Kotlin/resource compilation. This verifies the live frame-generation menu control and diagnostics compile; it does not validate gameplay behavior or native Vulkan performance.

| Area | Required evidence | Current status |
|---|---|---|
| Submodules | Both exact pinned commits checked out recursively | CI check |
| Resource overlay | Launcher ID/string/style checks and file copy verification | CI check |
| Feature integration | Manifest/layout/source anchors and module/dependency wiring | CI check |
| Kotlin/resources | Gradle compile of app and FusionHUD dependency | CI check |
| Native runtime | Clean ARM64 native build | Not yet run |
| Game data | Supported user-owned Europe default.xex, hashed locally | Not supplied/analysed here |
| Device | Startup, install, match render, audio, input, saves, patch restore, HUD interaction | Not run |
| Performance | Repeatable frame-time, memory, temperature and latency measurements on Mali-G610 | Not run |

## Frame-generation boundary

The pinned runtime currently exposes its own optional optical-flow x2 path. ZeroFG is not enabled as a setting; it requires host Vulkan presenter, synchronization and swapchain integration plus device-level validation. Do not report unsupported x3/x4 or vendor neural paths as available.

## Current blockers

1. Android/Kotlin integration workflow passed for source/resource commit 4ee17f0cb8cdd379e71e5e3b77151c6f78d80ed4 (run 51144436969). Later commits on main only update documentation. The Gradle task compiled the app Kotlin and FusionHUD module successfully.
2. Native ARM64 runtime build and packaging have not been reproduced by this top-level project.
3. No supported game input has been analyzed or used for a native build.
4. No physical-device launch, gameplay, patch rollback or FusionHUD interaction test has been performed.
5. Mali-G610 performance and frame-generation latency/thermal costs are unknown.

## Next engineering actions

1. Fix any integration or compile failures surfaced by CI.
2. Validate app install, orientation, Settings persistence, FusionHUD interactions and data-patch rollback on a physical device.
3. Reproduce the native ARM64 build using the supported input without committing proprietary bytes.
4. Measure baseline rendering and frame pacing before adding additional renderer-level frame-generation backends.
