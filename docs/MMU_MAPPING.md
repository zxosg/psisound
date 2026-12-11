# netBook peripheral MMU mapping

**M0-A remains HOLD.** Build 450 is the physical target. Build 254 supplies a static cross-check and emulator regression coverage. The results below distinguish the ROM's initial translations, their inferred lifetime and the unresolved board route.

## Verified static boot mappings

Both pinned ROMs construct the same entries. Addresses in this document are linked ROM VAs. For these two OS files, the corresponding file offset is `VA - 0x50000000 + 0x100`.

| Address tested | L2 index | Initial L2 word | Translated physical address |
| --- | ---: | --- | --- |
| `0x58006000` | `0x06` | `0x80060022` | `0x80060000` (SA-1100 MCP control) |
| `0x5800706c` | `0x07` | `0x80070022` | `0x8007006c` (SA-1100 SSP data) |
| `0x58010000` | `0x10` | `0xb0000022` | `0xb0000000` (SA-1100 DMA controller) |
| `0x58030008` | `0x30` | `0x10000552` | `0x10000008` (external static bank 1) |

The peripheral labels follow Intel's address map. [Intel SA-1100 technical reference](https://stuff.mit.edu/afs/sipb/contrib/doc/specs/ic/cpu/arm/sa1100-techref.pdf#page=146), [Intel example memory map](https://datasheets.chipdb.org/Intel/STRONG/TECHDOCS/27817201.PDF#page=25).

| Verified role | Build 450 | Build 254 |
| --- | --- | --- |
| Platform callback slot selected by `0x500009e8` from the boot block | `0x50000dac` | `0x50000dec` |
| Peripheral initialization entry and base | `0x50000b64`, base at `0x50000b68` | Same |
| Sparse mapper call and target | `0x50000b78 → 0x50000dd8` | `0x50000b78 → 0x50000e18` |
| Physical page list start | `0x50000d5c` | `0x50000d9c` |
| Selected attributes word | `0x50000dcc` | `0x50000e0c` |
| Contiguous mapper calls for DMA extension and external bank | `0x50000b8c` and `0x50000ba0`, both to `0x50000640` | Same |
| Translation-table base install, then MMU control write | `0x50000c2c`, `0x50000c40` | `0x50000c44`, `0x50000c58` |

The call at `0x500003c4` reaches the callback through the boot block dispatch table. The sparse mapper takes VA `0x58000000`, a PC-relative list pointer, attributes index in bytes `0x28`, and size argument `1024`. Its L1 store uses index `0x580` and the coarse table address in R4. It consumes physical bases in order, advances the **virtual** address by 4 KiB per entry, and stops at `0xff`. The table has seventeen entries. The first eight physical bases are 64 KiB apart, followed by seven `0x900x0000` bases, `0xa0000000`, and `0xb0000000`.

The selected word `0x0b100552` yields small-page descriptors with C/B clear. On sparse entries the 1 KiB argument applies AP=2 to the first 1 KiB subpage and leaves the other AP fields zero. The requested register offsets fall in the first subpage. The two contiguous mappings use the same coarse table, rewrite its L1 word with low bits `0xb1` (coarse, domain 5), and populate L2 indices `0x20–0x2f` for `0x58020000 → 0xb0100000` (64 KiB) and `0x30` for `0x58030000 → 0x10000000` (4 KiB, AP=1 in all four subpages). These attributes describe the descriptors. Effective access permissions also depend on the active domain access register.

Reproduce the ROM-byte checks and derived translations without executing firmware.

```sh
netbook=/path/to/Psirom/osImages/netBook
python3 -B research/scripts/check_boot_mmu.py \
  --build-450 "$netbook/OS.IMG" --build-254 "$netbook/OS 2.IMG"
```

## From boot to native playback

| Evidence | Status and implication |
| --- | --- |
| Continued bootstrap after the table-base write | **Verified static.** Bootstrap switches its L1 access to the `0x41000000` alias at `0x500003f0–0x500003f4`. Subsequent calls at `0x50000430` and `0x50000474` populate the vector address and a header-supplied bootstrap address. The inspected path contains no second setup for the peripheral window. |
| EKern section installs | **Verified static.** Build 450 calls `0x5000efec` at `0x5000975c` and `0x50009770` (254 calls `0x5000efc0` at `0x50009788` and `0x5000979c`). The writer starts at the ROM aperture `0x50000000` and sizes its runs using the two boot-block ROM length fields. The pinned images fit below `0x58000000`. The surrounding CP15 control, domain and TLB operations do not themselves replace peripheral descriptors. |
| Runtime page-table code | **Verified static, bounded.** The translation helper at `0x5000c8c8` in both builds reads L1 via `0x41000000` and obtains L2 via kernel metadata and the `0x42000000` arena. The runtime ROM-page operation (450 `0x5000d364`, 254 `0x5000d358`) checks for addresses in the ROM aperture before reaching its PTE store. The generic small-page insertion path checks for a fault slot before the store at 450 `0x5000d4f0` / 254 `0x5000d4e4`. These checks do not constitute a whole-kernel proof for all table writers and indirect callers. |
| Native playback | **High-confidence inference for the inspected path.** No descriptor change appears in the reconstructed start, playback IRQ or stop paths. The verified PDD binds the SSP IRQ, clears the MCP enable bit through ordinal 341, configures the SSP-style register bank, writes samples through ordinal 487, and uses the external halfword control path. The boot translations and inspected later paths agree with these accesses. Active descriptors during stock playback and across power transitions remain unmeasured on physical Build 450. [Native call graph](PLAYBACK_TRACE.md), [ownership trace](SSP_OWNERSHIP.md). |

## Physical route and independent comparisons

- **Verified digital endpoint, inferred board connection.** In both ROMs the native SSP data VA resolves at boot to the SA-1100's on-chip SSP data address. MCP MCCR0 also resolves to the on-chip block, and the stock start sequence clears MCE. This supports a route from SA-1100 serial port 4 in SSP mode to an off-chip codec. The selected pins, clock and sync wiring, any intervening logic, and the analog output stage remain unresolved. [Native ownership trace](SSP_OWNERSHIP.md).
- **Verified external window, candidate register role.** The native halfword updates to `0x58030008`, `0x58030048` and `0x5803004c` resolve to offsets `0x08`, `0x48` and `0x4c` in the same nCS1 page. Offset `0x08` bits 1 and 2 change around playback startup and drain. This is consistent with board-side power, routing or muting. The device decoding those offsets, bit polarities and restoration obligations are unresolved. [SA-1100 static memory interface](https://stuff.mit.edu/afs/sipb/contrib/doc/specs/ic/cpu/arm/sa1100-techref.pdf#page=114), [verified driver sequence](SSP_OWNERSHIP.md).
- **Verified SavaJe code, independent corroboration.** File offsets `0x3ab14/18` program port offsets `0x60/64`. Offset `0x3abf8` writes to `+0x6c` and `0x3abfc` reads `+0x74`. The IRQ request uses number 19. At `0x3ab94–0x3ab9c` SavaJe sets both bits 1 and 2 in a halfword at `+8` on a separate base. With the image payload at file offset `0x100` and the `0xc8000000` load convention, the corresponding global pointers `0xc82e0154` and `0xc82e045c` resolve to initial values `0x80070000` and `0x10000000` at file offsets `0x2e0254` and `0x2e055c`. This is corroboration from another firmware image and likewise leaves board wiring open. [Pinned PCM analysis](PCM_FRAMES.md), [Intel interrupt assignments](https://stuff.mit.edu/afs/sipb/contrib/doc/specs/ic/cpu/arm/sa1100-techref.pdf#page=147).
- **MSM7716 candidate, moderate protocol fit and low board-identification confidence.** OKI specifies 14-bit two's-complement synchronous serial PCM, consistent with the software's 14-bit format and sign handling. MAME uses a generic A-law model and leaves an MSM7716 TODO. Manufacturer documentation describes the built-in speaker and microphone but supplies no trace from the SSP pins to a marked part. A board-revision-matched component marking and schematic or net trace, followed by clock/data and analog observations, are needed to identify the actual codec and amplifier route. [OKI MSM7716P datasheet](https://dtsheet.com/doc/588970/oki-msm7716pmb), [MAME model](https://github.com/mamedev/mame/blob/master/src/mame/psion/psion7.cpp#L1811-L1837), [netBook documentation index](https://retrotechwiki.com/Psion_netBook_Documentation).
- **Verified emulator divergence.** The pinned PsionEmulators hook redirects SSP descriptors from `0x80070000` to `0x10007000`. Its SAC compatibility setup can also replace the external-page mapping with `0x58030000 → 0x10030000` for SBI emulation. Both differ from the original boot writes. Strict mode disables these SAC substitutions. Build 450 compatibility results describe the patched emulator, and the emulator's UCB1200 identification remains a model claim. [Pinned descriptor hook](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/core/sa1100.cpp#L3939-L3968), [pinned SAC/SBI remap](https://github.com/joehaines/psionEmulators/blob/774e230e8f9e9c4cf188b164910f6bb8d54609c6/core/sa1100.cpp#L21627-L21649), [strict-mode audit](M1_EMULATOR_FOLLOWUP.md).

## Proposed M2 read-only diagnostic

After separate approval and physical M1 acceptance, audit a Build 450-only diagnostic with one fixed query and four compiled VA constants. Require the exact Build 450 fingerprint before load. Read CP15 control, TTBR and DACR using read instructions only. Read the corresponding L1/L2 words through verified kernel RAM aliases, cross-check the aliases against TTBR and the descriptor's coarse-table physical base, and abort on an unexpected type, absent entry or unresolved RAM alias. Return only the fixed four records, the decoded PA, C/B, domain and subpage AP, plus a status. Reject arbitrary address inputs and dereference only the page-table RAM aliases. Use an audited kernel-safe snapshot context or reject changed descriptor reads. Perform no MMIO access, CP15 writes, cache or TLB maintenance, IRQ hook, or hardware reconfiguration. Use separate snapshots while idle, during stock playback, and after normal stop. These snapshots would verify the active table descriptors and their stability at the sampling times. Electrical decode and continuity still need board evidence.
