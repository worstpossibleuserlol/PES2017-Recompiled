# Technical status

**Phase:** 0 — source and feasibility audit  
**Deployment intent:** Android ARM64  
**Playable status:** Not playable; no runtime exists yet.

## Facts established

- The project is a fresh repository.
- Android ARM64 is the intended deployment platform.
- The exact source executable and source platform have not been confirmed.
- No original game executable, symbols, SDK headers, or legally supplied data have been inspected in this repository.
- No CPU translation, API compatibility, graphics translation, or game boot has been demonstrated.

## Required evidence before implementation

| Area | Required evidence | Gate |
|---|---|---|
| Executable | Exact release/build, container format, entry points, relocation/import data | Identify executable |
| CPU | Instruction set, ABI, calling convention, exception/unwind behavior | Choose native recompilation or another honestly named approach |
| Platform APIs | File, memory, threading, synchronization, networking, audio, input, timing | Define compatibility boundary |
| Graphics | API, shader format, resource model, synchronization, presentation | Select renderer/translation strategy |
| Assets | File formats, compression, streaming, legal data path | Demonstrate safe loading |
| Validation | Known-good reference behaviors and repeatable tests | Establish correctness baseline |

## Non-negotiable distinction

A launcher, emulator wrapper, Wine/Winlator configuration, cloud-streaming client, or remake is not a recompilation. If the evidence shows that a true recompile is infeasible with available inputs, document that result rather than silently substituting another approach.

## Current blockers

1. No exact supported PES 2017 executable variant has been identified.
2. No executable analysis has been performed.
3. No platform/API dependency inventory exists.
4. No native runtime or Android app implementation exists.

## Next engineering actions

1. Confirm and document the exact source release and platform.
2. Obtain a lawful analysis input and record its hashes and provenance without committing proprietary bytes.
3. Build read-only executable inspection tools and tests.
4. Produce a source architecture report with evidence.
5. Make an explicit architecture decision before writing a runtime.
