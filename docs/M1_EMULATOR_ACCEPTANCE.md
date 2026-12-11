# PsiAudio M1-E acceptance

This report preserves the original failed run. See the [M1-E follow-up](M1_EMULATOR_FOLLOWUP.md) for the later gated rerun.

**2026-12-11. Scope is emulator execution only. Verdict: blocked at the fingerprint gate on both ROMs.** The accepted probe ran and exited with `KErrArgument (-6)` before it created its result log. The authorized sequence stopped before driver upload or load. Physical M1 remains pending separate approval.

## Accepted inputs and execution

The untouched review ZIP had SHA-256 `289778195aad00eadb8aeb856b33d6626ef74489cab6718921f7b4c4c6a27c43`. All eight entries listed in its manifest passed `shasum -a 256 -c SHA256SUMS`. Both guests read back the exact 6,260-byte `PsiAudioProbe.exe` with SHA-256 `bc254cd2d9bdbc65c4a2c12c4ef340069c43a83dc7b0476bfb6617e9a93abecb`. The audited 1,772-byte LDD was checked locally against `c0b193550522e1c52770678796356c60b269bb13d476b23694433c54b036b729`. The original review ZIP and all four binaries stayed unchanged.

Build 450 ran before Build 254. Each trial booted v0.11 from a new emulator process using local disposable FAT16 media, pinned PsionEmulators revision `774e230e8f9e9c4cf188b164910f6bb8d54609c6`, and the strict settings `PSION_S7_REAL_OSCR=1`, `PSION_NB_NO_RECPATCH=1`, `PSION_NB_NATIVE_CF=1` and `PSION_NB_NATIVE_CF_NO_HANDOFF=1`. The runner pinned the RTC seed and used a private Unix-domain serial bridge to the emulated UART3. No physical serial connection was opened. [Emulator reproduction and scope](EMULATOR.md).

The RPCS launch request returned `00` on Build 450, but yielded no probe log or exit status. The definitive runs used the stock EPOC System file manager to start a translated OPL observer. It invokes the same System OPX `RunExe` as the review package launcher, then registers `LogonToThread` and observes the thread completion. The observer source, opcode audit and digest are separate from the accepted binaries. [ER5 System OPX reference](https://waghornswood.net.nz/Auda/psion/sysdoc/opl/opx/opx-system.html#LOGONTOTHREAD).

## Per-ROM matrix

| Check | Build 450 | Build 254 |
| --- | --- | --- |
| Strict stock boot and PLP guest drive query | Pass | Pass |
| Accepted manifest and guest probe readback | Pass | Pass |
| Probe started and thread logon succeeded | Thread 51, logon returned 0 | Thread 47, logon returned 0 |
| Probe completion | `-6` (`KErrArgument`), no `fingerprint.log` | `-6` (`KErrArgument`), no `fingerprint.log` |
| ROM fingerprint | Blocked before HAL or ROM file checks | Blocked before HAL or ROM file checks |
| Existing log with the exact probe | Sentinel intact; probe returned `-6` before duplicate-log handling could be verified | Sentinel intact; probe returned `-6` before duplicate-log handling could be verified |
| Incorrect LDD hash rejection | Blocked by fingerprint; payload withheld | Blocked by fingerprint; payload withheld |
| Single-cycle load, request, close and unload | Blocked by fingerprint | Blocked by fingerprint |
| Missing single-cycle log rejection | Blocked by fingerprint; stress executable withheld | Blocked by fingerprint; stress executable withheld |
| 50-cycle stress | Blocked by single-cycle gate | Blocked by single-cycle gate |
| Guest free RAM measurements | No diagnostic samples | No diagnostic samples |
| Guest responsive after probe | Yes, PLP drive query completed | Yes, PLP drive query completed |
| Guest responsive after driver unload | Unverified; no unload ran | Unverified; no unload ran |
| Observed native traps and harness exit | 0 traps, exit 0 | 0 traps, exit 0 |

An exit status from a launcher or emulator is separate from the guest probe's return code. The run did not reach loader, channel, control or unload behavior. There are no lifecycle return codes or free-memory measurements to report. Zero recorded traps describes the harness's logged coverage.

## Root cause and existing-log control

The shipped `E32Main` first connects to the file server, then calls `RFile::Create` for `C:\PsiAudioM1\fingerprint.log` with `EFileWrite | EFileShareReadersOnly` (0x201). The R5 SDK File Server Reference (`Cpp/sysdoc/cpp/f32/FSDEF.html`, `TFileMode`) prohibits that combination. The source returns the create error and attempts the fingerprint only after create succeeds. The exact executable's disassembly shows the 0x201 argument. This is a package defect. The ROM hashes were never compared by the accepted guest probe.

An independently audited OPL observer tested the same binary-create flags, then a valid exclusive write/create and a duplicate exclusive create. This uses OPL I/O mode `$0501` for the forbidden combination and `$0101` for exclusive create. The OPL file mode adapter maps share access to `EFileShareReadersOnly`. Both builds returned OPL `KErrInvalidArgs (-2)` for the forbidden combination, 0 for exclusive create and OPL `KErrExists (-32)` for duplicate exclusive create. The sentinel case checks that the original probe left a pre-existing file intact. The original probe's `-6` result does not verify its specific `KErrAlreadyExists` return path.

A separate physical fingerprint-only candidate was built with `EFileWrite | EFileShareExclusive` (0x200) for log creation. The source diff changes only the creation flags. Its E32/import audit was repeated for both builds, and its archive contains a new manifest and a fingerprint launcher. The machine and ROM fingerprint rules are unchanged. The candidate has no LDD or load/unload imports and remains pending runtime validation. The accepted single-cycle and stress executables use the same invalid logger flags. Another full M1-E attempt requires a corrected, audited review package and starts again at the fingerprint gate.

## Remaining emulator changes

A separate read-only observer at the same emulator revision read the full mapped bootloader and each strict-profile OS body from guest virtual address `0x50000000`. It compared every mapped word to the pinned source file. There were no unmapped pages in the observed ranges. The following lists all differing words in those snapshots. Source inspection and boot logs identify the other emulated state changes. [Machine-readable runtime patch audit](../research/artifacts/m1-e-2026-12-11/).

| Scope | Differences and relevance |
| --- | --- |
| v0.11 bootloader, 2 MiB | Two words at offsets `0x5F10C` and `0x5F114` changed to `MOV r3,#1`. This collapses PC Card power-up delays. It affects startup timing before the EPOC OS loads. |
| Build 450, 14,647,776-byte OS body | Four Medata PDD literals at `0x86FB4/87064/87C98/87DC4` changed from 4 s to 100 µs. Five ESound LDD words at `0x295258/295264/295268/295278/29527C` became NOPs in data delivery. Esdrv PDD `0x297610` became a branch with link and `0x297FB0/297FC0/297FD0` became NOPs. These change stock audio behavior and CF pacing. |
| Build 254, 10,989,568-byte OS body | The same nine hard-coded audio word offsets changed. All nine land in the Build 254 Esdrv ROM file extent, and some overwrite non-code/padding bytes. This makes stock audio behavior under this profile especially unsuitable for acceptance. The Medata literals did not change. |
| Kernel and user libraries | The full mapped `EKern.exe` and `EUser.dll` extents retain their reference SHA-256 hashes on both builds. At the channel-sharing override offsets, every observed word matches its reference. The Build 450 generic check at `0x5001C2CC` and device-table branch at `0x500128D0` both remain conditional. The temporary per-build ROM observations do not verify what the guest file server returns through `Z:\System\Libs\`. |
| Other runtime state | Native CF handoff copies and mirrors the OS and resets SoC state. The boot logs report the default model UID written to ten places in the emulator's in-memory CF image, MMU page-table preparation and SAC/SBI remapping. UART config is seeded without a EUART instruction patch. Emulated IRQ/OSMR servicing and ATA behavior still assist execution with the 1× OS counter. These can affect timing, boot state, memory and I/O observations. |

The full-image comparison measures persistent word differences at the observation points. It does not enumerate transient memory writes that are restored or changes outside the ROM virtual range. The audio and CF patches do not rewrite the verified code of EKern or EUser. They can still affect resource pressure and scheduling. Use a passed physical run for hardware lifecycle and stock audio acceptance. [Pinned emulator core](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/core/sa1100.cpp).

## Evidence kept locally

The complete harness logs, PLP host logs, UART captures, screenshots and guest observer records were kept for the successful launch observations and the failed launch attempts. The source ROM files were rehashed after the runs. Full live memory captures and disposable card images stay in local scratch. The compact audit records contain offsets, hashes and return codes for engineering review.
