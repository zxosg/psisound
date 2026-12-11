# PsiAudio status

**Milestone:** M1-E reviewed. M1-H Stage 01 ran on the physical netBook. The raw kernel fingerprint gate failed.

**Physical target:** Build 450 only. Build 254 is a static cross-check and an emulator compatibility and regression target. Physical HAL reported Build 450.

| Workstream | Status |
| --- | --- |
| Playback reconstruction | All seven candidate Build 450 labels resolved, including the LDD-to-PDD virtual dispatch and the IRQ callback. Four TX callers classified in each build. [Playback trace](PLAYBACK_TRACE.md) |
| Sample packing | Identical A-law tables extracted and checked, with CPU store words and next-sample sign verified against the SavaJe PCM loop. Host vectors are ready. Wire alignment, DMA halfwords and native short-refill behavior remain open. [PCM frames](PCM_FRAMES.md) |
| **M0-A audio path** | **HOLD.** Native interrupt binding, SSP-style setup, board-control writes and release paths traced. Boot MMU translations verified for both reference images. Active Build 450 translations during playback, pin/mux restoration and the board audio route remain unresolved. [MMU mapping](MMU_MAPPING.md) [SSP ownership](SSP_OWNERSHIP.md) |
| **M0-B diagnostic LDD** | **Built and audited.** The LDD and client passed static E32 and linked ABI checks against Builds 450 and 254. [Linked kernel ABI](KERNEL_ABI.md) [Minimal LDD ABI](MINIMAL_LDD_ABI.md) |
| **M0-B SDK/build** | **PASS for the minimal diagnostic driver.** Batch-mode SSH, ARMv4 code generation, linking and PETRAN conversion passed; clean builds differ only in timestamp bytes. [Build readiness](BUILD_READINESS.md) |
| **M1-E Build 254 strict** | **PASS.** Fingerprint, negative gates, single cycle, 50 stress cycles and post-unload responsiveness verified. [M1-E follow-up](M1_EMULATOR_FOLLOWUP.md) |
| **M1-E Build 450 validated compatibility** | **Qualified PASS.** The same matrix passed using validated ROM fixes with the 1× OS timer and channel-sharing patches disabled. Strict boot still stalls. [M1-E follow-up](M1_EMULATOR_FOLLOWUP.md) |
| **M1-H physical acceptance** | **Stage 01 ran.** The physical probe rejected the padded kernel representation. Removing the exact 1,084-byte padding range yields a byte-for-byte match to the pinned kernel. Physical driver execution remains unauthorized. Single-cycle and stress have independent approval gates. [Physical acceptance runbook](M1_HARDWARE_ACCEPTANCE.md) |
| **WP5 emulator testing** | **Stock boot and Remote Link verified** on Builds 450 and 254. Scripted stock-app input passed. Guest CompactFlash access returns not ready. The OPL launcher and end-to-end diagnostic ran in M1-E. [Emulator testing](EMULATOR.md) |

The accepted [ROM ABI research baseline](ROM_ABI.md) supplies the fixed image hashes and export locations. The [reproduction commands](REPRODUCE_M0.md) advance from that baseline and check the new claims.

The physical run used a rebuild of the corrected probe source. The raw-hash validator rejected its log. Build 254 emulator results establish no physical compatibility claim. M0-A remains on HOLD.

**Open, non-blocking memory finding.** Emulator stress free RAM fell by 16 KiB on Build 450 and 20 KiB on Build 254 while the 18,738-byte stress log grew on the RAM drive. The measurements do not separate log allocation from driver retention. A fixed-size logging regression with a matched no-load control is proposed. [Finding and regression test](M1_HARDWARE_ACCEPTANCE.md#open-memory-finding)
