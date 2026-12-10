# M0-B diagnostic build

The minimal driver and user client are in [research/diagnostic](../research/diagnostic). The driver exposes one synchronous control, request 0, and returns `0x5053` directly. Its channel disables asynchronous dispatch and its calls use the logical device ABI only. The client opens an already registered logical channel, checks the returned value and closes the handle. Build artifacts use development UIDs `0x0f505301` and `0x0f505302`.

## Kernel import name

**Verified offline spelling: `EKern[100000B7].exe`.** Three checks support the name:

1. The ROM directory and headers identify `System/Libs/EKern.exe` with UID3 `0x100000b7` in both Build 450 and Build 254. The [native ABI report](../research/logs/minimal-ldd-abi.json) records the UIDs and maps the selected ordinals.
2. The R5 SDK's `Cpp/EPOC32/Tools/CL_ARM.PM` constructs the link name by taking `LinkAs` and adding the nonzero third UID in square brackets before the extension. Applying that rule to the ROM filename and UID yields this import name.
3. The [E32 import report](../research/logs/kernel-import-e32-evidence.json) reads the exact name from the original standalone Netpad `Intent/Libs/CacheLdd.ldd` and from the copy with netBook ordinal remaps. These two files share their import name. The remapped image is a derived reference, and its behavior on a running netBook remains unverified.

The archived SDK's generic `EKERN.LIB` names `EKERN[100000b9].EXE`. The build script generates a separate import archive using [the selected netBook symbols and ordinals](../research/diagnostic/ekern-netbook.def). Both ROM evidence profiles match its 12 entries.

For asynchronous safety, the driver uses ordinal 98 to set the behaviour mask to zero. Build 450's async dispatcher checks the per-request behaviour bit before recording a status pointer and entering the virtual `DoRequest` slot (`0x50018fc0–0x5001902c`). The defensive callback bounds-checks the four status slots before calling ordinal 90. Its native body indexes `this + 0x18 + 4*request` in both images (`0x50018f28` and `0x50018cfc`). The client sends synchronous controls only.

## SSH requirements and build command

Use the `epocsdk` build account at the Synology endpoint in the [private toolchain README](https://github.com/zxosg/psion-toolchain/blob/master/README.md), port 2222. The account needs public-key authentication and noninteractive command execution with read and execute access to the staged SDK and GNU EPOC tools. It needs write access to the isolated project root at `/workspace/cppapps/PsiSound`. The local session needs a verified host key in `known_hosts` for the actual host and port used, plus a readable matching private key or an accessible, already-authorized agent socket. Sudo and agent forwarding are unnecessary.

From PsiSound, use a fresh output directory:

```sh
sh research/scripts/build_diag_on_synology.sh \
  epocsdk@SDK_HOST 2222 --key /path/to/provisioned-key /tmp/psiaudio-diag-build
```

With a pre-authorized local agent, substitute `--agent /path/to/agent.sock` for the key arguments. An isolated project directory receives the diagnostic and probe sources, headers, DEF files, normalizer and build recipe. The script retrieves the two E32 artifacts plus compiler versions, link maps, PE headers and ARM disassembly. It checks UIDs, export counts, entry alignment, the import name and permitted ordinals, and flags branch-exchange mnemonics for review.

The R5 SDK's ARM generator uses `_E32Dll` / `edll.o` for LDDs, `_E32Startup` / `eexe.o` for executable clients, and selects `CreateLogicalDevice__Fv` as LDD ordinal 1. Its default MMP setting passes PETRAN `-nocall`. The Synology recipe follows these conventions with the existing psion-toolchain SDK paths. The current generic `.psioncfg` target generator uses `_E32Dll` for all targets, so this paired build uses the same Synology tools through SSH with separate entry points.

## Current status

The Synology SDK built and converted both binaries successfully. See [BUILD_READINESS.md](BUILD_READINESS.md) for the final recipe, artifact paths, ARMv4 checks and clean build comparison. [KERNEL_ABI.md](KERNEL_ABI.md) records the verified linked ABI.
