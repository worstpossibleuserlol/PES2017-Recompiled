# Android optimization plan

**Status:** evidence-based proposal; no optimization code has been imported or changed.
**Primary validation target:** Android ARM64 with Mali-G610 MC2 (Infinix Note Edge, Dimensity 7100). This is a test target, not a confirmed compatibility claim.

## Baseline: what upstream already reports

The upstream PES 2017 project documents several existing performance mechanisms:

- Safe, balanced, and aggressive XenonRecomp register-local profiles. Its research reports a 17.8% reduction in generated text size for balanced and 31.3% for aggressive on one translation unit. These are code-size results, not proven frame-time gains.
- ARMv8.2 build options with runtime CPU-feature checks. Any derivative must preserve safe feature detection and must not execute unsupported instructions.
- A frame arena, guest-memory shadow, Vulkan pipeline/shader caches, render-scale controls, MSAA controls, and anisotropic-filtering cap.
- Thermal-aware yield backoff, with a documented trade-off: sleeping can reduce CPU work but also reduce frame rate when waits are latency-sensitive.
- Experimental 30-to-60 frame generation in release 0.2.0. It adds latency and can soften fast motion; it does not make the game simulation run at 60 FPS.
- Existing profiling hooks for GPU pass timings, stream tracing, and repeatable macro-driven runs.

These are upstream-documented mechanisms and measurements. They have not been independently reproduced by this repository.

## Optimization priorities

### P0 — establish a trustworthy baseline

Before changing performance-sensitive code, record:

- Exact upstream commit/release and build configuration.
- Android version, SoC, GPU, Vulkan driver/version, display refresh rate, and thermal state.
- Game executable identity/hash and repeatable gameplay scenario.
- Average, 1% low and 0.1% low frame times; CPU and GPU frame time; dropped presents; memory/RSS; temperature and clock behavior.
- Cold-start and warmed shader-cache runs separately.

Use the same replay/macro and scene for every A/B run. Capture a cool-start baseline and a sustained thermal run. Never compare runs with different game scenes or thermal starting conditions.

### P1 — safe graphics scaling

Expose or retain explicit settings for:

- Internal render scale, with conservative presets.
- MSAA on/off and supported sample counts.
- Anisotropic filtering tiers.
- Shadow-map scale only if the renderer's resolve rectangles, viewport, scissor, sampling and bias are updated together.
- FSR sharpening/upscaling as an optional quality/performance trade-off, not a default assumption.

Use GPU timestamps to identify expensive passes first. Avoid globally lowering quality when one isolated pass is the actual bottleneck.

### P2 — Mali-specific Vulkan validation

The current upstream documentation's primary tested device is Adreno-based; a Mali-G720 report elsewhere does not prove Mali-G610 support. For Mali:

- Query Vulkan features, extensions, formats, limits and memory heaps at runtime.
- Keep a Vulkan 1.0-compatible fallback path where possible; gate optional paths on actual feature support.
- Audit tile-based GPU behavior, attachment load/store operations, transient attachments, render-pass boundaries and bandwidth.
- Validate shader precision, descriptor layouts, synchronization and image barriers on the actual driver.
- Capture GPU traces and compare pass timings before and after each change.

Do not force Adreno-only custom drivers such as Turnip onto Mali. Do not enable vendor-specific extensions based only on the GPU brand.

### P3 — CPU and recompilation tuning

- Benchmark safe vs balanced recompilation profiles on the same device and scene.
- Keep aggressive register-local settings disabled until correctness and performance are both demonstrated.
- Profile guest threads before changing scheduling, affinity, or yield backoff.
- Avoid hard-coded CPU-core pinning. Android scheduling and thermal policies vary by SoC and firmware.
- Consider LTO/PGO, symbol ordering, and hot-function layout only after stable profiling data exists.
- Keep floating-point semantics and guest ABI behavior correct; a faster build that changes game behavior is a regression.

### P4 — memory, cache and streaming

- Measure peak RSS, texture-cache residency, allocation churn, and frame-arena pressure.
- Add bounded caches and eviction only with evidence that memory pressure is real; preserve resources still referenced by in-flight GPU work.
- Keep shader/pipeline cache writes off latency-critical render paths and use atomic, recoverable persistence.
- Distinguish game-controlled asset streaming waits from actual disk or CPU bottlenecks.
- Test cold and warm cache behavior, low-storage conditions, and process recreation.

### P5 — frame pacing and optional frame generation

- Measure native 30 FPS and native 60 FPS separately before evaluating frame generation.
- Treat frame generation as an optional presentation feature, not a substitute for improving simulation or render time.
- Test input latency, fast player motion, ball tracking, shadows, replays, menus, and camera cuts.
- Never advertise 60 FPS gameplay if the game simulation is running at 30 FPS.

## Acceptance gates

An optimization is accepted only if it:

1. Has a reproducible before/after measurement on the same device and scene.
2. Improves the metric it claims to improve (frame-time distribution, heat, memory, or load time).
3. Does not introduce rendering corruption, audio glitches, input lag, crashes, or save/data loss.
4. Has a safe fallback for unsupported hardware or Vulkan features.
5. Includes logs or test evidence and can be disabled for A/B comparison.

## Known constraints

- No Mali-G610 performance result exists yet.
- No source build has been reproduced by this repository.
- No optimization code has been merged or imported.
- The upstream frame-generation release notes describe it as experimental and document motion artifacts and pacing limitations.
- A custom driver manager is not an optimization priority for Mali-G610; driver compatibility and Vulkan feature reporting come first.

## Upstream references

- [Upstream performance measurements](https://github.com/dzakyraf/pes2017-recomp/blob/main/docs/performance.md)
- [Upstream recompilation research](https://github.com/dzakyraf/pes2017-recomp/blob/main/docs/RECOMP_RESEARCH.md)
- [Upstream rendering architecture](https://github.com/dzakyraf/pes2017-recomp/blob/main/docs/rendering.md)
- [Upstream v0.2.0 release notes](https://github.com/dzakyraf/pes2017-recomp/releases/tag/0.2.0)
