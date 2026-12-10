# Constant-return diagnostic LDD

**Readiness:** Driver and client built on Synology, with the linked artifact statically checked against Builds 450 and 254. See [KERNEL_ABI.md](KERNEL_ABI.md). This readiness is independent of audio routing and DMA.

## Minimum contract

A device exports a factory at ordinal 1 and allocates one logical-channel subclass on open. The only successful control is request 0. It returns `0x5053` directly as the signed control result and passes no user pointer. Other controls return `KErrNotSupported`. Version and registration use ordinary R5 logical device conventions. No hardware resources, audio driver, PDD, or interrupts are needed. A future client must perform ROM preflight before loading an ABI-specific LDD. Once loaded, the [user-side draft](../research/abi/diag_contract.h) gives the channel open and control interface.

The [kernel declarations](../research/abi/netbook_r5_kernel_candidate.h) preserve the inherited slot order and encode the working size hypotheses as compile-time checks. The build must also check member offsets, emitted ARM code and the compiler's old GCC vtable representation. An implementation needs the native behaviors for Install, GetCaps, CreateL, destruction/Close, DoCreateL, DoCancel, DoRequest and DoControl. Synchronous request 0 uses DoControl only. Explicitly decide how to reject unexpected asynchronous requests with a checked native completion convention rather than leaving requests pending. `CObject::SetName`, allocation and leave/version APIs are EUser imports where used; recover the emitted EUser imports from the actual link.

## Independent matches

- **Native ROMs.** The Video factory asks for 40 bytes. Its CreateL path requests 52 bytes and the first observed Video-specific channel field is at `+0x30`. Both images place the inherited channel owner at `+0x2c`; the channel constructor increments the owner count at `+0x24` and its destructor decrements it. Native Video and ESound resolve the same netBook channel constructor ordinal 101; ESound's factory resolves device constructor ordinal 106. Native factories and base vtables establish the layout reference for the candidate 40-byte device and 48-byte channel base.
- **PsiBoost / 5mx.** Its UART driver demonstrates factory, SetName, channel creation and synchronous control returns with the same base class shape. Its 5mx ordinal file uses different values. Only the class and protocol evidence is used here. [PsiBoost kernel declarations](https://github.com/danieledge/psiboost/blob/main/kern.h), [UART driver](https://github.com/danieledge/psiboost/blob/main/uart/pbuart.cpp).
- **ArLo / NetBSD e32boot.** The ArLo-derived header provides independent constructor signatures and virtual ordering through DoControl. It contains extra placeholder virtuals and reconstructed members. The netBook native slots take precedence for the candidate interface. [ArLo-derived ekern.h](https://github.com/NetBSD/src/blob/trunk/sys/arch/epoc32/stand/e32boot/ldd/ekern.h).

| Group | Candidate netBook ordinals in both ROMs |
| --- | --- |
| Device constructor / destructor | 106 / 105 |
| Device Remove / QueryVersionSupported / IsAvailable | 104 / 103 / 102 |
| Channel constructor / destructor / Close | 101 / 100 / 87 |
| Channel base DoCreateL / DoControl | 92 / 91 |
| Channel Complete(request, result) / SetBehaviour, if emitted | 90 / 98. Confirm behavior and need before using. |

In Build 450, for example, the base device vtable is `0x5002a360`, the base channel vtable is `0x5002a444`, and base DoControl at `0x500190c0` returns `-5`. The native overrides match the observed byte offsets. The diagnostic only needs imports emitted by its own implementation, plus the inherited virtual entries and runtime dependencies that the linker actually requires.

## SDK import archive finding

The MARM/Rel archive from Psirom's referenced SDK bundle has SHA-256 `5097bd440fdefd9268e9b80a09326ab4f43f179970eca091bd076984385fe01b`. Its import descriptor names `EKERN[100000b9].EXE`. Both native netBook ROM headers carry kernel UID3 `0x100000b7`. The archive agrees at the diagnostic ordinals above. It disagrees elsewhere, for example SDK ordinal 487 names a UART method while both live ROM exports write the audio data register. SDK 566 also names a different method from the observed IRQ bind. The offline import-name check verifies `EKern[100000B7].exe`. The Synology recipe generates an isolated import archive with that name. See [the build record](DIAGNOSTIC_BUILD.md) for the evidence and exact command. The Synology build and import audit passed. Running-device loader behavior remains unverified. The [ABI report](../research/logs/minimal-ldd-abi.json) records the archive symbols and native addresses across both builds.
