# Reproduce M0 follow-up evidence

Run from the PsiSound project root. Supply equivalent input roots if the repositories are checked out elsewhere. Python uses the existing Psirom read-only parser. The evidence commands read both ROMs and the SDK ZIP in place.

```sh
psirom=/path/to/Psirom
netbook="$psirom/osImages/netBook"
savaje="$psirom/osImages/SavaJe/savaje-os.img"
out=$(mktemp -d)

python3 -B research/scripts/trace_playback.py \
  --psirom-root "$psirom" \
  --baseline research/logs/netbook-rom-audio-map.json \
  --savaje "$savaje" --extract-alaw "$out/alaw.bin" \
  "$netbook/OS.IMG" "$netbook/OS 2.IMG" > "$out/playback-trace.json"

python3 -B research/scripts/check_minimal_ldd.py \
  --psirom-root "$psirom" \
  --sdk-zip "$psirom/reference/EPOC-SDK-Docker/install/cpp.zip" \
  "$netbook/OS.IMG" "$netbook/OS 2.IMG" > "$out/minimal-ldd-abi.json"

python3 -B research/scripts/pcm_frames.py > "$out/pcm-golden-vectors.json"
shasum -a 256 "$out/alaw.bin"
for report in playback-trace minimal-ldd-abi pcm-golden-vectors; do
  cmp "$out/$report.json" "research/logs/$report.json" || break
done
python3 -B -m unittest discover -s tests -v
```

The expected A-law digest is `77ae8baceb89e1d3116e5e60b93c75762e5a6ad13a5759b2a1c505beb2f974b5`. The two builds return the same table. The extraction remains in the scratch directory. The code checks the cited instruction words and their targets. The annotated call graph in [PLAYBACK_TRACE.md](PLAYBACK_TRACE.md) documents the surrounding guards, data sources and conclusions from reviewing the ARM disassembly.

For independent decoding of individual instructions on macOS, use the stored byte order in the JSON to construct a temporary ARM section. For example, the Build 450 caller `0x50297ae8` holds little-endian bytes `17 03 00 eb`:

```sh
cat > "$out/instruction.s" <<'ARM'
.syntax unified
.arm
.text
.inst 0xeb000317
ARM
clang --target=arm-none-eabi -march=armv4 -c "$out/instruction.s" -o "$out/instruction.o"
objdump -d --adjust-vma=0x50297ae8 "$out/instruction.o"
```

The expected branch target is `0x5029874c`. Read literal pools, virtual tables and import slots as data. Do not infer executable control flow from words that happen to decode as instructions.
