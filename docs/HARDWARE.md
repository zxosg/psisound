# Hardware research baseline

**Status:** No hardware writes or measurements performed.  
**Date:** 2026-12-10

## SA-1100 registers and evidence levels

- **Verified against the SA-1100 manual.** SSP physical registers: SSCR0 `0x80070060`, SSCR1 `0x80070064`, SSDR `0x8007006C`, SSSR `0x80070074`.
- **Verified in the two pinned boot images.** `0x580070xx` maps to the SSP page, `0x58006000` to MCP, `0x58010000` to DMA at `0xB0000000`, and `0x58030008` to external static bank 1 at `0x10000008`. Build 450 remains the only physical target. Active mappings during playback are inferred from the static trace. [MMU evidence](MMU_MAPPING.md).
- The SoC has six DMA channels. SSP TX's peripheral request selector is distinct from a DMA channel number; candidate selector 14 remains to be validated in the exact manual and target silicon.
- The August 1999 SA-1100 manual conflicts on TX justification: §11.12.7.4 specifies left-justified PIO/DMA data, CPU word-wide access, and DMA halfword transfers in four-halfword bursts; §11.12.9.1 describes right-justified transmit data. No alignment is selected from prose alone.
- SSSR ROR is receive overrun. It is not a TX-underrun counter. MCP ATU must not be reported as SSP underrun.

For transfer format and alignment evidence, see the [SA-1100 manual, SSP access section](https://intel.manymanuals.pl/hardware/strongarm-sa-1100/user-manual-5128/324) and its [DSS section](https://www.manualsdir.com/manuals/126682/intel-strongarm-sa-1100.html?page=325). Before an SSP backend is selected, verify the target route, shared pins, clock and power setup, converter/amp controls, resource ownership, DMA memory mapping/cache behavior, and restoration sequence. Distinguish CPU PIO words, DMA halfwords, and observed serial frames.

## Evidence gap

No target board revision, verified device ROM, schematic/netlist, reliable physical trace reference, logic-analyzer record, or external audio-capture result was available. Consequently the M0-A decision is HOLD.

## Native driver follow-up

See [SSP_OWNERSHIP.md](SSP_OWNERSHIP.md) for the verified bind, register operations, cleanup and board evidence still needed. The native `0x58006000` bit-16 operation alone does not establish SSP pin reassignment. The SA-1100 manual identifies the SPR selection in PPAR and separately describes the GPIO direction and alternate-function settings. [SA-1100 pin assignment manual](https://www.manualsdir.com/manuals/126682/intel-strongarm-sa-1100.html?page=339).
