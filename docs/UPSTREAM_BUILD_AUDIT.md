# Upstream build, dependency and release audit

Audit target: `dzakyraf/pes2017-recomp`, default branch `main`, inspected on 2026-12-22. This is a source/configuration review only. No clone, dependency fetch, compilation, APK signing, install, or device test was performed.

## Build requirements confirmed from source

- Host: macOS or Linux with CMake, Ninja, Clang, Python 3.10+, Git and Android NDK.
- Android toolchain: NDK `28.2.13676358`, SDK platform 35 / compile SDK 35, JDK 17, Gradle wrapper 8.11.1, Android Gradle Plugin 8.7.3, Kotlin 2.0.21.
- Android output: `arm64-v8a` only, minimum Android API 26, native C++20 runtime.
- Native build: XenonRecomp and XenonAnalyse are built first; the source executable is transformed into a PE image, switch tables and helper metadata are generated, then PPC translation units are generated and compiled into `libpes17.so`. Gradle packages the Android app.
- The full build requires the exact supported game executable as input. The upstream build script expects `default.xex` in the supplied game folder. This repository does not contain that proprietary game executable.

## Dependencies and licensing

- XenonRecomp is vendored, with upstream revision `ddd128bcca99fe8bfbb99bea583c972351fa6ace` and local modifications documented in its `UPSTREAM.md`.
- The vendored XenonRecomp tree records pinned revisions for fmt, libmspack, SIMDe, tiny-AES-c, toml++, and xxHash.
- CMake fetches SDL3 and Dear ImGui for applicable host builds; Android disables SDL.
- `android/fetch_deps.sh` optionally fetches libadrenotools at revision `c6f1d2df63e792e3be6cb3bc95ee6bb9a2503d21`, including its submodule. This is for the imported Adreno/Turnip driver path, not Mali.
- The upstream repository identifies its license as GPL-3.0-only. A derivative or code import requires preserving applicable license notices, source availability and GPL obligations. Each dependency retains its own license; a complete license/notice inventory is still required before redistribution.

## Reproducibility concern

The public v0.2.0 release notes identify the APK as built from main commit `425cb0d` plus uncommitted frame-generation, 60 Hz and present-queue changes. Therefore the published APK is not fully reconstructible from that commit alone. The release also reports a package hash and signing-certificate fingerprint, but those do not replace a clean, fully identified source tree and build recipe.

The build configuration is substantially more reproducible than the release artifact: it pins key tool versions and several dependency revisions, but still relies on network-fetched dependencies and a specific user-provided executable. The exact revisions of every fetched dependency and the complete build environment should be captured in a lock/manifest before treating an APK as reproducible.

## Build and validation gates for this repository

1. Select the exact game executable edition supported by upstream. The documented target is the Xbox 360 Europe release; other regions and versions are explicitly rejected by the upstream README.
2. Obtain and verify the complete source revision and all dependency revisions, including local patches and fetched submodules.
3. Build XenonRecomp and generate the PPC translation units from the supported executable.
4. Build the Android ARM64 native library with the pinned NDK and verify ELF ABI, 16 KB page alignment, and packaged native dependencies.
5. Build the APK with pinned Gradle/JDK/SDK versions and record its SHA-256 and signing identity.
6. Run unit tests and static checks, install on a real Android device, verify startup/game installation/input/audio/saves, then run repeatable gameplay performance captures.
7. For Mali-G610, explicitly validate the system Vulkan driver path. Do not import or recommend the Adreno Turnip driver path for Mali.

## Current blockers and status

- This repository still contains documentation only; no upstream source has been imported or built.
- No game executable is present in this repository, and no region/version has been selected for this project.
- No local Android SDK/NDK build has been run here.
- The upstream v0.2.0 binary's uncommitted-source note is a reproducibility warning, not proof that the binary is invalid.
- No APK, gameplay compatibility, performance, or Mali-G610 support is claimed by this repository.
