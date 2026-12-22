# PES 2017 Recompiled

A research and engineering project investigating a genuine native Android ARM64 recompilation/port of PES 2017.

> **Status: bootstrap / feasibility audit.** This repository is not yet a playable port, emulator, compatibility layer, or APK. No original executable has been analyzed and no runtime compatibility has been demonstrated.

## Engineering rules

- Preserve original game logic and behavior; do not replace the game with a remake.
- Do not disguise emulation, streaming, or a launcher as recompilation.
- Establish the exact source executable, CPU architecture, ABI, graphics API, system interfaces, and dependency set before selecting a runtime design.
- Keep proprietary game binaries, assets, keys, and copyrighted data out of this repository. Use only legally obtained user-supplied game data where applicable.
- Prefer reproducible builds, automated tests, documented evidence, and small reviewable changes.
- Never claim a feature works until it has been built and tested on a real target.

## Initial target

Android ARM64 is the intended deployment platform. The source platform and executable variant are **not yet fixed**. The first milestone is to identify and characterize the exact PES 2017 build to be supported. A recompilation pipeline cannot be responsibly designed before that evidence exists.

## Existing implementation audit

A PES 2017-specific Xbox 360 → Android ARM64 recompilation project already exists: [dzakyraf/pes2017-recomp](https://github.com/dzakyraf/pes2017-recomp). Its public documentation reports an XenonRecomp → C++ → Android NDK pipeline and partial on-device gameplay. See [docs/EXISTING_IMPLEMENTATION_AUDIT.md](docs/EXISTING_IMPLEMENTATION_AUDIT.md) for the reported progress, unresolved items, exact supported game edition, licensing implications, and the limits of what we independently verified. We have not forked, imported, built, or tested that code.

The source-level follow-up is in [docs/UPSTREAM_SOURCE_AUDIT.md](docs/UPSTREAM_SOURCE_AUDIT.md). It reviews the upstream Vulkan renderer, Android driver path, device tiers, and frame-generation caveats. It confirms that the custom Turnip path is Adreno-oriented; Mali-G610 must use the system Vulkan driver as its baseline. This remains a source audit, not a Mali device test.

The build/dependency review is in [docs/UPSTREAM_BUILD_AUDIT.md](docs/UPSTREAM_BUILD_AUDIT.md). It records the pinned Android toolchain and vendored dependencies, the exact game-input requirement, GPL-3.0-only licensing, and a reproducibility concern: the public v0.2.0 release notes describe an APK built with uncommitted source changes.

## Android optimization

See [docs/ANDROID_OPTIMIZATION_PLAN.md](docs/ANDROID_OPTIMIZATION_PLAN.md) for a staged plan covering repeatable profiling, graphics scaling, Mali Vulkan validation, CPU/recompiler tuning, memory/cache behavior, and frame pacing. It explicitly separates upstream-reported results from tests still required on Mali-G610. No optimization code has been imported or claimed as working.

## Upstream research

See [docs/UPSTREAM_RESOURCES.md](docs/UPSTREAM_RESOURCES.md) for an assessment of Xenia and Xendroid+. They are valuable Xbox 360 and Android-emulation references, but an implementation based on either would be an **emulator port**, not a standalone PES-specific native recompile. No upstream code has been imported.

## Planned work

1. Inspect and reproduce the existing PES-specific upstream build.
2. Audit its source, dependency revisions, licensing, and current issue/PR state.
3. Verify the exact supported game executable and its region constraints.
4. Run a reproducible Android ARM64 build and validate on a real device.
5. Establish repeatable performance baselines, then implement and measure optimizations.
6. Document gaps in rendering, audio, input, filesystem, threading, timing, and gameplay.
7. Only then decide whether to contribute upstream, maintain a compliant derivative, or continue independent work.

## Repository layout

- `docs/TECHNICAL_STATUS.md` — current evidence, unknowns, and go/no-go gates.
- `docs/ARCHITECTURE.md` — architecture decision record.
- `docs/TESTING.md` — validation strategy.
- `docs/UPSTREAM_RESOURCES.md` — external projects and integration assessment.
- `docs/EXISTING_IMPLEMENTATION_AUDIT.md` — audit of the existing PES-specific Android recompilation project.
- `docs/UPSTREAM_SOURCE_AUDIT.md` — source-level review of Vulkan, Mali, Android driver, and frame-generation behavior.
- `docs/UPSTREAM_BUILD_AUDIT.md` — upstream toolchain, dependency, licensing, and release reproducibility review.
- `docs/ANDROID_OPTIMIZATION_PLAN.md` — staged Android performance and stability plan.
- `third_party/README.md` — dependency and licensing policy.

## Current verification

Only repository bootstrap and documentation are complete. There is no compiled runtime, game executable, APK, or gameplay test result in this repository. The upstream project's reported results have not been independently reproduced here.
