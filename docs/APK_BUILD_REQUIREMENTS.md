# APK build requirements

## Native build path

The repository now has a single end-to-end local build entry point:

```bash
git submodule update --init --recursive
./tools/build-from-europe-iso.sh /absolute/path/to/your/PES-2017-Europe.iso
```

It uses the pinned upstream project at `vendor/pes2017-recomp`; it does not recreate or substitute the runtime.

The script:

1. Extracts the supplied Xbox 360 ISO with `extract-xiso`.
2. hashes the extracted `default.xex` and accepts only the exact Europe/PAL executable expected by upstream: `b914ec9a1abb3a9b42a64255b6aa8ff27312da126f7c18f8c880106b832779e6`.
3. Rejects any other executable before generating code or building.
4. Applies the project-owned Android UI and feature integration.
5. Runs the upstream `build.sh` to generate the game-specific PPC C++ and compile the real ARM64 `libpes17.so`.
6. Packages that library through the upstream Gradle app using its documented `prebuiltNative` path.
7. inspects the APK and requires exactly `lib/arm64-v8a/libpes17.so` plus launcher icon resources.

The extracted ISO contents and temporary prebuilt library are held in a temporary directory and removed on exit. The verified `default.xex`, decoded PE, generated PPC sources and native build output remain in the upstream submodule's ignored working tree so subsequent builds can reuse them; they are not tracked or committed to Git. The resulting debug APK remains at:

`vendor/pes2017-recomp/android/app/build/outputs/apk/debug/app-debug.apk`

## Host requirements

- Linux or macOS shell environment.
- `extract-xiso`, `sha256sum`, `file`, CMake, Ninja, Clang/Clang++, Python 3 and JDK 17.
- Android SDK platform 35 and Android NDK 28.2 (or `ANDROID_NDK_HOME` pointing to a compatible NDK).
- Enough free disk space for the ISO extraction, generated PPC C++ and native build output. The first recompilation is large and can take a substantial amount of time.
- Your own compatible Europe/PAL Xbox 360 disc image.

## CI boundary

The regular GitHub Actions workflow checks out the pinned submodules, applies the Android overlay, and compiles Android/Kotlin sources. It does not upload or process a proprietary ISO. The full native build is intentionally run locally from the user's own ISO rather than placing game data in a public CI workspace.

A successful APK package check is not proof of playable gameplay. Startup, match rendering, audio, input, saves, driver handling, and performance still require device validation.
