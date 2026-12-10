#!/usr/bin/env python3
"""Map netBook ROM exports and candidate native audio callers using Psirom."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack, unpack_from
import sys


MODULES = ("EKern.exe", "ESound.ldd", "Esdrv.pdd", "Medata.pdd")
PLAN_ORDINALS = (
    43, 168, 330, 486, 487, 488, 489, 492, 493, 494, 550, 551, 552, 553,
    554, 555, 556, 557, 561, 585, 586, 587, 588, 589, 590, 591, 607, 609,
    610, 611, 612, 613, 614,
)


def hex32(value):
    return f"0x{value:08x}"


def words(data, offset, count):
    if offset < 0 or count < 0 or offset + 4 * count > len(data):
        raise ValueError(f"{count} ROM words out of range at {hex(offset)}")
    return unpack_from(f"<{count}I", data, offset)


class Module:
    def __init__(self, rom, entry):
        self.rom = rom
        self.entry = entry
        self.payload = rom.file_bytes(entry)
        header = words(self.payload, 0, 25)
        if header[0] not in {0x10000079, 0x1000007A}:
            raise ValueError(f"{entry.path}: unsupported ROM executable UID")
        self.entry_point, self.code = header[4:6]
        self.code_size, self.text_size = header[7:9]
        self.code_offset = self.code - entry.address
        self.text_end = self.code + self.text_size
        start = self.code_offset
        if (start < 100 or start % 4 or self.text_size % 4
                or not 0 < self.text_size <= self.code_size
                or start + self.code_size > len(self.payload)):
            raise ValueError(f"{entry.path}: inconsistent ROM code range")
        self.text = self.payload[start:start + self.text_size]
        export_count, self.export_address = header[15:17]
        self.exports = self.read(self.export_address, export_count) if export_count else ()

    def offset(self, address):
        return address - self.rom.rom_base + self.rom.image_prefix_size

    def read(self, address, count=1):
        if address < self.rom.rom_base or address % 4:
            raise ValueError(f"invalid ROM word address {hex(address)}")
        return words(self.rom.data, self.offset(address), count)

    def location(self, address, count, kind):
        return {
            "address": hex32(address),
            "rom_offset": hex(self.offset(address)),
            "kind": kind,
            "bytes_le": " ".join(w.to_bytes(4, "little").hex(" ") for w in self.read(address, count)),
        }

    def describe(self):
        e = self.entry
        return {
            "rom_path": e.path,
            "payload_address": hex32(e.address),
            "payload_rom_offset": hex(e.data_offset),
            "payload_size": e.size,
            "payload_sha256": sha256(self.payload).hexdigest(),
            "entry_point": hex32(self.entry_point),
            "code_address": hex32(self.code),
            "code_rom_offset": hex(self.offset(self.code)),
            "code_size": self.code_size,
            "text_size": self.text_size,
            "export_table_address": hex32(self.export_address),
            "export_count": len(self.exports),
            "export_addresses_in_ordinal_order": [hex32(address) for address in self.exports],
        }


def arm_branch_target(address, word):
    if word >> 28 == 15 or word & 0x0E000000 != 0x0A000000:
        return None
    displacement = word & 0xFFFFFF
    if displacement & 0x800000:
        displacement -= 0x1000000
    return (address + 8 + displacement * 4) & 0xFFFFFFFF


def find_callers(module, ordinals_by_address):
    """Scan for B/BL to an exact two-instruction ROM import stub pattern."""
    for offset, (word,) in enumerate(iter_unpack("<I", module.text)):
        caller = module.code + offset * 4
        stub = arm_branch_target(caller, word)
        if stub is None or not module.code <= stub <= module.text_end - 12:
            continue
        load_slot, load_pc, slot = module.read(stub, 3)
        if (load_slot, load_pc) != (0xE59FC000, 0xE59CF000):
            continue
        if slot % 4 or not module.text_end <= slot <= module.code + module.code_size - 4:
            continue
        target, = module.read(slot)
        if target in ordinals_by_address:
            yield {
                "module": module.entry.path,
                "candidate_ordinals": ordinals_by_address[target],
                "caller": module.location(caller, 1, "ARM B/BL pattern"),
                "stub": module.location(stub, 2, "ldr ip, [pc]; ldr pc, [ip]"),
                "stub_literal": module.location(stub + 8, 1, "import slot pointer"),
                "import_slot": module.location(slot, 1, "resolved function pointer"),
                "target": hex32(target),
            }


def trace_ssp_write(kernel):
    # Exact instructions corroborated with LLVM disassembly on both input ROMs.
    address = kernel.exports[487 - 1]
    load, branch, register = kernel.read(address, 3)
    if load != 0xE59F1000 or branch >> 24 != 0xEA or register != 0x5800706C:
        raise ValueError("ordinal 487 no longer matches the known SSP write sequence")
    helper = arm_branch_target(address + 4, branch)
    if not kernel.code <= helper <= kernel.text_end - 8:
        raise ValueError("SSP write helper is outside kernel text")
    if kernel.read(helper, 2) != (0xE5810000, 0xE1A0F00E):
        raise ValueError("SSP write helper no longer matches STR and return")
    return {
        "ordinal": 487,
        "entry": kernel.location(address, 2, "ldr r1, [pc]; b helper"),
        "literal": kernel.location(address + 8, 1, "MMIO address data"),
        "helper": kernel.location(helper, 2, "str r0, [r1]; mov pc, lr"),
        "store_address": hex32(register),
    }


def map_rom(rom, standalone_root):
    by_path = {}
    for entry in rom.entries:
        by_path.setdefault(entry.path.casefold(), []).append(entry)
    modules = {}
    for name in MODULES:
        matches = by_path.get(f"system/libs/{name.casefold()}", [])
        if len(matches) != 1:
            raise ValueError(f"expected exactly one ROM entry for {name}, found {len(matches)}")
        modules[name] = Module(rom, matches[0])

    kernel = modules["EKern.exe"]
    ordinals_by_address = {}
    candidates = {}
    for ordinal in PLAN_ORDINALS:
        address = kernel.exports[ordinal - 1]
        ordinals_by_address.setdefault(address, []).append(ordinal)
        candidates[str(ordinal)] = hex32(address)
    standalone_match = {}
    for name in MODULES[:3]:
        path = standalone_root / name
        standalone_match[name] = (
            modules[name].payload == path.read_bytes() if path.is_file() else None
        )
    return {
        "rom_filename": rom.path.name,
        "rom_sha256": sha256(rom.data).hexdigest(),
        "build": rom.version_word >> 16,
        "rom_base": hex32(rom.rom_base),
        "image_prefix_size": hex(rom.image_prefix_size),
        "modules": {name: module.describe() for name, module in modules.items()},
        "standalone_bytes_match": standalone_match,
        "candidate_ordinal_addresses": candidates,
        "candidate_callers": [
            caller for name in MODULES[1:] for caller in find_callers(modules[name], ordinals_by_address)
        ],
        "verified_ssp_write_in_rom": trace_ssp_write(kernel),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--psirom-root", type=Path, required=True)
    parser.add_argument("rom", type=Path, nargs="+")
    args = parser.parse_args()
    sys.path.insert(0, str(args.psirom_root.resolve() / "Tools"))
    from psirom import EpocRom

    try:
        profiles = [map_rom(EpocRom(path), args.psirom_root / "psisound") for path in args.rom]
    except (OSError, ValueError, IndexError) as error:
        parser.exit(1, f"ROM map failed: {error}\n")
    print(json.dumps({
        "schema": "psiaudio-rom-audio-map-v1",
        "scope": "Static ROM evidence. The caller scan is incomplete and does not prove execution.",
        "profiles": profiles,
    }, indent=2))


if __name__ == "__main__":
    main()
