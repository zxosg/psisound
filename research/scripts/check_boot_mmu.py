#!/usr/bin/env python3
"""Check the peripheral mapping constructors in the pinned netBook OS files."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from map_rom_audio import arm_branch_target

PROFILES = {
    450: ("ff27cf57144a803701ddb7f63682604ad236f50c39caba7b75153a9dbb26cf18",
          0xD5C, 0xDD8, 0xE70, 0xDCC, 0xC2C),
    254: ("290cf0f2f30b88cb4d4f1eef0cd0783384b1337ac8c834abf45323a6ce611b9e",
          0xD9C, 0xE18, 0xEB0, 0xE0C, 0xC44),
}
BOOT_VA = 0x50000000
PREFIX = 0x100


def inspect(path, build):
    digest, table, mapper, literals, attributes, ttbr = PROFILES[build]
    image = path.read_bytes()
    if sha256(image).hexdigest() != digest:
        raise ValueError(f"{path}: expected the pinned Build {build} ROM")

    def read(offset, count=1):
        return unpack_from(f"<{count}I", image, offset + PREFIX)

    def verify(offset, *expected):
        if read(offset, len(expected)) != expected:
            raise ValueError(f"Unexpected Build {build} words at {BOOT_VA + offset:#x}")

    table_immediate = (table - 0xB74) // 4
    verify(0xB64, 0xE92D4000, 0xE3A00316, 0xE28F1F00 | table_immediate,
           0xE3A02028, 0xE3A03B01)
    for call, target in [(0xB78, mapper), (0xB8C, 0x640), (0xBA0, 0x640)]:
        if arm_branch_target(BOOT_VA + call, read(call)[0]) != BOOT_VA + target:
            raise ValueError(f"Unexpected Build {build} call at {BOOT_VA + call:#x}")
    verify(mapper + 0x5C, 0xE4917004, 0xE31700FF, 0x18BD80E6)
    verify(mapper + 0x78, 0xE1866007, 0xE3866002, 0xE7846005, 0xE2855004)
    verify(0xB94, 0xE3A01201, 0xE3A02028, 0xE3A03A01)
    verify(0x690, 0xE1876A26, 0xE1A07003, 0xE7846005)
    verify(ttbr, 0xEE028F10)
    verify(attributes, 0x0B100552)
    verify(literals, 0x58020000, 0xB0100000, 0x58030000, 0x40020000)
    physical = (*range(0x80000000, 0x80080000, 0x10000),
                *range(0x90000000, 0x90070000, 0x10000), 0xA0000000, 0xB0000000)
    verify(table, *physical, 0xFF)

    attr = read(attributes)[0]
    sparse_flags = ((attr & 3) << 4) | (attr & 0xC) | 2
    pages = {index: pa | sparse_flags for index, pa in enumerate(physical)}
    pages.update({0x20 + i: (0xB0100000 + (i << 12)) | (attr & 0xFFF) for i in range(16)})
    pages[0x30] = 0x10000000 | (attr & 0xFFF)
    targets = (0x58006000, 0x5800706C, 0x58010000, 0x58030008)
    return {
        "build": build,
        "rom_sha256": digest,
        "targets": [
            {"va": hex(va), "descriptor": hex(pages[(va >> 12) & 0xFF]),
             "pa": hex((pages[(va >> 12) & 0xFF] & 0xFFFFF000) | (va & 0xFFF))}
            for va in targets
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-450", required=True, type=Path)
    parser.add_argument("--build-254", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps([inspect(args.build_450, 450), inspect(args.build_254, 254)], indent=2))
