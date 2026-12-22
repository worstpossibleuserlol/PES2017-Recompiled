# Architecture decision record

**Decision status:** Pending source audit.

## Constraints

- Deployment target: Android ARM64.
- Preserve original PES 2017 game logic.
- Do not bundle proprietary game code or assets.
- Do not label emulation or a wrapper as recompilation.
- Require reproducible tests and evidence before declaring compatibility.

## Decision not yet made

The source executable architecture, platform APIs, graphics interface, and runtime requirements are not yet verified. Therefore no responsible choice between static recompilation, dynamic translation, API compatibility work, or another technical route can be made yet.

## Decision criteria

1. Exact executable and dependency coverage.
2. Correct CPU semantics and exception behavior.
3. Feasible mapping of platform APIs to Android.
4. Rendering correctness and performance on ARM64 GPUs.
5. Legal and reproducible build inputs.
6. Measurable compatibility with the original game.

A future decision must include evidence, rejected alternatives, known limitations, and a test plan.
