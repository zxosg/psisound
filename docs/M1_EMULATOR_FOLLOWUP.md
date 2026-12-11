# M1-E follow-up

The [original M1-E report](M1_EMULATOR_ACCEPTANCE.md) and its evidence remain the historical record. This follow-up covers the corrected clients, emulator ROM guard and OPL request handoff. Physical execution remains outside this run.

## Verified changes

- Probe, Once and Stress share the same corrected create path. The file logger uses `RFile::Create` with `EFileWrite | EFileShareExclusive` (0x200). Existing logs remain exclusive-create failures. Both ROM input opens still use read-only sharing. The machine name, version and exact EKern and EUser size/hash checks are unchanged. The three ARMv4 binaries were rebuilt, re-audited and added to a new manifest. The probe rebuild differs from the previously audited physical candidate only in the four-byte E32 timestamp. The driver still has SHA-256 `c0b193550522e1c52770678796356c60b269bb13d476b23694433c54b036b729`. [Client source](../research/m1/psiaudiom1.cpp), [new artifact manifest](../research/artifacts/m1-e-followup-2026-12-11/package-SHA256SUMS), [static import audit](../research/artifacts/m1-e-followup-2026-12-11/package-audit.json).
- The old emulator identified an audio driver by its program-counter range and wrote Build 450 instructions into both firmware buffers without validating the original words. In Build 254 this overwrote parts of `Sound.Kenny` and `IrqSerial4Ssp` and other data. The isolated patch requires Build 450's version word and all nine exact original words in both buffers before installing any recording instruction fix. The strict profile skips all these changes and the SAC page-table redirection. Upstream remains at `774e230e8f9e9c4cf188b164910f6bb8d54609c6`. [Isolated emulator patch](../research/m1/emulator/strict-rom.patch), [historical Build 254 comparison](../research/artifacts/m1-e-2026-12-11/runtime-build-254.json).
- The OPL observer consumes requests named `probe.req`, `once.req` and `stress.req`. The host now uploads and reads back a sibling `.pending` file, waits for the readback handle to close, and publishes the request with an acknowledged RFSV32 same-directory rename. ER5 requires the source file to be closed for this file-session rename. The host never opens the published `.req`. Previously the guest could try to delete the request while the host still held it open. [Runner](../research/m1/emulator/m1e-opl.mjs), [OPL observer](../research/m1/emulator/M1ELaunch.opl), [RFSV32 protocol](https://www.thouky.co.uk/software/psifs/plp.html#rfsv32-rename).

## Verified runtime ROM comparison

The read-only observer compared all mapped OS words against the reference files. No pages were missing in these comparisons. Both profiles used the 1× OS timer and disabled channel-sharing changes.

| ROM and profile | Changed words | Boot observation |
| --- | ---: | --- |
| Build 450, strict | 0 | Window server reached. LCD stayed blank and PLP did not connect. |
| Build 450, exact-word-validated compatibility | 13 | System desktop and PLP connected. Nine changes are the validated audio fix and four are the existing Medata CF timeout literals. |
| Build 254, strict | 0 | System desktop and PLP connected. |
| Build 254, compatibility setting as a negative control | 0 | System desktop. The Build 450 patch group was skipped. |

The full EKern and EUser ranges and the mapped channel-sharing sites matched their corresponding references in all four snapshots. This comparison covers mapped ROM bytes at the snapshot point. Bootloader timing workarounds, synthetic interrupt delivery, and CF handoff remain emulator limitations. The validated 450 profile additionally uses SAC MMU redirection and audio behavior specific to the emulator. [Comparison records](../research/artifacts/m1-e-followup-2026-12-11/).

## Acceptance

Both gated runs completed. Build 450 ran first under exact-word-validated compatibility. Build 254 followed under strict mode. The driver transferred for the positive tests matched the original manifest byte for byte.

| Gate or observation | Build 450 | Build 254 |
| --- | --- | --- |
| Corrected probe | Pass, result 0 and exact Build 450 fingerprint | Pass, result 0 and exact Build 254 fingerprint |
| Existing log | Pass, `KErrAlreadyExists (-11)` and the log stayed unchanged | Pass, `KErrAlreadyExists (-11)` and the log stayed unchanged |
| Incorrect LDD hash | Pass, `LDD_REJECTED`, result `-5`, before load | Pass, `LDD_REJECTED`, result `-5`, before load |
| Single cycle | Pass, result 0, request `0x5053`, unload 0 | Pass, result 0, request `0x5053`, unload 0 |
| Missing Once acceptance | Pass, `ONCE_PASS_REQUIRED`, result `-18`, before load | Pass, `ONCE_PASS_REQUIRED`, result `-18`, before load |
| Stress | Pass, 50/50 complete cycles and result 0 | Pass, 50/50 complete cycles and result 0 |
| Response after single-cycle and stress unload | Pass, independent guest drive query after both | Pass, independent guest drive query after both |
| Harness completion and traps | Exit 0, 0 reported traps | Exit 0, 0 reported traps |
| Single-cycle free RAM | 48,209,920 bytes before and after | 53,280,768 bytes before and after |
| Stress free RAM | 48,193,536 → 48,177,152 bytes (−16 KiB, 51 samples) | 53,268,480 → 53,248,000 bytes (−20 KiB, 51 samples) |

Every positive cycle passed the logical-device version, capability, duplicate-channel, unknown-request and handle checks. Every unload returned 0 and the following lookup returned `KErrNotFound (-1)`. The stress logs were each 18,738 bytes. Free RAM fell in 4 KiB steps about every 11 cycles. That pattern is consistent with the growing RAM-drive log. These samples do not isolate file-system allocations from driver memory. No conclusion about physical memory behavior follows from this run.

The post-stress ROM snapshots matched the boot audits: 13 changed words on Build 450, zero on Build 254, and unchanged kernel, user library and channel-sharing sites on both. [Run results](../research/artifacts/m1-e-followup-2026-12-11/guest-results.json).

Build 450's validated-audio profile provides kernel lifecycle evidence with the sharing checks intact, while its audio and CF behavior still reflect the emulator changes above. Stock audio and device-level acceptance remain unresolved.

## Reproduction

Use the pinned PsionEmulators checkout and use local, disposable FAT16 cards containing each corresponding original OS image. The [WP5 build and card procedure](EMULATOR.md) produces the prerequisite native objects and cards. Point `PACKAGE` at the rebuilt emulator-only package directory and verify its manifest. `SCRATCH` must resolve to a writable private directory.

```sh
bash research/m1/emulator/build-emulator.sh "$UPSTREAM" "$SCRATCH/m1e-harness"
(cd "$PACKAGE" && shasum -a 256 -c SHA256SUMS)
RUNNER="$PWD/research/m1/emulator/m1e-opl.mjs"
VALIDATOR="$PWD/research/scripts/wp5_netbook.py"

node --experimental-strip-types "$RUNNER" "$UPSTREAM" "$SCRATCH/m1e-harness" \
  "$BOOTLOADER" "$BUILD_450_IMAGE" "$BUILD_450_CARD" "$PACKAGE" "$VALIDATOR" \
  "$SCRATCH/build-450" 450 verified-450
node --experimental-strip-types "$RUNNER" "$UPSTREAM" "$SCRATCH/m1e-harness" \
  "$BOOTLOADER" "$BUILD_254_IMAGE" "$BUILD_254_CARD" "$PACKAGE" "$VALIDATOR" \
  "$SCRATCH/build-254" 254 strict
```

The runner gates Once on the verified fingerprint and gates Stress on the verified single cycle. For the wrong-hash case it supplies a 1,772-byte inert payload at the expected guest path and verifies rejection before any load marker. It sends the original driver only after that rejection. For the missing-Once case it preserves the completed single-cycle log, removes the guest copy before launching the negative stress test, then restores the byte-identical verified log before the 50-cycle run. The OPL observer records thread exit independently of the C++ log. The host checks both sources, verifies each lifecycle marker, and queries the guest drives after unloading. Raw ROM reads used for the patch audit stay in private scratch.
