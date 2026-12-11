# PsiAudio — development specification and Codex execution brief

**Version:** 0.3 (M0 execution baseline) | **Date:** 2026-12-10 | **Physical target:** Psion netBook, EPOC32 ER5 1.05 Build 450, StrongARM SA-1100

## 0. Instructions for Codex

Act as the embedded/kernel engineer responsible for developing PsiAudio. Treat this document as a staged engineering plan, not an instruction to implement all milestones at once. Start with **M0 (research, audio-path decision and reproducible build infrastructure)**. Inspect available inputs and report readiness. Produce a research-only result when required inputs cannot be accessed; do not mistake that result for a passed implementation gate. M0 may optionally build a no-MMIO diagnostic artifact if the ABI and build are established. All target loading/opening/closing/unloading belongs to M1, requires operator approval/execution and returned logs. Stop at each hardware acceptance gate and provide the operator with explicit instructions, a test package and expected results. Do not mark a hardware gate passed without actual evidence.

- Use `$PSISOUND_ROOT` as the default local project/workspace root on macOS, with `zxosg/psisound` as the intended remote (confirmed empty on 2026-12-10) and PsiAudio as the driver/API name. Use `$PSIROM_ROOT` as the candidate read-only research checkout. Verify both paths and their Git status before creating files. In a different environment, resolve explicit operator-approved equivalent roots, record them in `docs/INPUTS.md`, and never assume the macOS paths are mounted. The reported PsiSound folder contained only plan documents, not a Git repository; preserve those documents. M0 may create local research artifacts directly under that workspace without Git initialization. Do not create a nested PsiAudio checkout. If the repository has no initial commit, propose a first commit for approval; a feature branch is appropriate only when an existing repository and base commit are confirmed. Do not initialize a repository, publish or push without operator agreement. Preserve uncommitted changes. Do not alter Cinema, PatiSonic, the original ROMs or SDK globally. No automatic push, merge, reboot, flash, ROM patch or live kernel write.
- Reuse the existing `psion-toolchain` CLI, ER5 cross compiler and SDK on the Synology SDK host where available. Discover the actual commands (`psion --help`, `psion doctor`, reference build) rather than assuming options. Prefer an isolated build workspace. The previously used SDK path is `/psion/epoc_cpp_sdk`. Use the transactional PLP deployment mechanism and its device lock if available. Ask the operator to authorize deployment of experimental kernel binaries. Do not run competing PLP sessions.
- Use ARMv4-compatible ARM code, ER5-compatible C++ and the existing petran/makesis workflow. No modern C++ runtime or dependencies on later Symbian EKA2 APIs. Verify the compiler ABI and kernel class layouts. Assign unique development UIDs, avoiding existing Cinema/PatiSonic UIDs; document them and use a separate device name.
- Treat every reverse-engineered function label, signature, ordinal and structure layout below as a candidate until independently validated against the target ROM. Do not fabricate missing ABI definitions. Log evidence and confidence, and stop if a safety-critical interface remains unresolved.
- Read reference source and binaries as research material. Write original implementation code. Record licenses, avoid distributing proprietary ROM images/SDK files or extracted code, and do not copy GPL or other third-party code into a differently licensed project without an explicit licensing decision. No public release until licensing is reviewed.
- Every milestone: produce a small reviewable commit when a repository is available (otherwise a local patch/file set), test logs, build commands, artifact hashes, known limitations, rollback instructions, and an updated `docs/STATUS.md` with the next action. Do not silently skip failed tests.

## 1. Goals, limits and product requirements

PsiAudio is a standalone installable ER5 sound extension for multimedia applications, not a ROM replacement. Two goals are independent: (1) mitigate CF-induced playback discontinuities, and (2) expose linear PCM with higher audio bandwidth than stock 8 kHz A-law. First prove the 8 kHz-class format and clock with programmed I/O (PIO, M3), then prove DMA playback at that rate (M4), then validate CF resilience (M5) before extending rates (M6).

- V1: signed little-endian PCM16 mono input; convert to the proven native hardware serial format (SSP is the leading candidate, not an accepted backend until M0); advertise measured supported sample rates and native effective precision, not an assumed DAC bit depth. Playback only, no recording, no mixer, no stereo, no global audio server replacement initially.
- Nominal target profiles: 8 kHz baseline, 16 kHz multimedia, 22.05/24 kHz music (choose actual supported rates after measurement). 12 kHz may be an intermediate profile. Do not claim exact 24 kHz from SavaJe alone: the user reports 24 kHz-class playback, but the inspected divisor table included nominal 22.05 kHz and a 44.1 kHz-to-22.05 kHz path.
- Maintain stock audio operation when PsiAudio is not using the hardware. Refuse concurrent ownership safely. Preserve touchscreen, CF/PCMCIA, serial/IR, system power behavior. Initial bring-up can require manual exclusion of native sound, but release must enforce exclusion in the kernel.
- Optional later legacy PDD or hook: repair stock A-law applications. Do not make it a dependency for new PCM playback. No permanent ROM changes in V1.
- No automatic start at boot; install/remove by SIS, explicit load and open. Provide recovery instructions before the first privileged test; keep current boot CF and verified RAM/data backup available. A netBook reset may lose unsaved RAM contents.

### Target and acceptance scope

Build 450 is the primary research ROM and the sole physical hardware target. Prioritize its kernel ABI, MMU mappings, SSP ownership, DMA, PCM playback and hardware diagnostics. Physical acceptance at every milestone requires evidence from a netBook with the verified running Build 450 fingerprint. Existing later-stage timing, resource, restoration and capture criteria apply to that target.

Build 254 remains a static cross-check and emulator compatibility and regression target. Retain the applicable strict-emulator tests and report those results separately. No physical Build 254 test is required or credited for acceptance. Avoid Build 254-specific hardware workarounds unless needed by the shared architecture. Emulator results make no claim of physical Build 254 compatibility.

## 2. Research baseline and local inputs

User observations: RAM-only audio is clean; unrelated CF reads disturb RAM-only audio; video decoding does not materially change the result; native CF and CF via PCMCIA adapter reproduce the symptom; clicks recur at the same movie positions and track application volume. These are observations, not proof of interrupt masking or FIFO starvation. DMA helps only if bus arbitration lets it service SSP while CF is active.

Locate these inputs in the local Psirom workspace, including `$PSIROM_ROOT/osImages/SavaJe/savaje-os.img` if present on macOS. Match hashes below to the copies used during this investigation. Do not require the exact upload filenames in the local repo; identify by hash and header.

| Input | SHA-256 |
|---|---|
| `OS 2.IMG` | `290cf0f2f30b88cb4d4f1eef0cd0783384b1337ac8c834abf45323a6ce611b9e` |
| `EKern.exe` | `ae72478c5bf1e44a6c20c4ded1e0fee9f6104f6a6a9a42b7a9265d54a7b3624d` |
| `ESound.ldd` | `7325a922efbf9f210080b5e048b3edc38e8398045bc44b2b1b51626f04047838` |
| `Esdrv.pdd` | `54f442963f4c4b5838422159958cc4865a4ff30da49cd667598aaceeaf1e2742` |
| `savaje-os.img` | `16d724b6ad42723eb39184dbcd39362a982bdda47b345a446d68a4ee678d3a05` |

### 2.0 Input readiness and repository discovery

Record each input independently as AVAILABLE (with evidence/path/ref), UNAVAILABLE (checked, not found), or AWAITING OPERATOR ACCESS (not yet reachable or authorization required). Do not infer access from a path in a prompt. Maintain `docs/INPUTS.md` with source, exact resolved path, size, revision/hash, access result, missing prerequisite and next action. Seed it from the companion `docs/INPUTS.md` evidence record supplied with v0.3; preserve the historical analysis-environment hashes and command output, and append a separate local verification record with UTC timestamp, exact executed command, tool/version, output, match/mismatch and target-ROM fingerprint evidence. Never overwrite the historical expected hashes with mismatching local values.

GitHub read-only discovery on 2026-12-10 confirmed:

| Input | Remote evidence | Local/runtime readiness |
|---|---|---|
| Driver repository | https://github.com/zxosg/psisound — public, empty, default branch reported as main | Actual checkout and initial commit not verified |
| Research repository | https://github.com/zxosg/psirom — private, main | Local checkout unverified |
| ROM input | `osImages/netBook/OS 2.IMG` (10,989,824 B), `OS.IMG` (14,648,032 B) | Confirm hashes against local copies and running target |
| SavaJe | `osImages/SavaJe/savaje-os.img` (3,068,480 B) | Local access and target compatibility unverified |
| ROM tools | `Tools/psirom.py`, `Tools/rom_roundtrip.py`, `docs/ROM-FORMAT.md`, `osImages/netBook/export_254_comparison/manifest.json` | Review existing extraction tools before creating new ones |
| SDK/build/PLP | Known historical Synology workflow; `zxosg/psion-toolchain` not resolved through GitHub in this check | Awaiting verified local/SSH access; not proof of absence |
| Running netBook, ROM fingerprint, board revision and measuring equipment | Not accessible through GitHub | Awaiting operator evidence |

Additional local inputs to inventory: compiler/linker/import libraries, SDK headers and license terms, toolchain CLI, SSH access, reference app build, target device identifier/backup, and availability of external audio capture or logic analyzer. The uploaded input hashes above were rechecked against the five original files in the analysis environment during v0.3 preparation; exact paths, sizes, SHA-256 command and its output are preserved in the companion `docs/INPUTS.md`. GitHub file sizes alone do not prove hash identity or the running device ROM. The private repository document `docs/ROM-FORMAT.md` was directly fetched successfully on 2026-12-10 (branch `main`, Git blob SHA `b2f450269a7c23b065a93bebc8fd5fcff0c7cc50`); its CacheLdd mapping section references the netBook R5 `EKERN.LIB`. This is a useful lead, not ABI proof. Verify the actual local file and SDK archive before relying on them; a Git blob SHA is not a SHA-256 binary digest.

The Psirom repository also contains `osImages/netBook/CacheLdd_netbook_test/README.md`. That experiment documents remapped EKern imports and a reported device reset; the cause remains unconfirmed. Treat this as a cautionary precedent: successful linking/loading does not establish ABI correctness, resource ownership or functional safety. Reuse its documented mapping research, not its experimental ROM modification workflow. Do not copy proprietary ROMs or SDK material into the public psisound repository.

References (pin revisions and note licenses):
- PsiBoost: https://github.com/danieledge/psiboost — `uart/pbuart.cpp`, `hook/pbhook.cpp`, `ekern_rom.def`, build scripts, `docs/how-it-works.md`. Reference for ER5 driver ABI, not a netBook-compatible import library as-is.
- PsiAmp: https://github.com/danieledge/psiamp — `dev` branch, `app/paengine.cpp`, native audio baseline.
- psion-core: https://github.com/danieledge/psion-core — ER5 build/tooling conventions.
- PsionEmulators: https://github.com/joehaines/psionEmulators — emulation reference, not definitive board documentation.
- OpenPsion: https://sourceforge.net/projects/linux-7110/ — historical hardware research.
- Intel SA-1100 Developer's Manual: https://stuff.mit.edu/afs/sipb/contrib/doc/specs/ic/cpu/arm/sa1100-techref.pdf ; specification update: https://stuff.mit.edu/afs/sipb/contrib/doc/specs/ic/cpu/arm/sa1100-update.pdf . Review DMA §11.6, SSP §11.12, PPC, MMU/cache, interrupt and memory controller chapters. The checked manual edition is August 1999, order 278088-004; record document revision, hash and applicable silicon errata in the research report. Verify CPU stepping and errata. Do not conflate SA-1110/SA-1111 with SA-1100.
- Linux SA1100 register definitions: https://codebrowser.dev/linux/linux/arch/arm/mach-sa1100/include/mach/SA-1100.h.html ; SSP reference: https://github.com/torvalds/linux/blob/master/arch/arm/mach-sa1100/ssp.c .

### 2.1 Reverse-engineering leads (not a callable ABI)

The individual driver extracts and full ROM represent different builds. The earlier analysis located 769 EKern exports in the standalone kernel and 755 in `OS 2.IMG`; revalidate both. `OS 2.IMG` ESound code starts at `0x50290034`, Esdrv at `0x50293B24`; the earlier standalone variants start at `0x50293784` and `0x50297274`. EKern starts at `0x50004000` in both. Generate per-ROM maps, not a universal hardcoded address table.

| Candidate service | Ordinal | Address in OS 2.IMG |
|---|---:|---|
| SSP control register 1 | 43 | `0x5000759C` |
| SSP frame/clock config | 486 | `0x50007558` |
| SSP transmit write | 487 | `0x500075DC` |
| SSP enable | 488 | `0x50007588` |
| SSP mode | 489 | `0x500075B4` |
| SSP status write/read | 492 / 494 | `0x50007600` / `0x500075F4` |
| SSP receive read | 493 | `0x500075E8` |
| DMA channel object constructor | 557 | `0x500146E4` |
| DMA open/close | 550 / 556 | `0x50014724` / `0x5001472C` |
| DMA stop | 551 | `0x50014730` |
| DMA transfer/init variants | 552, 554, 555, 561 | Resolve individually |
| DMA remaining count query | 553 | `0x50014894` |
| DMA device configuration read/write | 590 / 613 | `0x50006528` / `0x50006548` |
| DMA control set/clear | 614 / 585 | `0x500065B4` / `0x50006568` |
| DMA status | 591 | `0x50006590` |
| DMA A address/count write | 609 / 611 | `0x500066B0` / `0x500066D4` |
| DMA B address/count write | 610 / 612 | `0x500066F8` / `0x5000671C` |
| DMA A/B address/count reads | 586–589 | Resolve individually |
| DMA available buffer | 607 | `0x50006768` |
| IRQ/FIQ mask save/restore | 168 / 330 | Resolve individually |

Additional full-ROM leads: DMA allocation `0x5000520C`, ownership acquire/release `0x500109C4`/`0x50010A3C`, physical translation `0x5000C8C8`, memory segmentation `0x5001489C`, transfer scheduling `0x5001499C`. `Medata.pdd` at `0x50086280` is a CF/ATA research lead. Confirm these by actual disassembly, callers, exports and runtime platform fingerprint. Some may be private/non-exported; avoid calling them directly unless ABI and build-specific safety are demonstrated.

In standalone `Esdrv.pdd`, PDD vtable `0x5029CBCC`: offsets `+0x40` set playback config, `+0x4C` start playback (`0x50297F60`), `+0x50` stop playback, `+0x68` start recording (`0x50298184`). Prior playback/recording labels were corrected by matching LDD call sites. Playback starts with candidate SSP settings DSS=13 (14-bit), FRF=1 (TI), SCR=15 (nominal 8 kHz). Original A-law decode table at `0x5029C9CA` in that build. Its serial packing uses the next sample's sign; do not discard this dependency.

SavaJe native audio routines in file offsets `0x3A8A0–0x3B05C`; rate selection `0x3AA30`, SSP init `0x3AAD4`, playback loop `0x3AB34`. Its divisor candidates 15, 11, 7, 5, 3, 2 correspond to nominal rates 8000, 11025, 16000, 22050, 32000, 44100. Actual sample timing, frame structure and higher-level resampling need verification. Do not assume UCB1200 is the SSP-connected DAC.

Hardware facts to recheck: SSP registers physical `0x80070060` SSCR0, `0x80070064` SSCR1, `0x8007006C` SSDR, `0x80070074` SSSR; candidate EPOC mapping `0x580070xx`. DMA base physical `0xB0000000`, candidate EPOC mapping `0x58010000`, six channels, 32 bytes/channel. SSP TX is DMA request selector 14, not a fixed DMA channel number. Derive DDAR field encoding from SA-1100 manual, including width, direction, burst and endian; do not write an unverified magic constant. The August 1999 manual (order 278088-004) has contradictory TX alignment wording: §11.12.7.4, printed p.11-174 ([page 324](https://intel.manymanuals.pl/hardware/strongarm-sa-1100/user-manual-5128/324)) calls for left-justified data for both programmed I/O and DMA, CPU word-wide MMIO, and DMA halfword accesses with four halfwords per burst. §11.12.9.1, printed p.11-175 ([page 325](https://www.manualsdir.com/manuals/126682/intel-strongarm-sa-1100.html?page=325)) describes right-justified TX. Do not choose an alignment solely from either paragraph, assume that CPU and DMA necessarily differ, or transfer the Linux convention blindly. M0 must construct distinct candidate CPU and DMA packing vectors from native driver behavior, documenting which bits would be sent; M3 must verify PIO framing, and M4 must compare DMA wire frames with the validated PIO reference. Observed serial frames using diagnostic patterns are decisive. Audio capture can establish functional playback/rate but cannot prove exact wire alignment, especially low-order bits; label any such result provisional. See also §11.12.7.5 and §11.12.9.3 for shared MCP/SSP pins, alternate GPIO assignment and MCP precedence. SSSR ROR indicates receive overrun, not TX underrun. Do not use the unrelated MCP ATU as an SSP underrun flag.

## 3. Architecture and interface

The diagram is the **conditional SSP design**, not a completed hardware decision. Keep the public PCM API, queue and lifecycle independent of the peripheral. Record the M0 decision in `docs/ADR-001-AUDIO-PATH.md`; if another route is proven, replace only the backend assumptions and revise M2–M6 before implementation.

```
Cinema / PatiSonic / PsiAudioTest
          RPsiAudio client API
          PsiAudio.ldd (exclusive channel, request queue, lifecycle)
          PCM16 ring -> frame packer -> DMA A/B staging
          ER5 resource/IRQ/memory/cache adapter (verified ABI)
          SA-1100 DMA -> SSP -> board audio converter
```

Separate platform-independent ring/packing/state code from kernel/board-specific code. Initial LDD may contain the entire hardware backend; split into PDD only if required by the verified ER5 architecture. Native/legacy adapter is optional later.

Proposed API (names and types provisional; implement with verified ER5 descriptors/request completion): `Open`, `GetCaps`, `Configure(rate, format, blockSize)`, asynchronous `Write`, `Start`, `Pause`, `Resume`, `Drain`, `Stop`, `SetVolume`, `GetPosition`, `GetStats`, `Close`. Explicitly distinguish write accepted/copied vs audio played. Reject unsupported modes. Position in consumed source frames with documented DMA/FIFO latency and wrap-safe 64-bit accounting; monotonic across streaming; reset policy explicit. No direct user-supplied physical pointers. Validate descriptors, lengths, state and permissions.

State machine: CLOSED -> OPEN -> CONFIGURED -> PRIMED -> RUNNING -> DRAINING/PAUSED -> STOPPED -> CLOSED; any failure -> ERROR -> cleanup -> STOPPED/CLOSED. Serialize configuration and ownership; one owner, one DMA channel, no hidden sharing. Use bounded asynchronous requests, cancellation and backpressure. Do not hold global IRQ/FIQ mask during copying, conversion, allocation, file I/O or waits.

Initial memory budget: 32 KiB PCM ring (configurable to 64 KiB), two 4096-byte DMA staging buffers, preallocated aligned DMA-safe memory; target <=96 KiB total playback-related data allocation excluding code/app. Use two physical descriptors A/B with explicit ownership states; never overwrite in-flight memory. Start with 4 KiB per DMA buffer, later test 1/2/4 KiB and larger only after confirming count/alignment limits. At 16 kHz with one 16-bit word/sample this gives 128 ms per buffer, 256 ms total; at 24 kHz 85.3 ms per buffer. The steady-state software refill margin is one buffer, not two. Recalculate if wire protocol uses additional frames per sample.

Use a verified cache-clean/write-buffer-drain path before DMA consumes data, pin/translate every DMA region, and verify physical contiguity/boundaries. Keep ISR short: acknowledge only verified status bits, update counters, schedule DFC/worker, handle completion ordering and stop races. Preformat data outside ISR. Manage RX side (full-duplex SSP) without corrupting data or triggering overrun storms. Respect clock/pin/power sequencing, prime FIFO and handle the last in-flight frame. Never release DMA memory before stopping and quiescing DMA. Reuse EPOC allocation/ownership when possible; if native high-level DMA API does not support SSP, use verified allocation plus low-level scheduling. Do not claim a free channel merely from reading its RUN bit.

Silence fallback must generate valid wire frames with correct boundary lookahead; ramp transitions if appropriate. Count application starvation separately from late DMA refill, DMA error, receive overrun and inferred hardware gaps. Never hide faults by silently discarding data. Prefer hardware mute/volume if verified, else saturating fixed-point PCM gain outside ISR. Test low initial volume and speaker protection.

## 4. Milestones and acceptance gates

| ID | Deliverable | Gate |
|---|---|---|
| M0 | Audio-path decision + ROM/SDK/ABI audit + reproducible baseline build | M0-A path decision and M0-B build readiness pass; research-only outcome allowed, not an implementation pass |
| M1 | Minimal LDD + user-mode test executable | Safe load/open/close/unload on target |
| M2 | Read-only diagnostic driver + stock-audio CF test | Baseline captured, no regressions |
| M3 | Exclusive PCM programmed-I/O proof on selected backend | Clean linear baseline, valid framing and restore |
| M4 | RAM-only double-buffered DMA | Stable 8 kHz-class PCM and verified ownership |
| M5 | CF stress validation | No measured or audible gaps in agreed tests |
| M6 | Streaming, higher rates, volume and lifecycle | Stable measured 16/22/24 kHz-class operation |
| M7 | Application integration and release hardening | Cinema/PatiSonic and stock-audio regression pass |
| M8 | Optional legacy PDD/hook | Separate design review and compatibility testing |

### M0 — Establish reproducible evidence, audio-path decision and toolchain

**M0-A — Mandatory audio-path go/no-go.** Trace the matching target ROM from application request to LDD, PDD vtable, kernel import ordinal, actual MMIO register, pin routing, clock/power and board converter/amp controls. Independently compare SavaJe native paths and available board-level references (schematic, chip markings, board photographs, historical Linux and emulator sources). Explicitly resolve whether SSP or MCP drives playback, whether either shares pins/resources with another function, and what is unknown about converter identity and precision. PsionEmulators' UCB1200 identification is a lead only. Do not infer a physical board trace solely from emulator code. Confirm the ROM under analysis matches the target build; if not, report the finding as a candidate for that ROM only. Record evidence with ROM hash, exact offsets/instructions, citations and confidence. Output `ADR-001-AUDIO-PATH.md` with one decision:

- GO-SSP: every mandatory evidence item in the checklist below is satisfied; the matching target-ROM playback chain reaches SSP and the physical netBook playback route from SSP pins to converter/amp/speaker is established by corroborating board evidence. No unresolved contradiction affecting safe implementation. Exact converter identity or effective bit depth may remain open only when the physical route, safe ownership and required control interfaces are established; list residual uncertainty and the later hardware gate that resolves it.
- REDESIGN: credible evidence establishes MCP or another interface; update architecture, MMIO rules and M2–M6 objectives before implementing that backend.
- HOLD: target ROM mismatch, route not established, conflicting evidence or missing input. **ROM writes to SSP registers alone, even from two operating systems, do not establish the speaker path.** Emulator-only evidence is insufficient. Continue non-hardware research and mock/host tests only. A no-MMIO M1 diagnostic artifact may be prepared if its separate ABI gate is satisfied; no backend-specific writes or DMA transfers. Any M1 execution while this gate is held needs separate explicit operator approval and cannot count as audio-path acceptance.

Mandatory M0-A evidence checklist (record PASS / FAIL / UNKNOWN, evidence references and reviewer conclusion for each item in `docs/ADR-001-AUDIO-PATH.md`):

- [ ] Target model/board revision and ROM identity established; analyzed ROM hash is tied to the running target through an independently verified fingerprint, not just its filename or version label.
- [ ] Playback (not recording) call chain from LDD/PDD to kernel/MMIO verified against original instructions; competing MCP/other routes checked.
- [ ] SA-1100 SSP pin multiplexing, clock/frame configuration and relevant board power/mute/amp control paths traced; shared resources and potential conflicts documented.
- [ ] Independent board-level evidence establishes the physical SSP-to-converter-to-speaker route for the target revision: e.g., schematic/netlist, reliable board trace/continuity documentation, identified component/pin connections, or independently documented native signal measurements that establish the route. ROM call chains, pin-mux code and emulator behavior are supporting evidence, not substitutes for this item.
- [ ] Contradictory UCB1200/MCP references resolved as far as playback routing and ownership are concerned; remaining codec identity, precision and frame-packing questions are explicitly scoped to later gates with no unresolved safety-critical conflict.

If any item is FAIL or UNKNOWN, the result is HOLD (or REDESIGN if another route is established). If board evidence is unavailable, state what observation or documentation would close the gap; do not promote the gate on plausibility. M0 does not authorize loading any experimental driver or performing live MMIO writes. Any new passive board measurement requires a separately agreed operator procedure; no hardware acceptance is claimed during M0.

**M0-B — Build/ABI readiness (independent of M0-A).**

1. Inventory source/SDK, build reference, available ROM extraction tools, disassembler, device OS version, CPU/device identifiers using the statuses in §2.0. Preserve hashes of inputs; keep proprietary binaries out of git. Record actual repository/branch or document-only workspace.
2. Implement or reuse host scripts to extract ROM file header/code/export tables, decode import stubs, map ordinals and compare builds. Verify relevant instructions against original bytes, treat literal pools as data. Output JSON/CSV + human-readable maps with ROM SHA, offsets, source bytes, candidate ABI, callers, confidence. Recover exact `DLogicalDevice`/`DLogicalChannel` layout and kernel import conventions using PsiBoost/SDK and target binary evidence. Identify a safe runtime fingerprint; reject unsupported builds before unsafe imports or MMIO (include a user-mode preflight before loading an ABI-specific LDD).
3. Audit original sound PDD/LDD, kernel SSP and DMA allocator, ISR callbacks, cache/memory APIs, power management and `Medata.pdd`/PCMCIA call chains. Resolve SSP resource acquisition and release, DMA allocation failure cleanup, callbacks and hardware address mapping. Confirm whether any suitable DMA APIs are exported. Document exact evidence for each proposed call, class size, alignment and return convention. Record unknowns; no writes to real hardware.
4. Reconstruct native serial-frame packing from both OS images. Build host-side candidate vectors: silence, zero crossing both ways, min/max, positive/negative DC, alternating sign, walking bits and block boundaries. Compare native A-law conversion results. Keep CPU word-write representation, logical wire frame and DMA halfword representation separate; document both alignment hypotheses and the M3/M4 capture procedure. Derive rate candidates, not claimed measured rates.
5. Produce `docs/INPUTS.md`, `docs/ADR-001-AUDIO-PATH.md`, `docs/ROM_ABI.md`, `docs/HARDWARE.md`, `docs/TEST_PLAN.md`, `docs/STATUS.md`, scripts/tests and reference build log if accessible. Optionally prepare a buildable minimal no-MMIO LDD if its ABI and build are established; M0 never loads a driver on target.

M0 exit states: **PASS** only when audio-path decision and build/ABI readiness pass; **RESEARCH-ONLY / BLOCKED** when build host, target ROM or required evidence is unavailable, with verified findings, missing inputs and reproducible next steps; **REDESIGN REQUIRED** if another backend is indicated. Never label a research-only result a passed implementation gate. M1 is the first target hardware acceptance gate. M0 confirms readiness to attempt the minimal load test, not successful target loading. Report M0-A and M0-B separately even when their outcomes differ.

#### WP5 — Automated emulator testing

Build the pinned native PsionEmulators harness in a separate checkout and use MAME as an independent source reference. Boot local netBook Builds 450 and 254 on disposable media. Check the original input hashes before and after each run. Record launcher and desktop state, boot and protocol evidence, fault signals and timeouts. Audit the SSP, MCP, DMA, GPIO, IRQ, MMU and cache models, including timer accelerations, simulated hardware responses and in-memory ROM patches. Distinguish the ROM's SSP-style accesses from claims about the physical codec.

Use CompactFlash for boot and investigate both guest media access and Remote Link for application delivery and log retrieval. Prepare the pipeline from isolated Synology build through artifact retrieval, emulator execution and structured result collection. Verify a benign guest launch before considering the diagnostic workflow. Keep stock smoke, diagnostic results and physical device acceptance separate. Document the pinned revision, commands, results, limitations and open work in [docs/EMULATOR.md](EMULATOR.md). This work package does not authorize loading the diagnostic, changing reference ROMs, uploading private inputs or starting physical M1.

### M1 — Minimal safe LDD

Create or complete a minimal `PsiAudioDiag.ldd` and `PsiAudioTest.exe` (console first). M1 owns all target load/open/close/unload acceptance; M0 build success is not M1 completion. The operator runs the Build 450 fingerprint-only stage and returns the original log. Review the exact core-file fingerprint before any driver transfer. Single-cycle and 50-cycle stress each require separate approval and returned logs. Preflight ROM/board compatibility in user mode before loading; unknown or mismatched target must not attempt the load. Device entry point, version/capabilities request, one harmless deterministic control, close/unload. Rebuild verified kernel import library scoped to target build. Runtime whitelist before invoking private/platform-specific services or MMIO; unknown ROM/device returns `KErrNotSupported`. No hardware register access in M1. Test invalid handles, duplicate open, invalid request, 50 load/open/close/unload cycles, memory baseline and stock audio before/after. Produce SIS or manual test package using verified conventions. Hardware gate must be executed by operator and logs returned.

### M2 — Diagnostics and reproducible stock baseline

Read only documented side-effect-free SSP controls/status, interrupt masks/pending, OS timer, DMA config/status (not SSDR, not clear-on-read/ack registers). Snapshot with timestamps and bounded RAM trace, dump only after playback. Do not install a runtime hook or alter native ISR unless a separate review establishes safe instrumentation. Measure overhead by A/B with tracing off/on. Build native RDevSound baseline using pre-generated RAM sine/silence and a separate CF reader. Log actual buffer config, submitted/played bytes if meaningful, request completion latency, CF read start/end and size, trace timestamps. Sweep both CF slots and 512 B/4 KiB/32 KiB reads; include RAM-only, known problematic movie, and idle. Compare real audio capture or logic analyzer if available. SSSR/periodic polls may miss short gaps; distinguish direct measurement from inference. Optional later ISR-entry instrumentation only after safe ROM-specific hook review. Gate: clean RAM baseline and reproducible CF-related disturbance without diagnostic-induced regression, or document inability to reproduce.

The optional Build 450 read-only page-table snapshot requires its own engineering review and approval. See [MMU mapping](MMU_MAPPING.md#proposed-m2-read-only-diagnostic).

### M3 — Linear PCM PIO reference

Require M0-A GO for the selected backend and M1/M2 acceptance before backend-specific writes. If the route is not SSP, revise this gate first. Before any MMIO write, prove exclusive SSP resource ownership, power/mute/amp setup and rollback; never assume closing native app suffices. Use native setup sequence and resource APIs where verified. Generate bounded RAM pattern/sine at low gain; no file streaming yet. Start/stop with timeout; verify serial TX words and actual rate with logic analyzer/oscilloscope where available. Record expected vs observed wire frames using walking-bit/alternating patterns at known safe gain. Without wire capture, use calibrated external audio capture for provisional functional and rate checks only; exact alignment remains open and must not be reported as verified. Handle lookahead across buffer boundaries; test positive/negative samples and zero. Confirm stock audio, touchscreen, power and serial after close, and 20 repeated cycles. A clean PIO baseline validates formatting and clock only, not CF resilience. If the ownership or restore protocol is not understood, stop instead of forcing SSP registers.

### M4 — DMA playback from RAM

Require the M0 backend decision and accepted M3 reference. Acquire DMA through verified ER5 allocator and register only the allocated channel's IRQ. Channel number (0–5) and SSP TX peripheral request selector (candidate 14) are distinct; prove ownership through allocator/IRQ registration evidence and readback. Fail safely and roll back acquired resources when unavailable. Before enabling RUN or arming A/B, verify every physical buffer range is accessible to DMA, pinned, correctly aligned, contiguous within each descriptor, and coherent after cache clean/write-buffer drain. Verify DDAR direction/device mapping/width/burst and applicable stepping errata; SSP uses halfword accesses and four-halfword bursts per the cited manual, pending silicon validation. Do not use a fixed channel number or infer ownership from idle status. Record an explicit pre-enable checklist and reject an incomplete proof. Compare DMA wire patterns against M3 PIO reference; if only audio capture is available, mark framing equivalence provisional and keep the exact alignment gate unresolved. Begin with a short finite transfer, then repeated two-buffer A/B transfers from RAM at same rate/gain as M3. Verify completion ordering, physical addresses, no duplicate/drop, cancellation and normal drain; DMA hardware servicing independent of CPU interrupts. Record stats without ISR logging. Fault injection: unavailable channel, empty queue, invalid length, abort during A or B, client death, timeout, repeated start/stop. Test with unrelated serial/IR activity if supported. Gate: 10 min RAM sine clean; zero DMA errors and unintended gaps; 50 cycles without persistent resource leak; native audio and other peripherals still functional. Do not advance to higher rate until this passes.

### M5 — CF resilience (primary outcome)

Compare native, PIO and DMA at matched rate, gain, source and CF workload. Start with preloaded PCM; then real movie workload. For native CF and PCMCIA adapter, run 512 B/4 KiB/32 KiB reads plus realistic bursts, each at least 10 min; repeat known-clicking video at least 3 times. Include serial traffic/GUI/video stress after isolated tests. Compare CF throughput and latency, driver CPU overhead, DMA completion delays, minimum ring occupancy, actual playback gaps and external capture. Use checksums of read data to verify no storage corruption. Proposed acceptance: zero unintended audio discontinuities detectable by capture and zero observed DMA errors/late refills/queue underruns in required tests; if no external capture, label result provisional and do not claim zero physical gaps. If DMA still clicks with descriptors armed, prioritize bus contention, frame/clock/power, RX overrun and chip errata rather than increasing app buffers blindly. Only consider CF-driver changes after independent evidence and separate approval.

### M6 — Streaming and high-quality modes

Add async PCM16 API, ring queue, rate negotiation, volume/ramp, pause/resume/drain/stop and position/statistics. Test 16 kHz first, then 22.05/24 kHz-class rates and optional 12 kHz; measure actual frequencies and return them via `GetCaps`/config. Avoid changing format or clock while DMA active. Use original music/sweep from RAM, then CF streams. Test block boundaries, silence on true starvation, queue saturation/backpressure, stop during pending write, client crash, suspend/resume and wake; until suspend protocol is verified fail safely or stop before suspend, not a silent unsupported release feature. M5 stress must be repeated at highest supported rate. Measure CPU and memory. Report audio effective bit depth only if proven by hardware protocol/capture; PCM16 input is not a claim of 16-bit DAC.

### M7 — Cinema and PatiSonic integration

Only after driver acceptance, propose separate application feature branches. Add `RPsiAudio` optional backend, capability negotiation and graceful stock fallback when driver missing/unsupported. Cinema chooses supported ~16 kHz rate, uses audio-played position for AV synchronization, resamples or rejects unsupported file formats explicitly, and handles pause/seek/stop without stale DMA buffers. PatiSonic uses supported high rate for tracker/AY/YM rendering, with economy mode. Retain stock A-law backend unchanged for compatibility. Validate AV sync (suggest <=50 ms steady-state error and no progressive drift), playback quality, memory/CPU, GUI and old devices; document limitations. Package versioned SIS, test app and client headers/library; document install/uninstall and troubleshooting. No autoload or system-wide patch.

### M8 — Optional native sound compatibility

Evaluate a compatible PDD or reversible PsiBoost-style hook after PCM driver is production-ready. Reconstruct all required vtable methods, object lifetime, recording, native sound arbitration, ROM versioning and restore. Do not advertise a replacement PDD until legacy applications and recording work. Keep hook experimental and separate; ROM patch only as a distinct explicitly approved project.

## 5. Diagnostics and reporting contract

Per run record ROM/driver build IDs, device, clock config and measured rate, mode, DMA channel, block size, workload/slot/read size, elapsed time, sample frames submitted/copied/consumed, queue min/max, DMA completions A/B, completion latency p50/p95/p99/max, late refills, DMA errors, source underruns, RX overruns, unexpected SSP-idle/gap observations, CF throughput and CRC/checksum, CPU/memory, external audio result. Keep counters wrap-safe; timestamp with verified OS timer frequency. Mark fields unsupported rather than inventing measurements. Trace preallocated binary records in RAM and export CSV after stop. Reuse existing PLP tooling for retrieval; never transfer logs during timed test unless that traffic is the workload.

Suggested gate targets are engineering proposals, not previously agreed requirements. Calibrate timing tolerances and noise thresholds using M2 data, report actual values, and obtain operator agreement before release. Distinguish application starvation from driver starvation and hardware starvation. No claiming success solely because an ISR counter is zero.

## 6. Proposed repository layout

```
PsiSound/                 # $PSISOUND_ROOT (default workspace root)
  README.md                 # build, install, recovery, status
  AGENTS.md                 # stage gates and safety rules
  docs/                     # INPUTS, ROM_ABI, HARDWARE, TEST_PLAN, STATUS, ADRs
  research/                 # extraction/disassembly scripts, no proprietary binaries
  platform/er5/             # ABI adapter, resource/IRQ/cache management
  driver/                   # LDD, SSP, DMA, state machine
  core/                     # platform-neutral ring/frame packing
  client/                   # public RPsiAudio header/library
  testapp/                  # native/PIO/DMA test modes and CF reader
  tests/                    # host unit tests, hardware test scripts
  build/                    # build wrappers and SIS definitions
```

Adapt to existing repo conventions. Unit-test ring wrap, request/cancel state transitions, sample conversion and sign lookahead, descriptor state transitions, counter wrap, rate selection, unsupported ROM and error cleanup on host; add mock MMIO/allocator to test sequencing. Tests must not require original ROM files to be committed. Artifacts and ROMs remain local/ignored.

## 7. Immediate task to execute (M0 only by default)

1. Start with the companion `docs/INPUTS.md`: retain the baseline SHA-256 output, inventory exact local paths, rerun verification for available files, and report access status for each input and whether `OS 2.IMG` (or another identified ROM) matches the running target. If unavailable, do not manufacture a checkout, substitute hashes or claim a build.
2. Work directly in `$PSISOUND_ROOT` (or the explicitly recorded operator-approved equivalent root); keep Psirom inputs read-only. Use a feature branch only if an existing repository and base commit are confirmed; otherwise produce local artifacts without initializing Git. Reuse Psirom tools, generate evidence-backed kernel/peripheral/DMA maps and deliver M0-A audio-path ADR and M0-B ABI assessment. Independently validate candidate addresses/ordinals; identify safe native DMA reservation path or blocker.
3. Run host tests/reference build where access permits. Prepare the minimal M1 LDD plan and, only if justified, build its no-MMIO package. Do not load or deploy it during M0. M1 requires operator approval and returned target logs.
4. Return a concise report: files/commits, build/test results, verified vs inferred findings, unresolved safety blockers, next exact command, operator hardware test instructions. Stop before any hardware gate not approved by operator. Do not make changes to the existing media players yet.

**Definition of done for the first Codex run:** reproducible research artifacts, explicit M0-A audio-path verdict and M0-B readiness verdict. If access allows, verified build infrastructure and optionally a no-MMIO diagnostic build. If access is blocked, deliver a research-only result with exact missing input/command, completed work and next step. No ROM modifications, target driver loading or hardware writes. Do not advance to M1 automatically; operator reviews M0 and approves target testing.

## 8. Revision history

- 0.3: resolved M3 PIO / M4 DMA ordering; fixed default workspace root; made independent board-level audio-path evidence a mandatory GO-SSP checklist item; added reproducible input manifest with freshly verified uploaded hashes and direct GitHub document verification. No target execution, repository writes or implementation. This is the M0 execution baseline; further changes should be evidence-driven.
- 0.2: incorporated review feedback; mandatory audio-path ADR/go-no-go; separate research and execution readiness; explicit M0/M1 boundary; exact SA-1100 manual edition/sections and CPU/DMA/wire alignment verification; DMA pre-enable ownership and buffer accessibility proof; verified GitHub repository discovery and previous CacheLdd caution. No driver implementation or hardware tests in this revision.
- 0.1: original staged engineering brief and candidate reverse-engineering maps.
