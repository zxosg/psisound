# Synology SDK and psion-toolchain

**Build readiness:** Commands and host requirements verified against the private toolchain source. Batch SSH, the Synology diagnostic build, and the static artifact audit passed. See [BUILD_READINESS.md](BUILD_READINESS.md) for the verified recipe and results.

## Access and exact commands

The private [psion-toolchain repository](https://github.com/zxosg/psion-toolchain) documents version 0.1.0, a Synology SSH endpoint and SDK layout. Use a private checkout with the documented `epocsdk` account, port 2222, its provisioned identity and a verified host key. The checkout needs access to the private repository. The SSH client needs a route to the NAS or its existing private network/VPN. The CLI enables batch mode and strict host-key checking. Its machine config is `config/machine-config.example.json` in the toolchain checkout, with keys `sdk_ssh_host`, `sdk_ssh_port`, `sdk_ssh_user`, and `sdk_ssh_key`. Keep actual settings in the private checkout. The client default host is `psion`; the private README gives the LAN endpoint to use if name resolution is unavailable.

From a shell with the checkout path and credential provisioned:

```sh
# Set these to the local path and the approved endpoint from the private README.
toolchain=/path/to/psion-toolchain
sdk_target=epocsdk@psion
sdk_key="$HOME/.ssh/epocsdk"

sh research/scripts/check_synology_sdk.sh "$sdk_target" 2222 "$sdk_key"
psion_cli="$toolchain/scripts/psion"
python3 "$psion_cli" --version
python3 "$psion_cli" sdk status
python3 "$psion_cli" sdk info
python3 "$psion_cli" build-reference
```

The probe checks the SDK at `/psion/epoc_cpp_sdk`, the GNU tools at `/psion/gcc-3.0-psion-98r2-9/bin`, Wine and PETRAN. The reference build uses SDK workspace operations. It gives a host-side reference without talking to the Psion. PatiSonic's prior successful application build is reported in the [private verification log](https://github.com/zxosg/psion-toolchain/blob/master/docs/verification-status.md). That build establishes historical host functionality for one app.

## Path to a diagnostic build

1. Confirm the minimal netBook import set and loader import name in [MINIMAL_LDD_ABI.md](MINIMAL_LDD_ABI.md). In isolated scratch, create a DEF from the selected symbols and target ordinals, then generate an import library with `arm-epoc-pe-dlltool --as=arm-epoc-pe-as --def ekern-netbook.def --dllname "$verified_kernel_name" --output-lib psi-netbook-ekern.lib`. Run with `TMP=.` in the scratch directory for old dlltool archive-member naming. Use the verified linker import name rather than the SDK archive's default.
2. Stage the reviewed diagnostic project in an SDK workspace. Use an LDD MMP with `TARGETTYPE ldd` and an ordinal-1 factory export. Compare the SDK's generated ARM entry, link and converter commands from `makmake psiaudiodiag marm` and `make -f psiaudiodiag.marm -n rel` against the toolchain generator. Compare the emitted object layout and vtables with the static evidence. Use the ARM compiler's supported ARMv4/no-Thumb settings and audit the emitted code and libraries for instructions unsupported by the SA-1100.
3. For an isolated `.psioncfg`, inspect `python3 "$psion_cli" build --config .psioncfg --project-dir . --dry-run` and `python3 "$psion_cli" build --config .psioncfg --project-dir . --print-script` first. The current generator hardcodes the DLL entry `_E32Dll` and PETRAN `-nocall`. These need to match the verified LDD recipe and output header. The example's `-march=armv4t` flags need review. Use the verified command sequence in a scratch SDK workspace if the generic project generator cannot express the LDD recipe.
4. Once the recipe is confirmed, build and retrieve artifacts via the SDK workspace. Record versions, compiler flags, actual export/import ordinals, UID/entry header, binary hashes and ARM instruction audit. Verify that the driver and its user-space client implement the diagnostic contract. Target load/open/close has a separate M1 gate.

The minimal diagnostic now has compiled E32 artifacts. The [build results](BUILD_READINESS.md) record the staging path, the converter correction, and the audited outputs.
