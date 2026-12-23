# APK build requirements

## Inspect and build from an Xbox 360 ISO

The build entry point accepts an ISO regardless of its filename, including a multi-region name such as:

`Pro Evolution Soccer 2017 (USA, Europe) (En,Mx,Cl,Ar).iso`

The filename and region label are not used to select the executable profile. The extracted `default.xex` SHA-256 is authoritative.

First inspect the image without starting code generation or an Android build:

```bash
git submodule update --init --recursive
./tools/build-from-iso.sh --inspect "/path/to/Pro Evolution Soccer 2017 (USA, Europe) (En,Mx,Cl,Ar).iso"
```

The current native profile supports only the exact Europe/PAL executable expected by the pinned upstream recompiler:

`b914ec9a1abb3a9b42a64255b6aa8ff27312da126f7c18f8c880106b832779e6`

If the inspection reports that hash, build with:

```bash
./tools/build-from-iso.sh "/path/to/Pro Evolution Soccer 2017 (USA, Europe) (En,Mx,Cl,Ar).iso"
```

The older `tools/build-from-europe-iso.sh` command remains as a compatibility wrapper.

If the hash differs, the ISO can still be inspected, but it is not yet supported by this build profile. The recompiler's generated PPC functions, manually supplied function bounds/helper addresses and runtime executable hash are tied to the analyzed executable. A second executable needs its own title profile, generated translations and validation; changing the hash allowlist alone would produce an unsafe, potentially non-booting build.

When the executable is the supported one, the upstream installer handles the disc's game-data archives from the supplied ISO. Language archives remain game data installed from the ISO; they are not bundled into the APK.

The build script:

1. Extracts the supplied Xbox 360 ISO with `extract-xiso`.
2. Locates exactly one `default.xex` in the extracted tree and prints its SHA-256.
3. Accepts only the exact executable hash above before generating code or building.
4. Applies the project-owned Android UI and feature integration.
5. Runs the upstream `build.sh` to generate game-specific PPC C++ and compile the real ARM64 `libpes17.so`.
6. Packages that library through the upstream Gradle app using its documented `prebuiltNative` path.
7. Inspects the APK and requires exactly `lib/arm64-v8a/libpes17.so` plus launcher icon resources.

The extracted ISO and temporary prebuilt library are held in a temporary directory and removed on exit. The verified `default.xex`, decoded PE, generated PPC sources and native build output remain in the upstream submodule's ignored working tree so subsequent builds can reuse them; they are not tracked or committed to Git. The resulting debug APK remains at:

`vendor/pes2017-recomp/android/app/build/outputs/apk/debug/app-debug.apk`

## Host requirements

- Linux or macOS shell environment.
- `extract-xiso`, `sha256sum` (or macOS `shasum`), `file`, CMake, Ninja, Clang/Clang++, Python 3 and JDK 17.
- Android SDK platform 35 and Android NDK 28.2 (or `ANDROID_NDK_HOME` pointing to a compatible NDK).
- Enough free disk space for the ISO extraction, generated PPC C++ and native build output. The first recompilation is large and can take a substantial amount of time.
- Your own Xbox 360 game disc image.

## CI boundary

The regular GitHub Actions workflow checks out the pinned submodules, applies the Android overlay, and compiles Android/Kotlin sources. It checks the ISO scripts' shell syntax but does not upload or process a proprietary ISO. The full native build is intentionally run locally from the user's own ISO rather than placing game data in a public CI workspace.

A successful APK package check is not proof of playable gameplay. Startup, match rendering, audio, input, saves, driver handling and performance still require device validation.
