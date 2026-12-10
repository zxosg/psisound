# PsiAudio input evidence — v0.3 baseline

Date: 2026-12-10. This companion document is intended for `PsiSound/docs/INPUTS.md`. Preserve this historical baseline; append local verification rather than replacing it. This record identifies the binaries used for earlier static analysis, not the running netBook ROM or a validated ABI.

## Historical analysis inputs (rechecked during v0.3 preparation)

| Exact path in analysis environment | Size (bytes) | SHA-256 | Access |
|---|---:|---|---|
| `/mnt/data/OS 2.IMG` | 10,989,824 | `290cf0f2f30b88cb4d4f1eef0cd0783384b1337ac8c834abf45323a6ce611b9e` | AVAILABLE (analysis copy) |
| `/mnt/data/EKern.exe` | 164,020 | `ae72478c5bf1e44a6c20c4ded1e0fee9f6104f6a6a9a42b7a9265d54a7b3624d` | AVAILABLE (analysis copy) |
| `/mnt/data/ESound.ldd` | 15,060 | `7325a922efbf9f210080b5e048b3edc38e8398045bc44b2b1b51626f04047838` | AVAILABLE (analysis copy) |
| `/mnt/data/Esdrv.pdd` | 23,272 | `54f442963f4c4b5838422159958cc4865a4ff30da49cd667598aaceeaf1e2742` | AVAILABLE (analysis copy) |
| `/mnt/data/savaje-os.img` | 3,068,480 | `16d724b6ad42723eb39184dbcd39362a982bdda47b345a446d68a4ee678d3a05` | AVAILABLE (analysis copy) |

Executed command in the analysis environment:

```sh
sha256sum '/mnt/data/OS 2.IMG' /mnt/data/EKern.exe /mnt/data/ESound.ldd /mnt/data/Esdrv.pdd /mnt/data/savaje-os.img
```

Actual output:

```text
290cf0f2f30b88cb4d4f1eef0cd0783384b1337ac8c834abf45323a6ce611b9e  /mnt/data/OS 2.IMG
ae72478c5bf1e44a6c20c4ded1e0fee9f6104f6a6a9a42b7a9265d54a7b3624d  /mnt/data/EKern.exe
7325a922efbf9f210080b5e048b3edc38e8398045bc44b2b1b51626f04047838  /mnt/data/ESound.ldd
54f442963f4c4b5838422159958cc4865a4ff30da49cd667598aaceeaf1e2742  /mnt/data/Esdrv.pdd
16d724b6ad42723eb39184dbcd39362a982bdda47b345a446d68a4ee678d3a05  /mnt/data/savaje-os.img
```

All five hashes match the v0.2 plan. The standalone driver/kernel files and complete ROM are distinct build inputs; do not assume they form one ABI profile. No on-device fingerprint was obtained in this revision.

## Repository and local input readiness

GitHub read-only verification, 2026-12-10. No repository was initialized or written to.

| Input | Evidence / candidate location | Local status and action |
|---|---|---|
| Project root | `$PSISOUND_ROOT`; [zxosg/psisound](https://github.com/zxosg/psisound) public, empty | AWAITING OPERATOR ACCESS; inspect local files and Git status, preserve plans, no initialization without approval |
| Research root | `$PSIROM_ROOT`; [zxosg/psirom](https://github.com/zxosg/psirom) private | AWAITING OPERATOR ACCESS; verify checkout and revision |
| ROM | `Psirom/osImages/netBook/OS 2.IMG`; alternate `OS.IMG` | AWAITING OPERATOR ACCESS; resolve full paths, hash separately and match target |
| SavaJe | `Psirom/osImages/SavaJe/savaje-os.img` | AWAITING OPERATOR ACCESS; compare SHA-256 |
| EKern.exe, ESound.ldd, Esdrv.pdd | Exact local paths not yet established | AWAITING OPERATOR ACCESS; locate standalone copies by hash or extract from identified ROM; distinguish mismatches |
| ROM format notes | [docs/ROM-FORMAT.md](https://github.com/zxosg/psirom/blob/main/docs/ROM-FORMAT.md), direct fetch successful on main; Git blob `b2f450269a7c23b065a93bebc8fd5fcff0c7cc50` | AVAILABLE remotely; local checkout awaiting verification. CacheLdd mapping section references `reference/EPOC-SDK-Docker/install/cpp.zip`; verify archive and actual SDK locally |
| CacheLdd precedent | `osImages/netBook/CacheLdd_netbook_test/README.md` in Psirom | Reference only; successful loader acceptance is not safety proof |
| ER5 SDK/build host | Historical `/psion/epoc_cpp_sdk`, existing psion-toolchain CLI | AWAITING OPERATOR ACCESS; check SDK headers/import libraries, tool versions, reference build and SSH access |
| Target device and measurement equipment | Running netBook, ROM fingerprint, board revision, audio capture, logic analyzer | AWAITING OPERATOR ACCESS; record identity, backup and equipment availability |

## M0 local verification procedure

Set `PSISOUND_ROOT` and `PSIROM_ROOT` to the absolute paths of the local workspaces. Example macOS commands for known candidate ROM paths (not executed here):

```sh
cd "$PSISOUND_ROOT"
pwd -P
git status --short --branch
# If not a repository, record that fact; do not initialize.
cd "$PSIROM_ROOT"
pwd -P
git rev-parse HEAD
git status --short --branch
git hash-object docs/ROM-FORMAT.md
shasum -a 256 "$PWD/osImages/netBook/OS 2.IMG" "$PWD/osImages/netBook/OS.IMG" "$PWD/osImages/SavaJe/savaje-os.img"
```

After locating the three standalone driver/kernel files, run `shasum -a 256` on their exact resolved absolute paths and append the command/output. On Linux use `sha256sum`. Git blob IDs and SHA-256 digests are different identifiers. Record tool versions and UTC timestamps, file sizes, source/commit or extraction command, verification outcome and any mismatch; do not overwrite baseline hashes. Record the target fingerprint and its verification method separately. If the matching ROM is different, create a separate ABI profile and hash record. Never claim access or a successful match solely from filename, remote file size or existence of a repository.

## Local verification log (to be completed during M0)

| Input | Resolved absolute path / commit | Bytes | SHA-256 or fingerprint | Status / match | Evidence log / next action |
|---|---|---:|---|---|---|
| Pending actual local inventory | — | — | — | AWAITING OPERATOR ACCESS | Append dated command and output |

## Local verification performed for M0 (2026-12-10)

Read-only inspection was performed in the supplied local paths. The original historical table and its `/mnt/data` SHA-256 command output above are preserved unchanged. The local verification command was:

```sh
shasum -a 256 \
  "$PSIROM_ROOT/osImages/netBook/OS 2.IMG" \
  "$PSIROM_ROOT/psisound/EKern.exe" \
  "$PSIROM_ROOT/psisound/ESound.ldd" \
  "$PSIROM_ROOT/psisound/Esdrv.pdd" \
  "$PSIROM_ROOT/osImages/SavaJe/savaje-os.img"
```

All five values match the historical expected SHA-256 values. The repeatable inventory and full sizes/hashes are in [`research/logs/input-verification.json`](../research/logs/input-verification.json); it distinguishes the separate standalone analysis binaries from the executables embedded in the Build 254 ROM export.

Additional local facts:

- `OS 2.IMG` parses as EPOCARM ROM 1.05 Build 254, 10,989,824 bytes, base `0x50000000`, 399 entries. This identifies the analyzed file only; it does not fingerprint the running netBook.
- The local alternate `OS.IMG` is 14,648,032 bytes, SHA-256 `ff27cf57144a803701ddb7f63682604ad236f50c39caba7b75153a9dbb26cf18`. No expected hash was supplied, so it remains an unbaselined alternate.
- The Build 254 exports of `EKern.exe`, `ESound.ldd`, and `Esdrv.pdd` have hashes different from the standalone inputs. Preserve these as separate ABI candidates.
- The local SDK package is the EPOC Release 5 C++ SDK for Psion 5mx, with headers/docs, MARM libraries, GCC and packaging tools. Its compiler/packaging executables are Windows PE programs. It is an available reference SDK, not a verified netBook kernel build host.
- The private [`zxosg/psion-toolchain`](https://github.com/zxosg/psion-toolchain) repository is available remotely on `master`; its `scripts/psion_version.txt` reports 0.1.0. Read-only GitHub file blobs inspected: README `feda9a8efcafc49c0948213908299283905b9c2e`, verification status `8a012bf8904ff1f8ecb649bacab7e281379b7985`, build guide `03c2a47c88bb434e3ed387be1eaf90ddd3ffb00c`, version file `6e8bf73aa550d4c57f6f35830f1bcdc7a4a62f38`. The verification document reports prior live PatiSonic build/deploy evidence and explicitly leaves general SA-1100 compatibility unverified. No local checkout or `psion` command is present in this execution environment; current SSH/SDK host readiness was not tested.
- The local SDK root is `$SDK_INPUT_ROOT/C++ R5 (Psion 5mx)/r5-sdk-cpp/Cpp`. `Cpp/Readme.txt` identifies it as EPOC Release 5 C++ SDK and its tools as Windows-hosted. GCC, PETRAN, and MAKESIS tools exist as Windows PE binaries; their execution on a supported build host was not attempted.
- `PsiSound` currently has no Git metadata. The `Psirom` checkout is at `b17e2b51d166037ead276cb76115315af36e388b` and has pre-existing modifications and untracked files. It was not changed.
- Target model/board revision, running ROM fingerprint, board-level audio routing evidence, and capture equipment remain unavailable.

The structured inventory was generated with:

```sh
python3 research/scripts/verify_inputs.py --output research/logs/input-verification.json
```

No device fingerprint or hardware acceptance was performed.

Store raw verification logs locally under `research/logs/` or reference an equivalent approved path. Review public-repository content before publishing: do not commit proprietary binaries, private SDK contents, credentials, or machine-specific private information. This manifest is an operator handoff, not a public release artifact.
