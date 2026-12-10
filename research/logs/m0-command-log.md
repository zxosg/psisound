# M0 command log

Run on 2026-12-10 in the local macOS environment. No ROM or SDK files were modified.

## Input verification

Command: `python3 research/scripts/verify_inputs.py --output research/logs/input-verification.json`

Result: exit 0. The five historical analysis inputs matched their recorded SHA-256 values. `OS.IMG` and embedded Build 254 exports are recorded as unbaselined separate artifacts, not mislabeled as matches.

Raw hash output: [`local-sha256.txt`](local-sha256.txt).

## ROM parser

Commands:

```sh
python3 $PSIROM_ROOT/Tools/psirom.py info \
  '$PSIROM_ROOT/osImages/netBook/OS 2.IMG'
python3 $PSIROM_ROOT/Tools/psirom.py list \
  '$PSIROM_ROOT/osImages/netBook/OS 2.IMG' --filter ESound
python3 $PSIROM_ROOT/Tools/psirom.py list \
  '$PSIROM_ROOT/osImages/netBook/OS 2.IMG' --filter Esdrv
```

Results: 1.05 Build 254, base `0x50000000`, 399 entries. Embedded `ESound.ldd`: 15,060 bytes at `0x5028FFD0`; `Esdrv.pdd`: 23,276 bytes at `0x50293AC0`. Outputs are in [`psirom-info-os2.txt`](psirom-info-os2.txt), [`psirom-list-esound.txt`](psirom-list-esound.txt), and [`psirom-list-esdrv.txt`](psirom-list-esdrv.txt).

Disassembly attempt: `python3 $PSIROM_ROOT/Tools/psirom.py disasm '$PSIROM_ROOT/osImages/netBook/OS 2.IMG' System/Libs/ESound.ldd --size 0x100`. Exit 2: Psirom reports that Capstone is required and is not installed. See [`psirom-disasm-attempt.txt`](psirom-disasm-attempt.txt). No dependency was installed into Psirom.

## Build tooling

- `command -v psion`: exit 1; no CLI found on PATH.
- `$PSION_TOOLCHAIN_ROOT`: absent as a local checkout.
- The toolchain README/docs were read remotely via the connected GitHub integration; see [`docs/TOOLCHAIN.md`](../../docs/TOOLCHAIN.md). Current remote SDK/SSH readiness was not probed.
- Local SDK inventory confirms Windows PE GCC/PETRAN/MAKESIS binaries. No build was attempted.

## Tests

Command: `python3 -m unittest discover -s tests -v`

Result: 3 input-inventory unit tests passed. See [`host-tests.txt`](host-tests.txt).
