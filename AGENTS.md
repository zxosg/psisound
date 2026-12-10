# PsiAudio project instructions

- Follow `docs/PsiAudio_Development_Plan_v0.3.md`; its M0 scope ends before target loading or hardware writes.
- Keep the operator’s Psirom checkout read-only. Preserve its existing modified and untracked files.
- Keep ROMs, extracted binaries, SDK contents, credentials, and machine-specific settings out of this project and out of any public repository.
- Treat ROM ordinals, signatures, addresses, class layouts, mappings, and audio-route claims as candidates until evidenced against the matching target ROM.
- Separate historical analysis hashes, local file hashes, and the running-device fingerprint. Never substitute one for another.
- Do not initialize Git, push, publish, merge, or modify Cinema/PatiSonic without a separate explicit request.
- Do not load experimental kernel code, modify ROMs, reboot/flash, or write hardware registers. Hardware gates require operator execution and returned logs.
- Label each technical statement as verified, candidate/inferred, or unresolved, with source and confidence.
