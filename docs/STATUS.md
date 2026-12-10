# PsiAudio status

**Milestone:** M0, research and build readiness  
**Primary ROM:** Build 450. Build 254 is the static cross-check. The running-device build remains unknown.

| Workstream | Status |
| --- | --- |
| Playback reconstruction | All seven candidate Build 450 labels resolved, including the LDD-to-PDD virtual dispatch and the IRQ callback. Four TX callers classified in each build. [Playback trace](PLAYBACK_TRACE.md) |
| Sample packing | Identical A-law tables extracted and checked, with CPU store words and next-sample sign verified against the SavaJe PCM loop. Host vectors are ready. Wire alignment, DMA halfwords and native short-refill behavior remain open. [PCM frames](PCM_FRAMES.md) |
| **M0-A audio path** | **HOLD.** Native interrupt binding, SSP-style setup, board-control writes and release paths traced. Physical peripheral mapping, pin/mux restoration, board audio route and running-device fingerprint remain unresolved. [SSP ownership](SSP_OWNERSHIP.md) |
| **M0-B diagnostic LDD** | **Built and audited.** The LDD and client passed static E32 and linked ABI checks against Builds 450 and 254. [Linked kernel ABI](KERNEL_ABI.md) [Minimal LDD ABI](MINIMAL_LDD_ABI.md) |
| **M0-B SDK/build** | **Build readiness verified for the diagnostic.** Batch-mode SSH, ARMv4 code generation, linking and PETRAN conversion passed; clean builds differ only in timestamp bytes. [Build readiness](BUILD_READINESS.md) |

The accepted [ROM ABI research baseline](ROM_ABI.md) supplies the fixed image hashes and export locations. The [reproduction commands](REPRODUCE_M0.md) advance from that baseline and check the new claims. M0 overall remains research-only.

The M0-B diagnostic is ready for engineering review. Target identification, M0-A and any decision to proceed to M1 remain open.
