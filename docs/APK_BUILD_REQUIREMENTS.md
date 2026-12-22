# APK build requirements

The Android UI integration workflow now performs two separate checks:

1. It applies the pinned Android overlay and compiles the Android resources and Kotlin sources.
2. It builds and uploads an ARM64 debug APK only when the native PPC guest translation units are present.

The second gate is intentional. This repository does not contain the proprietary PES 2017 Xbox 360 executable or the generated `ppc/` C++ translation units. The pinned native CMake project refuses to build `libpes17.so` when `ppc/` is empty. Packaging a launcher with a fake or missing native library would produce an APK that cannot run the game, so the workflow does not publish one.

To complete a native build, the project owner must generate the translation units from their own legally obtained, supported PES 2017 Xbox 360 `default.xex` using the pinned upstream build process. The project documentation identifies the supported Europe edition and the expected executable hash. The game executable and generated copyrighted output must not be committed to this public repository.

When the generated sources are available in the build checkout, the workflow runs ` :app:assembleDebug `, verifies that the APK contains `lib/arm64-v8a/libpes17.so` and the launcher icon resources, then uploads `PES2017-Recompiled-ARM64-debug` as a GitHub Actions artifact.

A successful UI/Kotlin check alone is not an APK build, and an APK build alone is not proof of successful gameplay. Real-device startup, graphics, controls, pause/resume, audio, driver and save tests remain outstanding.
