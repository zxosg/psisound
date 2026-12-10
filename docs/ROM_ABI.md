# ROM and kernel ABI research

**Status:** Static ROM evidence verified. Driver ABI and target compatibility remain unresolved.  
**Date:** 2026-12-10

## Verified ROM identities and layout

Psirom located the modules in both full images, and the map script read the R5 SDK `TRomImageHeader` fields from the original ROM bytes. All three standalone analysis files (`EKern.exe`, `ESound.ldd`, `Esdrv.pdd`) match the corresponding Build 450 ROM payloads byte for byte. Build 254 has different payloads. The running netBook’s ROM remains unidentified.

| ROM | Build | EKern code start | EKern exports | ESound code start | Esdrv code start |
| --- | ---: | --- | ---: | --- | --- |
| `OS 2.IMG` | 254 | `0x50004000` | 755 | `0x50290034` | `0x50293b24` |
| `OS.IMG` | 450 | `0x50004000` | 769 | `0x50293784` | `0x50297274` |

The file digests, code and export locations, and complete export tables appear in the [ROM map](../research/logs/netbook-rom-audio-map.json). All 33 v0.3 candidate ordinals are mapped independently for each build. The ordinal table confirms addresses. Service names and signatures still require instruction and caller analysis.

## Verified native SSP transmit instruction chain

An ARM branch in `Esdrv.pdd` reaches a stub that reads a pointer to a resolved import slot, then branches to the address in the slot. The slot points to the kernel export at ordinal 487 in both builds.

| Build | Example PDD caller | Stub | Import slot | Ordinal 487 | Write helper |
| --- | --- | --- | --- | --- | --- |
| 254 | `0x50294224` | `0x50295000` | `0x502951d8` | `0x500075dc` | `0x50028f40` |
| 450 | `0x50297974` | `0x5029874c` | `0x50298920` | `0x5000751c` | `0x50029194` |

Both export bodies load `0x5800706c` into `r1` from a literal pool and branch to a helper that performs `str r0, [r1]` and returns. Apple LLVM 21 confirmed the instruction decoding from the original little-endian words in temporary ARM ELF sections. The [LLVM log](../research/logs/native-ssp-tx-llvm.txt) preserves the offsets and lists the literal words as data. This establishes a native word store to the candidate SSP data register mapping. Playback reachability, wire packing and physical routing remain unresolved.

## Candidate callers and limits

A linear ARM scan finds 42 branches in each `Esdrv.pdd` that match the observed stub and resolve to nine mapped ordinals (43, 168, 330, 486, 487, 488, 492, 493 and 494). Four branches per build resolve to 487. One full branch-to-store chain per build was cross-checked in LLVM. The remaining branches are candidates until their enclosing control flow is traced. This scan does not cover indirect calls, other stub shapes or sequences outside text. It returned no hits to the selected DMA ordinals in the scanned modules and cannot establish whether the native audio driver uses DMA.

## Reproduce the map

From the PsiSound project root:

```sh
psirom=/path/to/Psirom
python3 -B research/scripts/map_rom_audio.py --psirom-root "$psirom" \
  "$psirom/osImages/netBook/OS 2.IMG" "$psirom/osImages/netBook/OS.IMG" \
  > /tmp/psiaudio-netbook-rom-audio-map.json
```

The script uses Psirom’s read-only parser and Python’s standard library. The recorded run used Psirom revision `b17e2b51d166037ead276cb76115315af36e388b`. The output is deterministic for the same input bytes and parser.

## Remaining ABI evidence

Trace the playback entry through the LDD and PDD, then follow SSP acquisition/release, clock, pins and power controls. Separately trace the native DMA allocator and its failure cleanup before assessing DMA for PsiAudio. The target `DLogicalDevice`/`DLogicalChannel` layouts, kernel import conventions, ER5 LDD reference build, and running-ROM fingerprint are still open. The SDK patch-area `EKern.LIB` remains a candidate pending target-specific validation.
