# M0 test and acceptance plan

## Checks completed in this workspace

- Input inventory script: hashes and sizes for five historical inputs, alternate `OS.IMG`, and embedded Build 254 sound/kernel exports.
- Unit tests for inventory matching, mismatch reporting, and missing-file reporting: 3 passed.
- Read-only Psirom `info` / `list` checks for the Build 254 image and sound-driver entries.

## M0 checks still required

- Run a real ARM disassembly and verify candidate export ordinals, imports, caller relationships, E32 header fields, and ABI class layouts.
- Verify current toolchain/SDK-host access and run a reference build only if the remote build environment is available and the command is confirmed. Inspect emitted ARM instructions for SA-1100 ARMv4 compatibility.
- Establish whether a safe no-MMIO diagnostic LDD can be built with the verified ER5 kernel ABI. This is optional; do not attempt target loading in M0.
- Produce and review an audio-path ADR. M0-A remains HOLD until target identity and independent physical-route evidence are available.

## Later gates

- M1: operator-run load/open/close/unload of a no-MMIO LDD, with returned logs.
- M2: read-only native audio/CF baseline.
- M3: selected-backend PIO framing, rate, ownership, and restoration.
- M4: finite DMA then double-buffered RAM playback, with ownership/cache/wire equivalence evidence.
- M5 onward: CF stress and streaming only after prior gates pass.

Do not claim a physical no-gap result without external capture evidence. Do not treat a zero ISR counter as proof of clean audio.
