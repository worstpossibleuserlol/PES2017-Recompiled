# Technical status

**Phase:** 1 — pinned upstream integration and Android UI validation  
**Deployment intent:** Android ARM64  
**Playable status in this repository:** Not independently verified; no APK produced by this project branch.

## Facts established

- This repository pins the existing PES 2017 Xbox 360 → Android ARM64 recompilation source as a Git submodule.
- The upstream app contains an Android launcher, Kotlin activity wiring, install flow, settings, driver management and native runtime integration.
- The upstream-supported input is the Xbox 360 Europe release's `default.xex`; other regions/platform editions must not be assumed compatible.
- The branch contains a custom PES 2017 matchday resource overlay with landscape and portrait layouts.
- The Android UI integration workflow applies the overlay to the pinned app source and compiles the Android launcher/resource pipeline.
- No proprietary game executable, assets, symbols or user game data are committed here.

## Required evidence before claiming a playable build

| Area | Required evidence | Gate |
|---|---|---|
| Source | Exact pinned upstream commit and dependency revisions | Reproducible checkout |
| Android UI | Overlay contract checks and Gradle resource/Kotlin compilation | Launcher compiles |
| Native runtime | Clean ARM64 native build from the pinned source | Native library builds |
| Game data | Supported user-owned game input, hashed locally and not committed | Installer accepts input |
| Device | Startup, install, match render, audio, input, saves and thermal behavior | Real-device validation |
| Performance | Repeatable frame-time, memory and temperature measurements | Mali-G610 baseline |

## Non-negotiable distinction

A launcher or UI compiling successfully does not prove that the native runtime builds or that a match is playable. Do not report a successful APK, native build, or gameplay test without the corresponding evidence.

## Current blockers

1. No APK from this repository branch has been packaged or installed.
2. No clean native build has been completed from the pinned source in this environment.
3. No supported game input has been analyzed or supplied to the build process.
4. No physical-device gameplay validation or Mali-G610 profiling has been performed.

## Next engineering actions

1. Run and inspect the Android UI integration workflow.
2. Reproduce the ARM64 native build using the exact supported input and upstream build procedure.
3. Verify match rendering, sound, input and saves on a real device.
4. Establish the Mali-G610 performance baseline before tuning.
