# M0-B Synology build readiness

**Date:** 2026-12-11  
**Result:** Host build and static audit passed for the minimal no-MMIO diagnostic. The running-device ROM fingerprint and engineering review remain open.

## Verified SDK and conventions

Batch-mode SSH authenticated as `epocsdk` with strict host-key checking. The requested project root was absent on the first connection. The build runner created `/workspace/cppapps/PsiSound` and staged each run in a separate `m0-diag.*` directory beneath it. The final inventory found zero temporary build directories. The build read the existing SDK and compiler installations in place. All generated libraries, objects, link outputs, and conversion intermediates stayed in the temporary project directories.

| Component | Observed on Synology |
| --- | --- |
| Host | Linux x86_64 |
| SDK | `/psion/epoc_cpp_sdk`, MARM release libraries and headers |
| Compiler | `arm-epoc-pe-g++` 3.0-psion-98r2 |
| Linker and tools | GNU ld, dlltool and objdump 2.9-psion-98r2 |
| E32 converter | Native PETRAN 1.00, Build 175 |
| Windows compatibility | Wine 5.0.3 present. The successful build used native PETRAN. |

The [SDK inventory](../research/artifacts/m0-b-2026-12-11/sdk-inventory.txt) records binary hashes and library import names. The staged `ekern.lib` has the same SHA-256 as the offline MARM archive and names `EKERN[100000b9].EXE`. The built LDD uses a generated netBook-specific library with import name `EKern[100000B7].exe`. Both binaries use the staged EUser library.

The existing Frozen Bubble ER5 MMP shows application UID, include and import-library conventions. The [private psion-toolchain build generator](https://github.com/zxosg/psion-toolchain/blob/master/scripts/psion_build.py) supplies the reusable sequence of an SDK compile, a base-file link, dlltool, a final link, and PETRAN. The diagnostic runner uses those tools directly over SSH. It distinguishes the LDD's `_E32Dll` startup from the client's `_E32Startup`. The stock `edll.o` calls the driver-supplied `E32Dll(TDllReason)`, which returns success. The driver factory is a separate ordinal-1 export.

The first candidate PE linked but its kernel import table pointed at an empty terminator, which caused PETRAN to crash. Legacy ld sorts import sections by archive member name. The generated head and tail had backslash-prefixed names and sorted after the thunk members. The [normalizer](../research/diagnostic/normalize_implib.py) rewrites only the ar member names to the SDK convention `dh.o`, `dsNNNNN.o`, and `dt.o`. The successful PE and E32 import tables contain the same ten kernel ordinals. The normalizer leaves the installed SDK archives untouched.

## ARMv4 evidence

The Synology compiler built both binaries with `-march=armv4 -mapcs-32 -mshort-load-bytes -msoft-float`. The [probe disassembly](../research/artifacts/m0-b-2026-12-11/armv4-probe.txt) shows an indirect call via `mov lr, pc` and `mov pc, r3`, a signed halfword load (`ldrsh`), and a long multiply (`umull`). The linked disassemblies and E32 audit found no BX or BLX. The apparent doubleword and SWI mnemonics in the linear dump are import literals, vtable words, descriptor bytes or startup list sentinels. The reviewed entry, factory, control and import stubs are ARM code. This verifies the compiler mode and static code for this diagnostic. Hardware execution remains outside M0. [Intel SA-1100 Developer's Manual, ARM architecture](https://stuff.mit.edu/afs/sipb/contrib/doc/specs/ic/cpu/arm/sa1100-techref.pdf#page=26).

## Reproduce

From the PsiSound root, use the authorized SDK endpoint and a fresh output directory:

```sh
sh research/scripts/build_diag_on_synology.sh \
  epocsdk@SDK_HOST 2222 --key /path/to/authorized/key /tmp/psiaudio-m0-rebuild

psirom=/path/to/Psirom
python3 -B research/scripts/audit_diag_kernel.py --psirom-root "$psirom" \
  --build-dir /tmp/psiaudio-m0-rebuild \
  "$psirom/osImages/netBook/OS.IMG" "$psirom/osImages/netBook/OS 2.IMG"
```

The runner retrieves the build log, compiler and converter evidence, PE dumps, ARM disassembly, link maps, and both E32 binaries. The output contains `PsiAudioDiag.ldd` (1,772 bytes) and `PsiAudioDiagClient.exe` (648 bytes). Across three clean builds their bytes matched outside PETRAN's R5 creation timestamp at header offsets `0x24–0x2b`. [Artifacts and audit files](../research/artifacts/m0-b-2026-12-11/).

## Engineering review

The diagnostic build is ready for engineering review. Review the [linked ABI](KERNEL_ABI.md) and identify the physical target's ROM before any future load decision. M0-A remains on HOLD pending target identification and independent audio-route evidence. No physical netBook was used during the build or the audit.
