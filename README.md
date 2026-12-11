# PsiAudio

PsiAudio is a proposed EPOC32 ER5 PCM audio extension for the Psion netBook. The project is in M0 research and build readiness.

- **M0-A audio path:** HOLD pending the running device ROM fingerprint and independent board routing evidence. Static playback and PCM results cover netBook ROM Builds 450 and 254.
- **M0-B diagnostic:** The Synology R5 SDK built the minimal no-MMIO LDD and its client. Both artifacts passed static ABI and import checks against the two research ROMs. Target loading awaits engineering review and separate M1 approval.

- **WP5 emulator testing:** Native netBook boot, stock application input and Remote Link file round-trip passed on both research builds. [Emulator reports and reproduction commands](docs/EMULATOR.md).
- **M1 review package:** [Fingerprint and operator procedure](docs/M1_OPERATOR.md). Physical testing awaits approval.

See the [development plan](docs/PsiAudio_Development_Plan_v0.3.md), [status](docs/STATUS.md), [build procedure](docs/BUILD_READINESS.md), and [input manifest](docs/INPUTS.md). The repository includes source and text evidence. Build binaries and proprietary inputs stay in the operator workspace.

The [reproduction commands](docs/REPRODUCE_M0.md) cover the playback trace, golden vectors, and diagnostic ABI.
