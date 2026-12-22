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

## Upstream research

See [docs/UPSTREAM_RESOURCES.md](docs/UPSTREAM_RESOURCES.md) for an assessment of Xenia and Xendroid+. They are valuable Xbox 360 and Android-emulation references, but an implementation based on either would be an **emulator port**, not a standalone PES-specific native recompile. No upstream code has been imported.

## Planned work

1. Source-build and executable-format inventory.
2. CPU instruction and ABI feasibility report.
3. Platform API and graphics pipeline inventory.
4. Runtime architecture decision with evidence and alternatives.
5. Minimal executable bring-up and deterministic test harness.
6. Rendering, audio, input, filesystem, threading, and timing compatibility.
7. Android packaging, device profiling, and compatibility matrix.
8. Gameplay validation against the original build.

## Repository layout

- `docs/TECHNICAL_STATUS.md` — current evidence, unknowns, and go/no-go gates.
- `docs/ARCHITECTURE.md` — architecture decision record (to be populated after audit).
- `docs/TESTING.md` — validation strategy.
- `docs/UPSTREAM_RESOURCES.md` — external projects and integration assessment.
- `third_party/README.md` — dependency and licensing policy.

## Current verification

Only repository bootstrap and documentation are complete. There is no compiled runtime, game executable, APK, or gameplay test result yet.
