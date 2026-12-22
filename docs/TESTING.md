# Testing strategy

No tests exist yet because no runtime implementation exists.

## Required test layers

1. **Static inspection:** executable metadata, imports, relocations, architecture, and dependency inventory.
2. **Unit tests:** instruction semantics, ABI boundaries, memory mapping, file access, synchronization, and serialization as implemented.
3. **Deterministic integration tests:** repeatable boot and subsystem behavior with lawful test fixtures.
4. **Graphics tests:** shader/resource translation, render output comparisons, synchronization, and device-loss handling.
5. **Android tests:** packaging, permissions, lifecycle, storage, audio focus, controller input, and ABI checks.
6. **Real-device tests:** startup, gameplay sessions, stability, thermal behavior, frame pacing, and memory use.

## Reporting

Every report must distinguish:
- built versus not built;
- automated tests passed versus not run;
- emulator/simulator results versus physical-device results;
- subsystem tests versus actual gameplay;
- measured performance versus estimates.
