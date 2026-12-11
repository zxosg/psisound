# PsiAudio M1-H physical acceptance

**Current physical scope.** Build 450 is the sole physical acceptance target. Stage 01 fingerprint-only execution is approved for the operator. Driver loading remains unauthorized. The original, hash-pinned archives are valid inputs. Use this runbook's Build 450-only validation in place of the broader build selection in their archived READMEs.

## Engineering decisions

| Workstream | Decision |
| --- | --- |
| M1-E Build 254 strict | **PASS.** Fingerprint, negative gates, single cycle, stress and post-unload response verified. |
| M1-E Build 450 validated compatibility | **Qualified PASS.** The same matrix passed with the 1× OS timer and channel-sharing patches disabled. The boot profile retains 13 audited ROM word changes and an emulator SAC mapping change. Build 450 strict still stalls. |
| M0-B minimal diagnostic driver build readiness | **PASS.** Synology ARMv4 build, E32 conversion and kernel-import audit verified against both reference builds. |
| M0-A physical audio-path verification | **HOLD.** The physical decode, pin routing and amplifier path remain unresolved. |
| M1-H physical kernel driver execution | **Not authorized.** The physical fingerprint failed the raw-hash gate. Single-cycle and stress each require independent approval. |

The emulator results and limitations are verified in the [M1-E follow-up](M1_EMULATOR_FOLLOWUP.md), with the original [M1-E evidence](M1_EMULATOR_ACCEPTANCE.md) preserved. The physical probe reported Build 450. The raw kernel fingerprint gate failed as documented below.

## Physical fingerprint run — 2026-12-11

The Stage 01 user-mode probe was rebuilt on the Synology ER5 SDK from the checked-in source with zero cycles. The rebuilt executable SHA-256 was `e52fe91ce28b0b2031835cdd491bce332f250a5bb59c553c5366f7dc2598e94e`. Its E32 metadata and complete EUSER/EFSRV import lists match the pinned audit. The rebuilt executable has a different SHA-256 from the archived probe. The netBook upload matched its local copy on readback.

**Verified on hardware.** HAL reported `netBook`, `640,480` and ROM `1.5.450`. Both files read successfully. The probe and the independent PLP file reads produced the same sizes and hashes. The unchanged probe ended with `ROM_REJECTED` and `result=-5`. [Original probe log](../research/logs/m1-h-build450-fingerprint.txt).

| File | Bytes | SHA-256 | Raw Build 450 profile |
| --- | ---: | --- | --- |
| `EKern.exe` | 165104 | `c7fc891b22bf8d0f00581469268336c98d9d1f416303f92501a8bba06fb96254` | Mismatch |
| `EUser.dll` | 182844 | `14072070282579330f5d2e4a487267f3f20edac572ced6d484ac869896c09f52` | Match |

**Verified byte comparison.** The reference kernel was sliced from the SHA-256-verified Build 450 image using the [recorded ROM map](../research/logs/netbook-rom-audio-map.json) at offset `0x409c`, length `164020`. The two kernel files have identical 100-byte headers and identical bytes following the extra padding. The live file has exactly 1,084 bytes of `0xff` at offsets `0x64` through `0x49f` between its header and code. Concatenating the live ranges `[0:0x64]` and `[0x4a0:]` produces a byte-for-byte match to the pinned reference and SHA-256 `ae72478c5bf1e44a6c20c4ded1e0fee9f6104f6a6a9a42b7a9265d54a7b3624d`. The source of the padding is unresolved. The existing raw-hash gate remains failed. The only device writes were the Stage 01 directory, the user-mode probe and its log.

## Package provenance

| Phase | Archive | Target binaries |
| --- | --- | --- |
| 01 | `PsiAudio-M1-H-01-Fingerprint.zip` | `PsiAudioProbe.exe` |
| 02 | `PsiAudio-M1-H-02-Single-Cycle.zip` | `PsiAudioOnce.exe`, `PsiAudioDiag.ldd` |
| 03 | `PsiAudio-M1-H-03-Stress.zip` | `PsiAudioStress.exe`. Reuses the Stage 02 LDD and verified `once.log` on the same unit. |

Each archive includes a phase-specific README, a SHA-256 manifest and a single-purpose OPL source launcher for use on the device if PLP launch is unavailable. The executable and LDD bytes are from `PsiAudio-M1-E-Rebuild.zip`. Their SHA-256 values match the input manifest, static import audit and both accepted emulator reports. The emulator's multi-phase OPL observer is excluded. No target binary was rebuilt. [Input manifest](../research/artifacts/m1-e-followup-2026-12-11/package-SHA256SUMS), [static audit](../research/artifacts/m1-e-followup-2026-12-11/package-audit.json), [accepted run data](../research/artifacts/m1-e-followup-2026-12-11/guest-results.json).

The outer ZIP hashes verified at preparation are below. Check the inner manifest after extraction.

```text
f51e36d9b3660ea8bf7927b61f50ba587a06ea9a9379fa76c5afdf08bd437c6a  PsiAudio-M1-H-01-Fingerprint.zip
d1e220b8d071c4d88fc193c6ec294bcc4cbd272505be8a409445784f0beb9963  PsiAudio-M1-H-02-Single-Cycle.zip
db344822a6d63553cc435037df38102e6b4a98e4bb4683f4f39fbd462c58f1e1  PsiAudio-M1-H-03-Stress.zip
```

**Verified fingerprint isolation.** The probe's E32 import dependencies are EUSER and EFSRV, and its linked image has no logical-device load or unload import. The shared source excludes the LDD hash check, channel methods, and load and unload code from the zero-cycle build. The fingerprint ZIP contains neither a driver nor a compiled launcher. Its optional OPL source has one `RunExe` call targeting only the probe. The probe reads HAL identity and the two core ROM files and writes its exclusive-create log on C:. [Client source](../research/m1/psiaudiom1.cpp), [linked image audit](../research/scripts/audit_m1_package.py).

## Operator setup

Use the existing host configured for the netBook serial cable and the `psion-toolchain` PLP commands. Keep the matching baud rate in the private machine config and Remote Link set to Cable. Confirm the intended unit, record its label, date, power and relevant modifications, and back up important data. Use the netBook System screen to create `C:\PsiAudioM1\` at the root of C: for Stage 01. Use the same unit and directory for the later stages.

Open a fresh terminal session for each approved phase. Extract **that phase only** to its own host directory. Set the three paths below for this session. Keep the printed log directory and the complete terminal output as evidence. Run command blocks in order and stop on any command failure. The `verify-log` commands use the PsiSound checkout for offline validation. The expected fields below also support manual review.

```sh
PSION_CLI=/absolute/path/to/psion-toolchain/scripts/psion
PSISOUND=/absolute/path/to/PsiSound
PKG=/absolute/path/to/extracted-phase
LOGDIR=$(mktemp -d)
printf '%s\n' "$LOGDIR"
psion() { python3 "$PSION_CLI" "$@"; }

(
  set -e
  cd "$PKG"
  shasum -a 256 -c SHA256SUMS
)
psion --version
psion device status
psion device ls --json --path 'C:\PsiAudioM1\'
```

**Verified from toolchain source.** `device put` stages and renames a loose file. The examples use a separate `device get` and `cmp` to verify the final target bytes before running them. `device run` forwards a PLP RPC launch and does not provide the program's completion status. Syntax was checked against toolchain 0.1.0, CLI blob `0e7b610959d90829486cf83f86be84b34be57566` and PLP blob `2d96f9ce6d4f82c76894d394628e5b181afe54e3`. Launch on this physical unit remains unverified. [Toolchain CLI](https://github.com/zxosg/psion-toolchain/blob/master/scripts/psion_lib.py), [PLP implementation](https://github.com/zxosg/psion-toolchain/blob/master/scripts/psion_plp.py), [plpftp launch implementation](https://github.com/plptools/plptools/blob/master/plpftp/ftp.cc#L1091-L1103).

Confirm the phase's expected log and incoming binaries have no existing names on the device. Preserve existing files with their provenance and stop for review if the directory has unexpected contents. Never substitute a stale or emulator-generated log. A repeated log name fails exclusive creation in the guest. Keep the approved `fingerprint.log` and later `once.log` in place on the device for subsequent review.

For each phase, run the launch command once. Wait for the process to finish before retrieving its log. If launch reports an error, execution is ambiguous or the log is missing or incomplete, preserve the console output and any partial file. Do not retry an uncertain launch. If PLP launch is unavailable and the operator has confirmed the executable did not start, enter the included OPL source in the stock Program app, translate it, and run it once under the same phase approval. It targets only that phase's executable. [System OPX RunExe](https://waghornswood.net.nz/Auda/psion/sysdoc/opl/opx/opx-system.html#RUNEXE).

## Stage 01 — Fingerprint only

The operator starts here on the intended Build 450 netBook. The expected initial `C:\PsiAudioM1\` directory is empty. Transfer only the probe.

```sh
(
  set -e
  psion device put "$PKG/PsiAudioProbe.exe" --remote 'C:\PsiAudioM1\PsiAudioProbe.exe'
  psion device get 'C:\PsiAudioM1\PsiAudioProbe.exe' --local "$LOGDIR/probe-readback.exe"
  cmp "$PKG/PsiAudioProbe.exe" "$LOGDIR/probe-readback.exe"
  psion device run 'C:\PsiAudioM1\PsiAudioProbe.exe'
)
```

After the probe finishes, retrieve its original log. The validator requires the pinned Build 450 profile even if the probe recognizes a different emulator profile.

```sh
(
  set -e
  psion device get 'C:\PsiAudioM1\fingerprint.log' --local "$LOGDIR/fingerprint.log"
  python3 "$PSISOUND/research/scripts/wp5_netbook.py" verify-log \
    --build 450 --phase fingerprint "$LOGDIR/fingerprint.log"
)
```

**Expected.** The first line is `requested_cycles=0`, the last is `result=0`, and the log has no lifecycle markers. Require `matched_rom_build=450` and every Build 450 field below. A recognized Build 254 result is out of physical scope. Preserve the log and stop before any driver transfer. Save the original CRLF log and return it, the unit identification, and the PLP observations for engineering review. If the ROM is rejected, either core file cannot be read, or one of its exact checks fails, stop. A HAL build match alone cannot pass this phase. The returned fingerprint and a separate explicit Stage 02 approval are required before transferring the LDD.

## Stage 02 — Single cycle

**Approval required for this stage.** Start only after the actual Stage 01 log from this unit has passed review and the operator has separately authorized one physical load and unload cycle. Confirm the same unit and folder. Play a known-good clip in the stock player, record the result, and close the player before taking measurements. Stop if stock audio is already abnormal.

Confirm the reviewed running build is 450. Set `ACCEPTED_FINGERPRINT_LOG` to the original host copy. Read back the fingerprint and confirm it is exactly the approved log. Confirm that `once.log` is absent.

```sh
(
  set -e
  psion device get 'C:\PsiAudioM1\fingerprint.log' --local "$LOGDIR/fingerprint-on-device.log"
  cmp "$ACCEPTED_FINGERPRINT_LOG" "$LOGDIR/fingerprint-on-device.log"
  python3 "$PSISOUND/research/scripts/wp5_netbook.py" verify-log \
    --build 450 --phase fingerprint "$LOGDIR/fingerprint-on-device.log"
  psion device put "$PKG/PsiAudioOnce.exe" --remote 'C:\PsiAudioM1\PsiAudioOnce.exe'
  psion device put "$PKG/PsiAudioDiag.ldd" --remote 'C:\PsiAudioM1\PsiAudioDiag.ldd'
  psion device get 'C:\PsiAudioM1\PsiAudioOnce.exe' --local "$LOGDIR/once-readback.exe"
  psion device get 'C:\PsiAudioM1\PsiAudioDiag.ldd' --local "$LOGDIR/driver-readback.ldd"
  cmp "$PKG/PsiAudioOnce.exe" "$LOGDIR/once-readback.exe"
  cmp "$PKG/PsiAudioDiag.ldd" "$LOGDIR/driver-readback.ldd"
  psion device run 'C:\PsiAudioM1\PsiAudioOnce.exe'
)
```

After the program finishes, retrieve the log and check that the unit still responds.

```sh
(
  set -e
  psion device get 'C:\PsiAudioM1\once.log' --local "$LOGDIR/once.log"
  python3 "$PSISOUND/research/scripts/wp5_netbook.py" verify-log \
    --build 450 --phase once "$LOGDIR/once.log"
  psion device ls --json --path 'C:\PsiAudioM1\' > "$LOGDIR/post-unload-directory.json"
)
```

**Expected.** The first line is `requested_cycles=1`, with one complete `cycle=1` and two free-RAM samples. Apply the fingerprint and lifecycle checks below. Confirm interactive response on the device, play the same stock clip, and return the log, post-unload listing and playback observation. The client closes its handles and unloads the driver itself. Leave the now-unregistered LDD file and original `once.log` in place for possible Stage 03. Stop here for review and a separate approval.

## Stage 03 — Fifty-cycle stress

**Approval required for this stage.** Start only after review accepts the Stage 02 log from this unit, including successful unload, continued responsiveness and normal stock audio, and the operator separately authorizes 50 cycles. Confirm the same unit, folder and build. Check the stock clip again before measuring. Confirm the reviewed build is 450. Set `ACCEPTED_ONCE_LOG` to the original Stage 02 host log. Confirm that `stress.log` is absent.

```sh
(
  set -e
  psion device get 'C:\PsiAudioM1\once.log' --local "$LOGDIR/once-on-device.log"
  cmp "$ACCEPTED_ONCE_LOG" "$LOGDIR/once-on-device.log"
  python3 "$PSISOUND/research/scripts/wp5_netbook.py" verify-log \
    --build 450 --phase once "$LOGDIR/once-on-device.log"
  psion device get 'C:\PsiAudioM1\PsiAudioDiag.ldd' --local "$LOGDIR/driver-readback.ldd"
  printf '%s  %s\n' 'c0b193550522e1c52770678796356c60b269bb13d476b23694433c54b036b729' \
    "$LOGDIR/driver-readback.ldd" | shasum -a 256 -c -
  psion device put "$PKG/PsiAudioStress.exe" --remote 'C:\PsiAudioM1\PsiAudioStress.exe'
  psion device get 'C:\PsiAudioM1\PsiAudioStress.exe' --local "$LOGDIR/stress-readback.exe"
  cmp "$PKG/PsiAudioStress.exe" "$LOGDIR/stress-readback.exe"
  psion device run 'C:\PsiAudioM1\PsiAudioStress.exe'
)
```

After the program finishes, retrieve its original log and check that the unit still responds.

```sh
(
  set -e
  psion device get 'C:\PsiAudioM1\stress.log' --local "$LOGDIR/stress.log"
  python3 "$PSISOUND/research/scripts/wp5_netbook.py" verify-log \
    --build 450 --phase stress "$LOGDIR/stress.log"
  psion device ls --json --path 'C:\PsiAudioM1\' > "$LOGDIR/post-unload-directory.json"
)
```

**Expected.** The first line is `requested_cycles=50`, with all 50 cycles in order and 51 free-RAM samples. Apply the fingerprint and lifecycle checks below. Confirm interactive response and normal stock playback of the same clip. Return the stress log, post-unload listing and audio observation together with the preceding accepted logs.

## Expected fingerprint values

**Verified candidate profiles.** All three programs require `machine_info=0`, a `machine_name` containing `netBook` (case-insensitive), `ekern_read=0`, `euser_read=0`, and the exact Build 450 match below for physical acceptance. The Build 254 column records the unchanged probe's emulator profile. `display_pixels=640,480` was observed in the emulator and the display value is recorded for review. The log checks the running HAL identity and the bytes exposed by the file server for two core files under `Z:\System\Libs\`. Full-image research digests are recorded separately. [Compiled profile](../research/m1/rom_profiles.h), [log validator](../research/scripts/wp5_netbook.py).

| Field | Build 450 physical gate | Build 254 emulator reference |
| --- | --- | --- |
| `rom_version` | `1.5.450` | `1.5.254` |
| `matched_rom_build` | `450` | `254` |
| `ekern_bytes` | `164020` | `166304` |
| `ekern_sha256` | `ae72478c5bf1e44a6c20c4ded1e0fee9f6104f6a6a9a42b7a9265d54a7b3624d` | `a2d15f4e3e75284aabc2ec9063afc48df7792938e2c4cdd500dc12d845b2a6b4` |
| `euser_bytes` | `182844` | `182808` |
| `euser_sha256` | `14072070282579330f5d2e4a487267f3f20edac572ced6d484ac869896c09f52` | `e61038d812a7a71bb41d5bf5f070d00bdad5770f4b9b81a4784d74c8cedd0e99` |

## Expected lifecycle values

**Verified in M1-E for both ROMs.** After a successful fingerprint, the log needs `ldd_read=0`, `ldd_bytes=1772` and `LDD_HASH_MATCH` before the first load. The final line must be `result=0`. In each cycle the markers and results must appear in this order.

| Fields in order | Expected values |
| --- | --- |
| `before_load_lookup` | `-1` (absent) |
| `ABOUT_TO_LOAD`, `load` | Marker, `0` |
| `unopened_guard`, `device_open`, `version_0_1_0`, `capability_bytes` | `-8`, `0`, `1`, `0` |
| `incompatible_version`, `channel_open`, `control_0`, `unknown_control` | `-5`, `0`, `20563` (0x5053), `-5` |
| `second_channel_open`, `second_channel_control`, `closed_guard` | `0`, `20563` (0x5053), `-8` |
| `ABOUT_TO_UNLOAD`, `unload`, `after_unload_lookup` | Marker, `0`, `-1` (absent) |
| `memory_info`, `free_ram_bytes` | `0` and an integer byte count. One pair before the first cycle and one after each cycle. |

The `-8` values come from user-side handle checks. Keep every memory sample. Treat a missing marker, failure, panic, reset, hang, loss of responsiveness, or abnormal stock audio as a stop. Preserve the last log line, any panic text, terminal output and partial logs. Avoid force-closing the process, manual driver unload or automatic retries after a partial cycle. Wrong LDD hash, existing logs and missing single-cycle acceptance were deliberate emulator tests. Physical staging uses the accepted files and positive sequence. [M1-E results](M1_EMULATOR_FOLLOWUP.md).

## Open memory finding

**Verified observation, non-blocking.** Single-cycle free RAM was stable. Over 50 cycles the Build 450 emulator reported a 16 KiB drop and Build 254 a 20 KiB drop. Both stress logs were 18,738 bytes and free RAM fell in 4 KiB steps. **Candidate explanation.** File allocation on the RAM drive can account for a staircase of that size. The existing samples do not isolate file-system allocation, caching or driver retention. [Per-cycle evidence](../research/artifacts/m1-e-followup-2026-12-11/guest-results.json).

**Future regression test.** Before the baseline, preallocate a fixed-size buffer for 51 memory samples and 50 fixed-width cycle records. Collect the baseline and per-cycle results there and flush once after the final memory sample. Run a matched no-load control with the same buffer, sampling schedule and idle period. Compare the trends and post-idle residuals on both ROMs, and derive any acceptance tolerance from repeated control measurements. Audit and hash any future instrumented executable separately.

## Preserved emulator evidence

PsionEmulators remains pinned to `774e230e8f9e9c4cf188b164910f6bb8d54609c6`. The [validated compatibility and strict commands](M1_EMULATOR_FOLLOWUP.md#reproduction), [WP5 harness prerequisites](EMULATOR.md), [isolated emulator patch](../research/m1/emulator/strict-rom.patch) and [runtime and guest results](../research/artifacts/m1-e-followup-2026-12-11/) are the reproduction record. No change to the emulator's Build 450 audio behavior is needed for preparing these packages.
