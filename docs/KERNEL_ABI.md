# Minimal netBook diagnostic kernel ABI

**Verified scope:** Linked artifact and static resolution against netBook ROM Build 450, with Build 254 as a cross-check. The running netBook has not been fingerprinted.

## Binding and entry points

The final `PsiAudioDiag.ldd` imports `EKern[100000B7].exe`, matching the kernel filename and UID3 `0x100000b7` in both ROMs. The ten emitted kernel imports are 87, 90, 98, 100, 101, 102, 103, 104, 105, and 106. They cover logical-channel close, completion and behaviour; logical device/channel construction and destruction; and inherited device availability, version and removal methods. The client's imports consist of `EUSER[100000c1].DLL`. The [linked audit](../research/artifacts/m0-b-2026-12-11/kernel-audit.json) resolves every linked kernel and EUser ordinal to an aligned address in the respective ROM text range.

The LDD has E32 UID1 `0x10000079`, UID2 `0x100000ae`, development UID3 `0x0f505301`, and one export at ordinal 1. The export points to `CreateLogicalDevice` at E32 code offset `0x1f8`. The client uses EXE UID1 `0x1000007a` and development UID3 `0x0f505302`. [E32 header and import audit](../research/artifacts/m0-b-2026-12-11/e32-audit.json).

## Emitted layout and control

| Evidence | Verified in the linked artifact |
| --- | --- |
| Factory and channel allocation | The factory requests 40 bytes. `CreateL` requests 48 bytes. Both C++ size checks passed with the Synology compiler. |
| Device virtual table | E32 address `0x10000424`. Offsets `+0x1c/+0x20/+0x24` resolve through import stubs to kernel ordinals 104/103/102. Offsets `+0x28/+0x2c/+0x30` point to the diagnostic's Install, GetCaps and CreateL methods. |
| Channel virtual table | E32 address `0x1000045c`. Close at `+0x10` resolves to kernel ordinal 87. Slots `+0x1c/+0x20/+0x24/+0x28` point to the diagnostic's DoCancel, DoRequest, DoCreateL and DoControl. |
| Control 0 | Five words at E32 address `0x100001e4` load `0x5053`, compare the request number with zero, return `KErrNotSupported` for other values, and return via `mov pc, lr`. The handler reads no arguments through user pointers. |
| Async | The constructor calls ordinal 98 with a zero request mask. The bounded defensive completion handler uses ordinal 90. The client sends synchronous controls only. |
| Resource scope | The source uses logical-device and user runtime services for registration, allocation, open, control, and close. It has no audio, DMA, interrupt ownership, or MMIO path. |

`DLogicalChannel` owner at `+0x2c`, device open-channel count at `+0x24`, virtual ordering, and the base sizes are supported by the native kernel, Video and ESound traces in [MINIMAL_LDD_ABI.md](MINIMAL_LDD_ABI.md). The linked audit reads slot contents and thunk/IAT words from the actual E32 artifact. Those results establish the static contract for this diagnostic.

An actual loader, channel open, control return and cleanup on a confirmed target remain engineering acceptance items. This build evidence does not establish a general ER5 driver ABI or readiness for hardware use.
