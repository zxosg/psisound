# PsiAudio M1 review package

**The archived review package failed the [emulator fingerprint phase](M1_EMULATOR_ACCEPTANCE.md) on both ROMs.** The original executables use incompatible log-create flags. A separately audited fingerprint-only candidate is available for engineering review. Physical execution requires separate approval.

## Engineering review

The Synology build of the 1,772-byte diagnostic LDD was reproduced and audited against the pinned Build 450 and Build 254 ROMs. The ordinal-1 factory, 40/48-byte allocations, device and channel vtables, ten kernel imports and constant-return instruction sequence match the M0-B evidence. The kernel import name is `EKern[100000B7].exe`. The diagnostic uses no audio, DMA or MMIO. Loader behavior, the target ROM identity and physical lifecycle remain unverified.

The package contains the exact previously audited LDD and three separately built ARMv4 user executables. The import review resolves the EXE dependencies against both ROMs. The fingerprint-only executable has no logical-device load or unload import. The two test executables repeat fingerprint and LDD SHA-256 checks before loading. The stress executable also requires a completed single-cycle log for its matching build.

The fingerprint compares HAL machine name (contains `netBook`), ROM version (1.05 Build 450 or 254), and exact size and SHA-256 of both `Z:\System\Libs\EKern.exe` and `Z:\System\Libs\EUser.dll`. It logs the HAL display dimensions for review. The netBook has a 640 × 480 display. It reads files through the ER5 file server without dereferencing ROM addresses. [NetBook display specification](https://retrotechwiki.com/Psion_netBook). This fingerprints the kernel and user library, not the entire ROM or physical board. Runtime exposure of the expected raw bytes via `Z:` is unverified. If either file is inaccessible or presents a different representation, record the rejection and stop. A version match alone is insufficient.

## Operator steps, only after approval

1. Confirm this is the intended physical netBook. Record the board or unit label, power supply, date, and any relevant software changes. Back up important data. Close other test programs, and play a short known-good sample in the stock player. Record the result so the same sample can be played again after each stage.
2. On the host, extract the package and verify `SHA256SUMS` from its root using `shasum -a 256 -c SHA256SUMS`. Create a clean `C:\PsiAudioM1\` on the target. Use that folder for the files and logs in this procedure. Preserve any previous logs off-device before a fresh trial.
3. **Fingerprint only.** Transfer only `01-fingerprint/PsiAudioProbe.exe` to `C:\PsiAudioM1\`. Launch it with an existing EXE launcher, or translate and run the matching OPL launcher source in Program. Wait for `fingerprint.log` to end with `result=0` and contain `matched_rom_build=450` or `254`. Return that log for review before transferring the driver. If the log is missing, incomplete, or reports `ROM_REJECTED`, stop.
4. **Single cycle, after the fingerprint review.** Transfer the unchanged `PsiAudioDiag.ldd` and `PsiAudioOnce.exe` from `02-approval-required` to `C:\PsiAudioM1\`. Launch `PsiAudioOnce.exe`. The tool checks the ROM again and hashes this exact LDD file. It requires the device name to be absent before calling `User::LoadLogicalDevice("C:\PsiAudioM1\PsiAudioDiag.ldd")`. It runs the checks below, closes every opened handle, calls `User::FreeLogicalDevice("PsiAudioDiag")`, and confirms the device name is absent again. No manual unload command is needed. Wait for `once.log` to end with `result=0`, then play the same stock sample and record the result.
5. **Stress, only after a clean single cycle and normal stock audio.** Transfer and launch `PsiAudioStress.exe` from the same directory. It requires the completed same-build `once.log` and repeats the whole load, check, close, and unload cycle 50 times. Wait for `stress.log` to contain all cycles 1 through 50, unload and absence checks for each cycle, and final `result=0`. Play the same stock sample again. Return all three logs plus the audio observations. The files are exclusive-create, so an existing log intentionally blocks overwriting a previous run.

### Expected single-cycle log values

| Check | Expected |
| --- | ---: |
| `before_load_lookup` | `-1` (absent) |
| `load` / `device_open` / `channel_open` | `0` |
| `version_0_1_0` | `1` |
| `capability_bytes` | `0` (empty capability descriptor) |
| `incompatible_version` / `unknown_control` | `-5` |
| `control_0` / `second_channel_control` | `20563` (`0x5053`) |
| `second_channel_open` | `0` (the diagnostic permits two simultaneous channels) |
| `unopened_guard` / `closed_guard` | `-8` (user-side wrapper rejects the missing handle) |
| `unload` / `after_unload_lookup` | `0` / `-1` |
| `result` | `0` |

The handle checks are user-side guards. Deliberately passing a forged or stale handle to the kernel is outside this package. The runner records free RAM before testing and after every cycle. Review the trend and account for log growth and file-server caching. An unexplained persistent loss is an open engineering finding.

The operator should stop and save logs if the device hangs, panics, resets, reports a failed unload, or has changed stock audio. Do not retry after an incomplete load/unload log or remove a registered device by name using a separate utility. Capture the panic text or last log line and return it for review. If launch returns without creating a log, confirm the expected folder and whether a previous log already exists before attempting a new trial.

### Launching from Program

The included `.opl` files are short launcher source, not compiled applications. In the stock Program app, open the launcher text if supported, or enter its lines in a new source file. Translate it and run the resulting `.opo` from the System screen. Each launcher uses the ER5 System OPX `RUNEXE` entry for only its named executable. Keep the approved phase and the next phase separate. [ER5 System OPX reference](https://waghornswood.net.nz/Auda/psion/sysdoc/opl/opx/opx-system.html#RUNEXE).

M1 acceptance requires reviewed operator logs from real hardware. Emulator results may narrow failures but do not grant physical acceptance.
