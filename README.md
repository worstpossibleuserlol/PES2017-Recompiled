# PES 2017 Recompiled

A research and engineering project for a genuine native Android ARM64 recompilation/port of PES 2017.

> **Current state:** the pinned upstream Android app is integrated through an automated source patch step. The branch adds a fixed-landscape matchday launcher, an app-level in-game session panel with a matte-black, white-text controller UI, D-pad navigation and smooth page transitions, Xbox 360-style touch controls and physical gamepad support, optional FusionHUD telemetry, asset-only patch management, six saved Quick Graphics profiles, live x2 frame-generation control, and shareable diagnostics. Android source/resource compilation previously passed CI run [#51144436969](https://github.com/worstpossibleuserlol/PES2017-Recompiled/actions/runs/51144436969); the new session panel/gamepad changes still require their own CI and device validation. No native runtime build or release APK is claimed.

## Visual direction

A football-game matchday interface: stadium navy and charcoal, pitch green, broadcast red, warm gold, condensed sports typography, and original stadium/player/ball decoration. It is deliberately not an AI dashboard. All app activities are locked to landscape.

## Useful built-in features retained

The pinned Android app already provides device presets, internal/render scaling, FSR, MSAA, FPS limits, thermal/load quality scaling, optional crowd rendering, shader prewarming, shader-cache/log cleanup, save backup/restore, controller remapping, a graphics-driver screen, logs and capture bundles. This project keeps those upstream systems rather than replacing them with duplicate controls.

## New optional features

- **Session control panel:** a medium-size settings gear sits at the upper-right by default. Tapping it pauses the native game runtime at the app level, independently of PES's own in-game pause menu. It offers Resume, Main Menu, Exit Game, session settings, Xbox 360 controls, game details, diagnostics, full settings, driver import, controller layout editing and save management. The gear can be moved to the upper-left.
- **Xbox 360 gamepad:** new installs use the Xbox ABXY legends and classic colored face buttons on the touch controller. Android-compatible Bluetooth/USB gamepads use the existing native input bridge for buttons, d-pad, sticks and triggers. The session panel can show connected controllers and optionally map the controller START button to the app-level pause panel.
- **Safe settings handoff:** session settings can be staged and applied with Save & Restart. Full Settings, driver management and control editing return a preference snapshot across Android's separate launcher/game processes. Save restore is opened only after the game process stops, so live saves are not replaced beneath the running runtime.
- **FusionHUD:** opt-in in-game performance overlay with six layouts (Full, Tiles, Pill, Minimal, Mega, Bar), drag positioning, long-press lock, persisted size/position and CPU/GPU/system telemetry. It replaces the simpler built-in HUD while active and can be disabled under Settings → Performance. FPS comes from native periodic statistics, so percentile lows are sampled-rate estimates rather than per-present frame-time data.
- **Data patch manager:** accepts user-supplied ZIP packs with a patch.json manifest, per-payload and per-target base SHA-256 checks, path validation, staging, original-file backups and rollback. It permits known game-data/asset extensions only; executables and default.xex are blocked. One pack can be active at a time. A one-tap integrity check hashes installed files, and restore refuses to overwrite files that have changed since patch installation.
- **Saved graphics profiles:** save, load and delete up to six named Quick Graphics configurations locally; loading updates the controls and uses the existing Apply & restart flow.
- **Live x2 frame-generation control:** suspend/resume the supported optical-flow x2 backend from the in-game pause menu without changing the saved next-run preference.
- **Shareable diagnostics:** generate a player-approved report with live stats, renderer/engine details and recent logs; known game/app paths are redacted before the Android share sheet opens.
- **Landscape lock:** launcher, settings, file, driver, patch and gameplay activities stay in landscape.

See [Session menu and Xbox 360 gamepad](docs/SESSION_MENU_AND_XBOX_GAMEPAD.md), [FusionHUD integration](docs/FUSIONHUD_INTEGRATION.md), [patch-pack format and safety](docs/MOD_PATCH_PACKS.md), and [frame-generation status](docs/FRAME_GENERATION_BACKENDS.md).

## Session menu and save management

The gear button is an app-owned overlay. It pauses the renderer and game audio through the existing native pause bridge; it does not invoke the title's in-match pause flow. **Main Menu** returns to the existing launcher and suppresses automatic relaunch for that return. **Exit Game** ends the task and game process. **Save Manager** hands control back to the launcher and waits for the game process to stop before opening Settings → Files, where the existing save import/restore and backup options live.

Session switches are staged until Save & Restart. Full graphics, controls, advanced and files settings continue using the existing app Settings screens; the game process receives their snapshot when those screens close. The Save Manager is a deliberate stop-and-return flow because replacing save files while the game writes them would be unsafe.

## Frame generation

The existing upstream runtime has one optional built-in optical-flow x2 path (30 rendered FPS to a 60 Hz presentation target). ZeroFG is documented as a candidate, not a working switch: its presenter requires significant Vulkan queue/swapchain/synchronization integration and Mali-G610 validation before it can safely be exposed. This app will not show fake x3/x4 or vendor-specific options that are not implemented.

## Upstream source

The PES-specific source project is [dzakyraf/pes2017-recomp](https://github.com/dzakyraf/pes2017-recomp), pinned at vendor/pes2017-recomp commit 8dd109b38f875774275e259550d066cefd618da0. It targets the Xbox 360 Europe release's default.xex; other editions/platforms are not assumed compatible.

[FusionHUD](https://github.com/The412Banner/FusionHUD) is pinned as a separate submodule at vendor/fusionhud commit 0d05bb950e0ef6fd47308c382bd3d22b5c180a88. Its GPL-3.0 license and additional §7(b) attribution are preserved in [docs/FUSIONHUD_INTEGRATION.md](docs/FUSIONHUD_INTEGRATION.md), source headers and in-app settings credits.

## Build integration

The upstream runtime is the actual game engine for this project, not a reference or a replacement implementation. The repository pins `dzakyraf/pes2017-recomp` and applies the project-owned Android UI/features on top of its Android app.

**Inspect and build from your own Xbox 360 ISO (including multi-region-labelled images):**

~~~bash
git submodule update --init --recursive
./tools/build-from-iso.sh --inspect "/absolute/path/to/Pro Evolution Soccer 2017 (USA, Europe) (En,Mx,Cl,Ar).iso"\n# If the reported SHA-256 is the supported Europe/PAL executable:\n./tools/build-from-iso.sh "/absolute/path/to/Pro Evolution Soccer 2017 (USA, Europe) (En,Mx,Cl,Ar).iso"
~~~

The script ignores the ISO filename, extracts it, locates `default.xex`, and checks its SHA-256 against the exact Europe/PAL executable expected by the pinned upstream runtime. The inspection mode reports the hash without building. A different executable needs its own recompiler profile; it is not made compatible by changing the allowlist. Full instructions are in [docs/APK_BUILD_REQUIREMENTS.md](docs/APK_BUILD_REQUIREMENTS.md). It requires `extract-xiso`, CMake, Ninja, Clang, Python 3, JDK 17, Android SDK 35 and NDK 28.2. Full instructions and the output APK path are in [docs/APK_BUILD_REQUIREMENTS.md](docs/APK_BUILD_REQUIREMENTS.md).

The normal GitHub Actions workflow validates the Android source integration and the ISO build script's shell syntax. It does not receive or store the user's ISO. Game data and generated PPC translations remain outside version control.

For UI-only local development, run:

~~~bash
./tools/apply-ui-overlay.sh
~~~

The overlay modifies only the local working tree under `vendor/pes2017-recomp`; it does not push changes to the upstream repository.

## Repository layout

- vendor/pes2017-recomp/ — pinned PES recompilation source.
- vendor/fusionhud/ — pinned FusionHUD library source.
- ui/android-res/ — matchday resources and patch-manager screen.
- upstream-overlay/java/ — project-owned session panel, patch manager, diagnostics, graphics-profile and frame-generation helper sources.
- tools/apply-ui-overlay.sh — validates and copies resources, then invokes the source integration step.
- tools/integrate-upstream-android.py — adds the module/dependencies, session navigation, settings handoff, controller behavior, runtime HUD wiring, patch manager and landscape policy to the pinned workspace.
- .github/workflows/android-ui-integration.yml — automated Android/Kotlin compile check.
- docs/ANDROID_OPTIMIZATION_PLAN.md — staged performance and stability plan.
- docs/UPSTREAM_SOURCE_AUDIT.md — renderer, Vulkan, Mali and frame-generation review.
- docs/UPSTREAM_BUILD_AUDIT.md — toolchain, dependencies, licensing and release reproducibility.
- docs/FUSIONHUD_INTEGRATION.md — overlay behavior, limitations and required attribution.
- docs/MOD_PATCH_PACKS.md — user patch format and safety rules.
- docs/SESSION_MENU_AND_XBOX_GAMEPAD.md — app-level pause panel, navigation, settings handoff and controller behavior.
- docs/FRAME_GENERATION_BACKENDS.md — available backend and ZeroFG integration gates.
- docs/UPSTREAM_ANDROID_INTEGRATION.md — source patch architecture.
- docs/TECHNICAL_STATUS.md — current evidence and open validation gates.

## Verification boundary

The Android workflow compiles the Android resource/Kotlin pipeline (including the FusionHUD module) after applying the overlay. It does not compile the native game library, package a signed APK, verify a proprietary game input, or test graphics/gameplay on a physical phone. No PES executable, game assets or APK are committed.
