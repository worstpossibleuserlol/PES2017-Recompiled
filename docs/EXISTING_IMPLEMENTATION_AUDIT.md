# Existing PES 2017 Android recompilation audit

**Audit date:** 2026-12-22  
**Status:** external repository reviewed at the public README and `docs/PORTING.md` level. No source checkout, build, APK install, or device test was performed by this project.

## Key finding

A highly relevant project already exists:

- Repository: https://github.com/dzakyraf/pes2017-recomp
- Default branch: `main`
- Public repository metadata at audit time: 55 commits, 134 stars, 50 forks.
- Project description: PES 2017 Xbox 360 → Android ARM64 ahead-of-time recompilation.
- License stated by its README: GPL-3.0-only.

This is not merely an emulator wrapper. Its documented pipeline uses XenonRecomp to translate the Xbox 360 PowerPC executable into C++, then builds an ARM64 Android native library and supplies a host runtime for console services and graphics.

## Reported source target

The upstream README and porting notes identify one exact input:

- PES 2017 Xbox 360 Europe release.
- `default.xex`, described as approximately 32 MB.
- Other regions, versions, and platforms are explicitly not claimed to work.
- The application checks the executable SHA-256.
- Game content is expected to be supplied by the user; proprietary game data is excluded from the repository.

Do not assume the USA release or another region is compatible. Region expansion requires a separate executable analysis and recompilation validation.

## Reported implementation progress

The upstream `docs/PORTING.md` describes:

- XEX2 unpacking and PPC big-endian executable analysis.
- XenonRecomp output generated as C++.
- An ARM64 runtime and Android Gradle application.
- 281 kernel imports used by the title, with 168 implemented and 113 stubbed at the time described.
- Vulkan/Xenos rendering work and D3D9 compatibility.
- Game installation from ISO or extracted folder.
- Touch controls, gamepad support, and system-data saves.
- Device testing on a Galaxy S20 FE (Snapdragon 865 / Adreno 650).
- Main menu and match rendering, with reported in-match performance work.

The same porting notes also identify unfinished or incompletely verified areas, including audio listening verification, crowd rendering, some language-screen behavior, streaming installation, and testing on 16 KB-page devices. The upstream README calls the project work in progress.

**These are upstream-reported results, not results independently reproduced by this repository.** No claim is made here that its current HEAD builds, that its APK is installable, or that a full match is error-free.

## Dependencies and license implications

The upstream README credits:

- XenonRecomp for PowerPC → C++ translation.
- mw2-recompiled as the GPL-3.0 scaffold for the Xbox 360 runtime, Vulkan renderer, and launcher.
- Xenia as a behavioral/reference source for Xbox 360 kernel, Xenos GPU, texture, and XMA details.
- SDL3, Dear ImGui, FFmpeg/XMA components, libadrenotools, and other dependencies.

The PES project states GPL-3.0-only. Any fork, derivative, code import, or binary redistribution must be reviewed against the upstream license and every vendored dependency's license and notices. Do not copy files selectively without preserving required notices and source/license obligations.

Xendroid+ remains a useful separate Android Xbox 360 emulation reference, but it is not the best starting point for this particular PES-specific recompilation because a PES-specific recompilation project already exists.

## Decision for this repository

1. Stop designing a second PES recompilation pipeline from scratch until the existing implementation has been inspected and tested.
2. Treat `dzakyraf/pes2017-recomp` as the primary upstream candidate for a collaboration, fork, or compliant derivative.
3. Do not claim upstream code is integrated. No fork or source import has occurred.
4. First obtain a reproducible source checkout and build audit, then inspect the current source, CI, dependency revisions, and issue/PR state.
5. Compare the upstream's supported Europe executable against the exact game edition intended for testing.
6. If this project becomes a derivative, preserve GPL-3.0-only obligations and all third-party notices.
7. Maintain a separate validation log for each device, GPU, driver, Android version, game executable hash, and test scenario.

## Sources

- Upstream repository and README: https://github.com/dzakyraf/pes2017-recomp
- Upstream porting status: https://github.com/dzakyraf/pes2017-recomp/blob/main/docs/PORTING.md
- Upstream license: https://github.com/dzakyraf/pes2017-recomp/blob/main/LICENSE
