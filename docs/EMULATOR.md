# WP5 automated emulator testing

WP5 adds local stock-OS boot, file transport and regression checks to M0. The native PsionEmulators harness reproduced the netBook System desktop on Builds 450 and 254. Remote Link transferred a harmless marker both ways on both builds. A diagnostic driver run remains pending. Use emulator evidence for development. Physical netBook acceptance still requires the separate [M1 operator test](M1_OPERATOR.md).

## Build and repeat

Use a separate PsionEmulators checkout. The verified revision is `774e230e8f9e9c4cf188b164910f6bb8d54609c6`. The native harness built with Apple Clang on macOS. The full upstream build links the CLI first and later stops on an optional profiling target that needs the Valgrind Callgrind header. The WP5 wrapper uses the pinned upstream build through the CLI link step. The card builder and Remote Link scripts use Node 22.23.4. The Python runner requires Python 3 and Git. [PsionEmulators source at the tested revision](https://github.com/joehaines/psionEmulators/tree/774e230e8f9e9c4cf188b164910f6bb8d54609c6).

```sh
EMU=/Users/jan/GitHub/psionEmulators
git clone https://github.com/joehaines/psionEmulators.git "$EMU"  # first time
git -C "$EMU" checkout --detach 774e230e8f9e9c4cf188b164910f6bb8d54609c6
# From the PsiSound repository
sh research/scripts/wp5_build_harness.sh "$EMU"
ROM=/Users/jan/GitHub/Psirom/osImages/netBook
RUNS=$(mktemp -d)
python3 research/scripts/wp5_netbook.py boot --emulator "$EMU" \
  --bootloader "$ROM/netBook_BL_v011_eng.bin" --os-image "$ROM/OS.IMG" \
  --build 450 --mode fat --real-timer --no-recpatch --out "$RUNS/fat-450"
python3 research/scripts/wp5_netbook.py boot --emulator "$EMU" \
  --bootloader "$ROM/netBook_BL_v011_eng.bin" --os-image "$ROM/OS 2.IMG" \
  --build 254 --mode fat --real-timer --no-recpatch --out "$RUNS/fat-254"
```

All files here are local. The runner checks the source hashes before and after each boot, stages disposable cards and starts each process with fresh guest state. Keep `card.img`, screenshots, serial captures and full run logs in private local scratch. The repository records compact JSON evidence only. The native serial script uses a private Unix-domain socket with no TCP connection or physical serial access.

The two paths exercise different code. `--mode raw` stages a copy of the EPOCARM OS image and the emulator takes its host-side copy/handoff shortcut. `--mode fat` builds an MBR/FAT16 card with `OS.IMG` and `WP5.TXT`, enables the native CF path and suppresses early synthetic handoff. The bootloader reads sectors through emulated ATA. The runner then checks progress into the System desktop. The emulator still helps with OS handoff and resets its emulated peripheral state. `--mode empty` is the splash-only control. [Card selection and handoff implementation](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/core/sa1100.cpp#L28446-L29150).

## Verified results

| Build | Mode and settings | Simulated time | Distinct sampled PCs | Sector drains | Final screen |
| --- | --- | ---: | ---: | ---: | --- |
| 450 | Raw shortcut, default patches | 93 s | 262 | 8 | System desktop |
| 254 | Raw shortcut, default patches | 93 s | 170 | 0 | System desktop |
| 450 | FAT16, default patches | 183 s | 342 | 27,281 | System desktop |
| 254 | FAT16, default patches | 183 s | 249 | 20,177 | System desktop |
| 450 | FAT16, 1× timer and no recording-exclusivity patch | 183 s | 346 | 27,281 | System desktop |
| 254 | FAT16, 1× timer and no recording-exclusivity patch | 183 s | 301 | 20,177 | System desktop |
| 450 | No card | 3 s | 45 | 0 | Bootloader splash, expected |

The original upstream variance threshold of 5,000 rejected all four desktop runs and accepted the splash. WP5 instead verifies the SHA-256 of the fixed System toolbar crop (columns 570–639, rows 0–354), excluding the clock. It also checks simulated elapsed time, PC diversity, card attach, FAT16 sector activity and available fault signals. The crop is a regression check tied to this revision and both known layouts. A UI change can produce a false failure. See the [boot matrix](../research/artifacts/wp5-2026-12-11/boot-matrix.json).

## Delivery, execution and retrieval

**Verified.** The FAT16 host writer read back the exact local OS image and marker. The v0.11 bootloader read both staged OS images through emulated ATA. Once the guest System desktop was up, RFSV32 opened on UART3 and round-tripped `C:\WP5.TXT` byte for byte. Opening `D:\WP5.TXT` through the same session returned `KErrNotReady (-18)` on both builds even though the drive list included `D:`. Guest CF file delivery and CF result retrieval remain unverified. RFSV32 on `C:` is the tested transport. [Transfer and application evidence](../research/artifacts/wp5-2026-12-11/transfer-and-app.json).

```sh
mkdir "$RUNS/plp-450"
node --experimental-strip-types research/scripts/wp5_plp.mjs \
  "$EMU" "$ROM/netBook_BL_v011_eng.bin" "$RUNS/fat-450/card.img" "$RUNS/plp-450" 22
```

Exit 2 means the C: marker round-trip succeeded and the guest CF open returned -18. The harness relays on UART3 with `--serial-attach` and `--serial-bridge-socket`. Avoid `--serial-poll-until` when booting from a card. That switch skips card attachment. Upstream's nonblocking relay can drop bytes under backpressure. Keep the readback check for executable delivery. [Native relay](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/harness/run.cpp#L1273-L1710), [RFSV32 client](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/frontend/src/lib/plp/client-spec.ts).

**Verified.** Two scripted taps at (78,89) at 20 and 20.20 simulated seconds, followed by Enter at 22 seconds, opened the stock Word app on Build 450 and the stock Data app on Build 254. The saved frame was observed at 38 simulated seconds. Those coordinates apply to the stock System screen and its existing first document. The checked-in PLP client supplies file operations. A general native Remote Link process-launch operation was not established.

```sh
PSION_TAP_HOLD_FRAMES=4 PSION_RTC_SEED=2d3f0b00 "$EMU/harness/run" \
  "$ROM/netBook_BL_v011_eng.bin" --device netbook --boot-seconds 3 \
  --card-path "$RUNS/fat-450/card.img" --post-attach-seconds 35 \
  --tap-seq 20 78 89 --tap-seq 20.20 78 89 --press-key 22 13 \
  --screenshot "$RUNS/word.pgm" --quiet-logs
```

### Diagnostic runner prepared for engineering review

The intended sequence is local source → [Synology build and artifact retrieval](BUILD_READINESS.md) → verify the review package → stage one phase → transfer to the disposable guest by Remote Link → launch via recorded input → collect and validate the guest log.

```sh
python3 research/scripts/wp5_netbook.py stage --emulator "$EMU" \
  --os-image "$ROM/OS.IMG" --build 450 --phase fingerprint \
  --package "$M1_REVIEW_ZIP" --out "$RUNS/staged-probe"
# Once a matching, translated ER5 OPO and a recorded input plan exist:
mkdir "$RUNS/probe-450"
node --experimental-strip-types research/scripts/wp5_plp.mjs \
  "$EMU" "$ROM/netBook_BL_v011_eng.bin" "$RUNS/fat-450/card.img" "$RUNS/probe-450" \
  22 fingerprint "$WP5_LAUNCH_PLAN"
python3 research/scripts/wp5_netbook.py verify-log --build 450 --phase fingerprint \
  "$RUNS/probe-450/fingerprint.log"
```

The launch plan JSON has `stage` (absolute staged directory), `launcher` (absolute path to the translated phase-specific `.opo`), and `taps` (recorded `[simulatedSeconds,x,y]` arrays between 45 and 100 seconds). The harness uploads the phase files and verifies readback, then uploads the launcher as `C:\WP5Run.opo`. Record the taps on the same ROM build and UI state. The resolver polls for a complete log, preserves the last partial log at the deadline, and validates the build, core-file hashes, phase and ordered lifecycle results. Stage `once` only with a passing fingerprint via `--prior-log`, and `stress` only with a passing `once.log` via the same switch. The CF image is available for future media tests and uses short file names under `PSIAUDIO`. The PLP runner transfers the full long filenames that the diagnostic expects.

**Open.** Translate the provided launcher in ER5 Program, record a repeatable launch sequence, and prove that the loaded guest exposes the pinned EKern and EUser bytes through `Z:`. Probe staging passed. The host validator accepted synthetic complete logs for all three phases and rejected truncated or mismatched variants. The custom executable launch plan, actual diagnostic result export and LDD lifecycle were not exercised on either emulator or device. A guest rejection after a patched emulator boot is a useful result. Never substitute guest checksums or rewrite the physical-package fingerprint to get a pass.

## Fault classification and timers

WP5 retains the native harness log and counters for CPU exceptions, searches emitted logs for panic/reset and memory fault strings, and detects host abnormal exits, a wall-clock timeout, early simulation stop, loss of PC diversity and missing desktop. The online diagnostic path also times out a missing terminal `result=` record. The no-card control established that a splash is distinguishable from the desktop. A 1 s wall-clock limit terminated a separate FAT16 run and produced an explicit timeout failure. Fault classification covers surfaced events. A guest panic visible only in an LCD dialog or an unlogged MMU fault may appear as missing progress instead of a named panic. Deliberate guest fault injection and positive panic-signature validation remain open. [Harness trap accounting](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/harness/run.cpp#L157-L187).

The default netBook OS counter runs at 10× the SA-1100's 3.6864 MHz oscillator. Both tested images also completed the FAT16 desktop smoke with `PSION_S7_REAL_OSCR=1`. That run still uses accelerated CF timing, patched bootloader PC Card power-up delays, fixed RTC seed, sleep/IRQ simulation and handoff workarounds. On Build 450 the native logs show Medata timeout literals shortened from 4 s to 100 µs. With `PSION_NB_NO_RECPATCH=1`, the generic kernel and device-table sharing changes disappear from the log. The separate SAC setup patches and page mapping still appeared for both images. Default-mode channel-sharing results are unsuitable as evidence for the original kernel behavior.

## SA-1100 audit

The following assesses model code. Boot and serial smoke offer indirect evidence for the subset they exercise.

| Area | Verified in emulator source | Open for PsiSound |
| --- | --- | --- |
| SSP | Separate SSP model with control, data/status and service IRQ logic. Some paths model immediate transfers and synthetic FIFO service. The real Series 7 audio branch explicitly excludes the netBook. | Original netBook wire framing, FIFO refill cadence and pin use. |
| MCP and SAC | MCP MCCR/MCDR/MCSR and codec commands are modeled. netBook routes its `0x7060–0x7077` ASIC-window accesses through SAC-style handlers and models separate UCB1200 controls through the ASIC. | Independent physical decode, codec and amp routing. |
| DMA | Six channel register windows and simulated completion IRQs. Generic SA-1100 DSR reports DONE A and start writes complete pseudo-transfers. Separate audio flows emulate delivery. | Descriptor contents, bus transfers, pacing, IRQ ordering and cache coherency on hardware. |
| GPIO | Direction, level, alternate function and edge-latch state with a composite GPIO 11–27 interrupt. NetBook card and power behavior inject some board events. | Pin mux state transitions and their electrical ownership. |
| IRQ | Pending, masks, IRQ/FIQ selection and source acknowledgement. Includes device-specific synthetic interrupts and scheduling assistance. | Original SSP bind, priority and timing. |
| MMU | Page walks, TLB/AP caches and abort tracking in the shared ARM core. NetBook setup includes seeded or repaired mappings and SAC pages. | Independent validation of EPOC virtual physical aliases and fault modes. |
| Cache | CP15 maintenance hooks, decode cache and modeled cache paths. Some maintenance operations are no-ops; fast execution paths simplify memory behavior. | Real write buffer, DMA visibility and cache timing. |

[SA-1100 bridge](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/core/sa1100.cpp), [SA-1100 CPU and TLB](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/core/sa1100_cpu.cpp), [ARM CP15 core](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/core/arm710.cpp).

### Audio and independent MAME comparison

The original netBook audio ROM binds `IrqSerial4Ssp` and configures `0x58007060/64`, writes samples at `0x5800706c`, and checks status at `0x58007074`. PsionEmulators models that slot as an ASIC/SAC route for netBook while separately synthesizing UCB1200 control responses. Stock playback over the modeled route could establish that its shims satisfy the ROM. It would leave the physical codec and wiring open. A direct claim that the original ROM streams netBook PCM through the SA-1100 MCP's `MCDR0` is unsupported by the verified trace. The upstream netBook audio harness checks MCP activity and cannot settle that question. [Original trace and mapping limits](SSP_OWNERSHIP.md), [Emulator audio routing](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/core/sa1100.h#L1870-L1915), [Upstream netBook audio harness](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/harness/netbook-audio-harness.cpp).

**Independent source reference.** MAME's netBook driver uses an SA-1100 CPU, shared SA-1110 peripheral implementation and an ASIC14 THERA model. It has UART3 and an ATA card slot. Its v0.11 BIOS SHA-1 matches the local bootloader. Its quickload path copies the OS into RAM and patches the in-memory bootloader. MAME marks netBook as not working. Its generic 8 kHz Psion A-law codec and the board driver's `MSM7716` TODO supply an alternative hardware lead. The same driver has an explicit SSP/ADS7843 touch-support TODO. MAME was reviewed as source and was not run. Neither model independently identifies the codec or maps the physical SSP path. [MAME netBook/Series 7 driver](https://github.com/mamedev/mame/blob/master/src/mame/psion/psion7.cpp), [MAME generic Psion A-law codec](https://github.com/mamedev/mame/blob/master/src/mame/psion/codec.cpp), [MAME SA-1110 peripherals](https://github.com/mamedev/mame/blob/master/src/devices/machine/sa1110.cpp).
