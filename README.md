# PES 2017 Recompiled

A research and engineering project investigating a genuine native Android ARM64 recompilation/port of PES 2017.

> **Status: pinned upstream source + integrated matchday UI overlay.** The Android UI resources are automatically applied to the checked-out Android app during the repository's UI integration workflow. This is not yet a verified release APK or a device-tested build.

## Visual direction

The launcher is a football-game matchday screen: stadium navy, pitch-green details, broadcast red for the selected action, warm-gold accents, condensed sports typography, and original stadium/player/ball artwork. It is intentionally not an AI-style dashboard. See [docs/UI_DESIGN.md](docs/UI_DESIGN.md).

The overlay preserves the upstream launcher view IDs and existing Kotlin event wiring. The repository workflow checks out the pinned submodule, applies the UI resources directly to its Android app source, and compiles the Android launcher/resources. No manual overlay step is required for that workflow. For local development, the same integration script is available at `./tools/apply-ui-overlay.sh`.

## Engineering rules

- Preserve original game logic and behavior; do not replace the game with a remake.
- Do not disguise emulation, streaming, or a launcher as recompilation.
- Establish the exact source executable, CPU architecture, ABI, graphics API, system interfaces, and dependency set before selecting a runtime design.
- Keep proprietary game binaries, assets, keys, and copyrighted data out of this repository. Use only legally obtained user-supplied game data where applicable.
- Prefer reproducible builds, automated tests, documented evidence, and small reviewable changes.
- Never claim a feature works until it has been built and tested on a real target.

## Initial target

Android ARM64 is the intended deployment platform. The pinned upstream implementation targets the Xbox 360 Europe release of PES 2017 (`default.xex`). That exact input constraint is documented in [docs/EXISTING_IMPLEMENTATION_AUDIT.md](docs/EXISTING_IMPLEMENTATION_AUDIT.md); other editions or platform releases must not be assumed compatible.

## Upstream implementation

The PES-specific source project is [dzakyraf/pes2017-recomp](https://github.com/dzakyraf/pes2017-recomp). It uses a XenonRecomp → C++ → Android NDK pipeline. The upstream repository is pinned as a Git submodule at `vendor/pes2017-recomp` (commit `8dd109b38f875774275e259550d066cefd618da0`), not forked or copied into this repository. Its license and third-party notices remain authoritative.

See:
- [docs/EXISTING_IMPLEMENTATION_AUDIT.md](docs/EXISTING_IMPLEMENTATION_AUDIT.md) — upstream progress, game edition, licensing and known limits.
- [docs/UPSTREAM_SOURCE_AUDIT.md](docs/UPSTREAM_SOURCE_AUDIT.md) — renderer, Vulkan, Mali and frame-generation review.
- [docs/UPSTREAM_BUILD_AUDIT.md](docs/UPSTREAM_BUILD_AUDIT.md) — toolchain, dependencies, license and reproducibility review.
- [docs/ANDROID_OPTIMIZATION_PLAN.md](docs/ANDROID_OPTIMIZATION_PLAN.md) — staged performance/stability plan.
- [docs/UPSTREAM_RESOURCES.md](docs/UPSTREAM_RESOURCES.md) — related Xbox 360 and Android reference projects.
- [docs/UI_DESIGN.md](docs/UI_DESIGN.md) — matchday UI direction and integration details.

## Android optimization

The optimization plan covers repeatable profiling, graphics scaling, Mali Vulkan validation, CPU/recompiler tuning, memory/cache behavior and frame pacing. It separates upstream-reported measurements from tests still required on Mali-G610. No device-specific performance claim is made until profiling is performed.

## Planned work

1. Reproduce the clean ARM64 native build with the exact supported game input.
2. Validate startup, install flow, menu navigation, graphics, audio, input and saves on a real device.
3. Establish repeatable performance baselines, then implement and measure optimizations.
4. Track upstream issues and contribute fixes where appropriate.
5. Document any remaining compatibility gaps and build limitations.

## Repository layout

- `vendor/pes2017-recomp/` — pinned upstream Git submodule; checked out recursively by CI.
- `ui/android-res/` — Android resource overrides for the PES 2017 matchday launcher.
- `tools/apply-ui-overlay.sh` — validates the upstream launcher contract, applies the UI into the app resources and verifies copied files.
- `.github/workflows/android-ui-integration.yml` — automatically applies the overlay and compiles Android resources/Kotlin on relevant pushes and pull requests.
- `docs/UI_DESIGN.md` — visual direction, resource integration and verification status.
- `docs/TECHNICAL_STATUS.md` — current evidence and open go/no-go gates.
- `docs/ARCHITECTURE.md` — architecture decision record.
- `docs/TESTING.md` — validation strategy.
- `docs/UPSTREAM_RESOURCES.md` — external projects and integration assessment.
- `docs/EXISTING_IMPLEMENTATION_AUDIT.md` — audit of the existing PES-specific Android recompilation project.
- `docs/UPSTREAM_SOURCE_AUDIT.md` — source-level review of Vulkan, Mali, Android driver and frame generation.
- `docs/UPSTREAM_BUILD_AUDIT.md` — upstream toolchain, dependency, licensing and release reproducibility review.
- `docs/ANDROID_OPTIMIZATION_PLAN.md` — staged Android performance and stability plan.

## Verification

The Android UI integration workflow verifies that the pinned app still exposes the required menu IDs, strings and style, applies all overlay resources, and compiles the launcher Kotlin/resource pipeline. That check does not compile the native runtime, package a signed APK, or test rendering/gameplay on a phone. No proprietary game executable or game assets are committed.
