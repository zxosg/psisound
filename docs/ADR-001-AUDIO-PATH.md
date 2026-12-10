# ADR-001: Audio path

**Status:** HOLD (M0-A)  
**Date:** 2026-12-10

## Decision

Do not select SSP, MCP, or another peripheral as the PsiAudio backend yet. The SA-1100 SSP path remains a hypothesis. M0-A cannot pass until the analyzed ROM is tied to the running target and independent evidence establishes the physical route to the netBook audio converter/amplifier/speaker.

## Evidence available

- The local `OS 2.IMG` matches the recorded SHA-256 and parses as EPOC R5 1.05 Build 254.
- Its ROM directory contains `System/Libs/ESound.ldd` at `0x5028FFD0` and `System/Libs/Esdrv.pdd` at `0x50293AC0`. These are directory-entry addresses, not proof of the board signal path.
- Both ROMs contain an Esdrv import chain through EKern ordinal 487 to a word store at `0x5800706c`, consistent with the candidate SSP transmit mapping. The old standalone files match Build 450 byte for byte. The UCB1200/MCP alternative remains open pending playback control-flow and board evidence. See [the ROM trace](ROM_ABI.md).
- The project input plan itself requires board-level route evidence and says ROM writes to SSP registers or emulator behavior are insufficient.

## Missing evidence

- Running netBook model/board revision and ROM fingerprint matched to an analyzed image.
- The running target match for the [verified playback trace](PLAYBACK_TRACE.md) from Builds 450 and 254.
- Independent board-level connection evidence from schematic, reliable trace/continuity documentation, identified component/pin connections, or independently documented native signal measurements.
- Verified ownership, pin/mux, clock/power, mute/amp controls, and safe restoration protocol for the selected peripheral.

## Consequence

Continue non-hardware ROM/document research only. If evidence identifies MCP or another route, revise the backend plan before implementation. No PIO/DMA writes or target audio test is authorized by this ADR.

The [SSP ownership follow-up](SSP_OWNERSHIP.md) records the verified bind, teardown and pending pin/board evidence.
