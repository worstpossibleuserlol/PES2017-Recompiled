# Upstream source audit: renderer and Android device handling

Audit target: `dzakyraf/pes2017-recomp`, branch `main`, source revision observed in GitHub search results: `8dd109b38f875774275e259550d066cefd618da0`. Individual files below were fetched from `main`; this is a source review, not a local build or device validation.

## Findings

### Vulkan renderer

- The renderer queries physical-device properties and memory properties at startup, including uniform/storage-buffer alignment.
- Depth attachment selection checks support for `VK_FORMAT_D24_UNORM_S8_UINT`, then `VK_FORMAT_D32_SFLOAT_S8_UINT`; initialization fails if neither is usable.
- Pipeline setup tracks dynamic rendering, extended dynamic state, pipeline libraries, anisotropy, BC formats and ASTC support. BC texture sampling can be disabled and decoded in software when driver support is unsuitable.
- The render architecture uses a ring consumer, recorder thread, window/presenter thread, and worker threads for shader/pipeline compilation. This is a substantial concurrency and synchronization surface; changes must be profiled and validated with Vulkan validation/capture where possible.
- The frame arena requests up to 512 MB and falls back in size. This makes actual Android memory headroom and allocation behavior important, especially on devices with less available RAM.

### Android GPU driver path

- The imported Turnip driver mechanism is explicitly Adreno-oriented and uses libadrenotools. It is not a Mali driver solution.
- On Mali, the correct baseline is the system Vulkan driver. Do not expose Turnip import as a Mali optimization or recommend Adreno-only driver packages.
- The upstream source has a fallback path when a custom driver cannot load, but the custom driver feature should remain clearly gated by GPU vendor/device compatibility.

### Device profiles and Mali-G610

- Upstream's device profile source places Mali-G610 in its **Medium** GPU tier alongside Mali-G68/G78 and selected Adreno families.
- The source explicitly says Medium/Low presets have not been benchmarked on those devices; the tier is a relative-throughput classification, not proof of frame rate.
- The Medium preset starts at 75% scene scale, multisampling enabled, FSR enabled, 60 FPS cap, and thermal scaling enabled. These are upstream defaults, not validated optimal settings for every Mali-G610 device.
- CPU and memory can reduce the GPU tier. The profile considers available memory and fast-core count; it does not prove compatibility or performance for a particular handset.

### Public issue tracker: additional compatibility risks

The upstream issue tracker currently contains reports that should shape our test matrix:

- [Issue #71: black match screen on Mali-G57](https://github.com/dzakyraf/pes2017-recomp/issues/71) reports that the menu works but entering a match produces a black screen on an Itel P55 NFC with Mali-G57 and Vulkan 1.3. The reporter says lowering graphics settings and clearing the shader cache did not resolve it. This is a user report, not a confirmed root cause, but it means a menu-only Vulkan smoke test is insufficient.
- [Issue #80: player models turn black at higher resolution scale](https://github.com/dzakyraf/pes2017-recomp/issues/80) reports a rendering regression in v0.2.0 when increasing resolution scale. High render scales need visual regression captures, not just FPS measurements.
- [Issue #82: LSE atomics problem](https://github.com/dzakyraf/pes2017-recomp/issues/82) reports a device unable to run because it lacks LSE atomics. Upstream's `NativeBridge.kt` checks for `atomics`, `asimddp`, and `fphp` before loading the ARMv8.2-A library. A build for a wider CPU baseline would require a separately compiled and tested variant; simply bypassing the check would risk an illegal-instruction crash.

These reports are not proof that the same faults affect Mali-G610 or this project's eventual build. They are concrete regression cases to account for before claiming broad Android compatibility.

### Frame generation

- Upstream implements optical-flow-like interpolation using Vulkan compute passes, with scene and ball handling special cases.
- The upstream documentation reports 60 displayed frames while game simulation remains at 30; fast limbs and the ball's shadow can still appear at 30 or soften. Phone GPU cost was not measured in the cited upstream notes; the 0.23 ms figure is from an M3 Pro, not Android.
- Therefore frame generation must be an optional experiment. It must not be marketed as native 60 FPS gameplay, and it must be tested for latency, visual artifacts, thermal impact and actual Mali-G610 cost before being enabled by default.

## Project decisions

1. Use the system Vulkan driver as the Mali-G610 baseline. Keep custom Turnip import hidden or disabled on Mali.
2. Start from upstream's Medium tier only as a conservative initial profile, then run repeatable real-device tests before changing the defaults.
3. Record GPU/driver identity, Vulkan extensions, supported formats, memory heaps, render scale, MSAA state, frame times, dropped frames, RSS and thermal status.
4. Test depth formats, BC/ASTC fallback, shader compilation, descriptor limits, synchronization and swapchain behavior on Mali before claiming renderer compatibility.
5. Add match-entry and live-match visual captures to the validation suite; include low and high render-scale comparisons.
6. Keep the ARMv8.2-A CPU feature check. If broader CPU support is needed, compile a separate baseline variant and validate it instead of bypassing runtime checks.
7. Benchmark frame generation separately from native 30/60 FPS. Keep it opt-in until the phone results demonstrate a net benefit.
8. Do not import isolated performance patches from Adreno-only paths into the Mali path without evidence and a fallback.

## Evidence and limitations

Reviewed upstream files:
- `README.md`
- `docs/PORTING.md`
- `docs/performance.md`
- `docs/rendering.md`
- `docs/runtime.md`
- `docs/RECOMP_RESEARCH.md`
- `docs/frame-generation.md`
- `runtime/gpu/vulkan/renderer.cpp`
- `runtime/gpu/vulkan/pipeline.cpp`
- `runtime/android/driver.cpp`
- `runtime/android/perf.cpp`
- `android/app/src/main/java/com/pes2017/recomp/NativeBridge.kt`
- `android/app/src/main/java/com/pes2017/recomp/DeviceProfile.kt`
- `build.sh`

No upstream source was copied by this audit. No source build, APK build, Vulkan validation run, or Mali-G610 device test was performed. Upstream documentation and implementation claims are not independently reproduced here.
