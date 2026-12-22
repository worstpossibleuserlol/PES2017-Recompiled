# Upstream resources and integration assessment

This document tracks external projects worth studying. A reference is not automatically a dependency, code import, endorsement, or claim of compatibility with PES 2017.

## Recommended references

| Project | What it provides | License stated by upstream | Proposed use here |
|---|---|---|---|
| [Xenia](https://github.com/xenia-project/xenia) | Xbox 360 emulator research project; CPU, kernel, graphics, audio, and title-compatibility implementation to study | BSD 3-Clause (verify the exact files and bundled third-party licenses before reuse) | Primary technical reference for Xbox 360 behavior and a comparison baseline. Not a native recompilation framework. |
| [Xendroid+](https://github.com/phforner0/Xendroid-Plus) | Android-focused Xbox 360 emulator project built on Xenia, with Android UI/input/driver integration | AGPL-3.0-or-later, as stated by its README; verify the exact revision and notices before any code reuse | Android integration reference and possible separate emulator-backend experiment. Do not merge or copy code until license obligations and technical compatibility are reviewed. |

Official Xenia project information: https://xenia.jp/
Xenia source and license: https://github.com/xenia-project/xenia

## Important architecture distinction

- **Recompilation** translates guest executable code into host-native code ahead of time or during a translation pipeline while preserving guest behavior.
- **Emulation** implements the guest machine/platform and executes guest code through an emulator, often with dynamic recompilation/JIT internally.
- A project based on Xenia or Xendroid+ is an **Xbox 360 emulation port**, even if it uses a JIT/recompiler internally. It must not be marketed as a standalone PES 2017 native recompile.

These projects are valuable because PES 2017's Xbox 360 edition runs on the Xbox 360 platform. They can inform platform API, CPU, GPU, audio, input, and compatibility work. They do not prove that a direct PES-specific recompile is feasible.

## Integration policy

1. Keep this repository's direct-recompilation feasibility investigation honest and separate from any emulator-based prototype.
2. Do not vendor, fork, or copy either project's code yet.
3. Before code reuse, pin an exact upstream commit and inspect its license, submodule licenses, notices, build system, Android ABI support, GPU requirements, and maintenance state.
4. Any emulator prototype must be clearly labeled as an experimental Android Xbox 360 emulator integration, not a native PES recompile.
5. Keep game executables, firmware, keys, and copyrighted game assets out of this repository. Test only with legally obtained user-provided data.
6. Do not claim PES 2017 compatibility until it has been tested with a recorded game build, device, driver, logs, and reproducible steps.

## Current decision

**Reference-only; no code imported.** Xenia is the strongest technical reference. Xendroid+ is the more directly relevant Android integration reference. A separate emulator-backend prototype may be more practical than a PES-specific recompile, but that is a distinct engineering route and must be labeled accurately.
