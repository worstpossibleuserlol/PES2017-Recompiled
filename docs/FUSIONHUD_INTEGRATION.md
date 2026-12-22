# FusionHUD integration

The Android app integrates the pinned [FusionHUD](https://github.com/The412Banner/FusionHUD) library as an optional in-game overlay. It is off by default and can be enabled or disabled in **Settings → Performance**. The selected size is saved; tap the overlay to cycle sizes, drag to reposition it, and long-press to lock/unlock it. Position and lock state are persisted across matches.

FusionHUD collects OS-exposed metrics on its own refresh coroutine and does not hook Vulkan or execute sysfs reads on the render/present path. Its FPS source is fed by the app's native statistics sample; because those samples are periodic, the HUD's percentile lows are estimates based on the sampled rate, not true per-present measurements. GPU metrics that the phone does not expose are hidden rather than fabricated.

The default built-in HUD remains available. When FusionHUD is enabled, the built-in readout is hidden to prevent duplicate overlays; it returns when FusionHUD is disabled.

## Required attribution

FusionHUD © The412Banner — https://github.com/The412Banner/FusionHUD

Licensed under GPL-3.0 with an additional §7(b) attribution requirement. The upstream source submodule is pinned; per-file copyright headers are preserved. The credit is also displayed in the app's Performance settings.

## Frame generation

FusionHUD is a telemetry overlay only. It does not generate frames and does not enable ZeroFG or any other frame-generation backend.
