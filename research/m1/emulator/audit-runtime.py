#!/usr/bin/env python3
"""Compare a read-only observed OS mapping to a private pristine image."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("psirom_tools", type=Path)
parser.add_argument("reference", type=Path)
parser.add_argument("observation", type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.psirom_tools))
from psirom import EpocRom

rom = EpocRom(args.reference)
n = rom.image_prefix_size
reference = bytes(rom.data[n:])
observed = (args.observation / "m1e-runtime-rom.bin").read_bytes()
if len(reference) != len(observed):
    raise ValueError("observer range differs from OS body size")
unmapped = {int(word, 16) for word in (args.observation / "m1e-unmapped-pages.txt").read_text().split()}
offsets = [offset for offset, (left, right) in enumerate(zip(
    struct.iter_unpack("<I", reference), struct.iter_unpack("<I", observed),
)) if left != right and (offset * 4 & ~0xFFF) not in unmapped]
files = []
for basename in ("EKern.exe", "EUser.dll", "ESound.ldd", "Esdrv.pdd", "Medata.pdd"):
    for entry in rom.entries:
        if entry.path.rsplit("/", 1)[-1].lower() != basename.lower():
            continue
        start = entry.data_offset - n
        end = start + entry.size
        files.append({
            "entry": entry.path, "offset": hex(start), "size": entry.size,
            "original_sha256": sha256(reference[start:end]).hexdigest(),
            "observed_sha256": sha256(observed[start:end]).hexdigest(),
            "unmapped_pages": [hex(x) for x in sorted(unmapped) if x < end and start < x + 4096],
        })
groups = []
for offset in offsets:
    if groups and groups[-1][-1] + 1 == offset:
        groups[-1].append(offset)
    else:
        groups.append([offset])
changes = []
for group in groups:
    start, end = group[0] * 4, (group[-1] + 1) * 4
    path = next((e.path for e in rom.entries if e.data_offset - n <= start < e.data_offset - n + e.size), None)
    changes.append({
        "start": hex(start), "end_exclusive": hex(end), "entry": path,
        "original_words_le": reference[start:end].hex() if end-start <= 96 else None,
        "observed_words_le": observed[start:end].hex() if end-start <= 96 else None,
    })
words = {}
for offset in (0x128D0, 0x1C2CC, 0x293C04, 0x297FA0, 0x2981EC):
    words[hex(offset)] = {"original": reference[offset:offset+4].hex(),
                          "observed": observed[offset:offset+4].hex()}
report = {
    "build": rom.version_word >> 16,
    "reference_image_sha256": sha256(rom.data).hexdigest(),
    "observed_mapping_base": hex(rom.rom_base),
    "checked_bytes": len(reference),
    "unmapped_pages": [hex(page) for page in sorted(unmapped)],
    "changed_word_count": len(offsets),
    "changed_word_ranges": changes,
    "image_files": files,
    "channel_sharing_and_busy_patch_sites": words,
}
print(json.dumps(report, indent=2))
