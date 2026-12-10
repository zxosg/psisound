# Native playback call chain

Build 450 is the primary research image. Build 254 cross-checks the trace. The running device ROM remains unidentified. The [machine-readable trace](../research/logs/playback-trace.json) checks specific direct branches, indirect slot loads and resolved import pointers in the original ROMs. The [ROM ABI baseline](ROM_ABI.md) documents the kernel transmit helper.

## Candidate labels

| Build 450 | Build 254 | Verified static role |
| --- | --- | --- |
| `0x50294d30` | `0x502915e0` | LDD playback submission. Stages descriptor bytes, defers when the buffer lacks room, and invokes PDD start on the inactive-to-active transition. |
| `0x5029cbcc` | `0x50299480` | Primary physical channel vtable. The PDD channel constructor installs it at object offset zero. The first two words are GCC vtable metadata. Slot offsets below are byte offsets from this address. |
| `0x50297f60` | `0x50294814` | Playback start at PDD slot `+0x4c`. Configures and arms the device from idle, or changes state when already draining. |
| `0x502977f0` | `0x502940a0` | Shared receive/transmit service routine. Reached via the embedded interrupt object's secondary vtable and `this -= 8` thunk, then dispatches on the mode at PDD object `+0x1c`. |
| `0x50297aa4` | `0x50294354` | A-law conversion **basic block inside the IRQ routine**. It follows the state-2 FIFO service path and writes a packed word. |
| `0x502980a0` | `0x50294954` | Asynchronous playback stop request at PDD slot `+0x50`. Changes active or starting playback to drain state 4 and initializes its countdown. The IRQ performs the later shutdown. |
| `0x5029c9ca` | `0x5029927e` | The state-2 routine's 256-entry signed little-endian A-law lookup table. |

## Submission and interrupt dispatch

```mermaid
flowchart TD
    A["ESound channel request vtable +0x20<br/>0x5029415c"] --> B["Request 0 jump table<br/>0x5029421c"]
    B --> C["Playback submit<br/>0x50294d30"]
    C -->|"first active submission: LDD loads PDD vptr"| D["PDD vtable +0x4c<br/>start 0x50297f60"]
    D -->|"bind and enable IrqSerial4Ssp"| E["Interrupt object vtable +0x08<br/>adjust this by −8"]
    E --> F["Shared ISR<br/>0x502977f0"]
    F -->|"state 2; TX FIFO ready"| G["LDD callback slot +0x30<br/>0x502952e8 supplies bytes"]
    G --> H["Esdrv conversion block<br/>0x50297aa4"]
    H --> I["EKern ordinal 487<br/>32-bit write at 0x5800706c"]
    F -->|"state 1"| J["Read RX and clock it with TX zeros<br/>LDD callback +0x34"]
    F -->|"state 3 or 4"| K["Write fixed fill<br/>count down to active or release"]
```

The LDD factory allocates and constructs a channel whose vtable is `0x502971a0` in Build 450. The request entry at `+0x20` checks request and descriptor length. The case at `0x50294230` calls the submit routine from `0x5029428c`. A second dispatcher reaches it from `0x50294508`. LDD creation records its PDD pointer at LDD `+0x54`, and the PDD's back pointer at PDD `+4` (`0x50293ef0–0x50293ef4`). That pair accounts for both directions of the virtual calls. The start branch at `0x50294db0` dereferences PDD vtable `+0x4c`. The PDD constructor at `0x5029751c` installs the secondary IRQ vtable `0x5029cc40`. Its callback slot `+8` points to the adjusting thunk `0x5029883c`, whose literal is an absolute pointer to the IRQ routine. The refill call at `0x50297a64` dispatches through the LDD vtable `+0x30`. Recording uses PDD start slot `+0x68` and LDD receiver slot `+0x34`.

## Writes attributed to their call paths

All four sites in each PDD reach the same checked import shape and export. The classifications follow the state guards, FIFO checks and producers feeding `r0`.

| CPU store caller, 450 | 254 | Classification |
| --- | --- | --- |
| `0x50297ae8` | `0x50294398` | State 2 steady-state playback. Writes the decoded current A-law byte and lookahead sign. |
| `0x50297b28` | `0x502943bc` | Playback startup and drain IRQ states 3 and 4. Build 450 writes fixed `0xfff4` from code `0x55` with its sign bit. Build 254 sends zero. The synchronous start and stop routines configure or schedule these states. |
| `0x50297974` | `0x50294224` | State 1 recording IRQ. Writes zero to supply TX clocks while RX data is read. |
| `0x502982a0` | `0x50294b54` | Synchronous recording startup from PDD slot `+0x68`. Primes the FIFO with zero. |

No independent control-command payload was found in the four verified stores. Control paths can enter startup and stop states. The table describes static reachability and register operations. The board signal and measured behavior remain open.

```mermaid
flowchart LR
    L["LDD stop from 0x5029410c or 0x50295754"] --> P["PDD vtable +0x50<br/>set state 4, countdown 1000"]
    P --> I["IRQ fill and countdown"]
    I --> X["Disable IRQ; clear register and board controls; unbind"]
    X --> Z["State 0; remove power-accounting demand"]
```
