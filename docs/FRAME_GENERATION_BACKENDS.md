# Frame-generation backend status

## Available in the pinned PES runtime

The current upstream runtime provides its own Vulkan optical-flow frame-generation path. It is an **x2 path**: the game renders at 30 FPS and the presenter synthesizes one frame between each pair for a 60 Hz output. The existing Settings toggle and the `PES17_FRAMEGEN` option control this path. It is optional and can be turned off. During gameplay, the pause menu can create/remove the runtime's documented `framegen_off` file to suspend or resume the path live; the saved Settings switch remains the default for the next run. The renderer polls this override while running and still checks that the game is at half the display cadence before generating.

Frame generation is not the same as native game simulation at the output rate. Generated frames can soften fast motion and may add latency or GPU work. Disable it if artifacts, heat, or input response are worse. The shareable in-game performance report includes the engine report's live `framegen:` status and made-frame counter when the native runtime exposes them. There is still only one available backend in this build: optical-flow x2; no x3/x4 or vendor-specific interpolation mode has been added.

## ZeroFG evaluation

ZeroFG 1.3 is a separate Vulkan interpolation engine plus an optional independent presenter. Its engine records GPU commands into host-owned command buffers; the host still owns the Vulkan device, queues, synchronization and presentation. The standalone presenter additionally needs swapchain image management, an independent present thread, fence/semaphore ownership, pacing, frame-repeat handling and actual presentation-time feedback.

The documented engine requirements include Vulkan 1.3, synchronization2 and shader storage-image format support. The ZeroFG project reports validation on Adreno 840; that does not establish compatibility or performance on Mali-G610. Integrating it is therefore not a safe UI-only addition. This project does **not** expose a ZeroFG toggle until a real Mali-capable backend is built, device capabilities are checked, output is validated and latency/thermal performance are measured.

## Backends not exposed as switches

No unsupported x3/x4, vendor-specific neural, driver-level or third-party frame-generation options are shown as available. A switch is added only when a real backend is integrated and validated. The current UI intentionally describes the single existing x2 backend rather than presenting speculative options.
