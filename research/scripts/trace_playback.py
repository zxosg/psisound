#!/usr/bin/env python3
"""Verify selected playback control-flow edges against the two pinned ROMs."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys

from map_rom_audio import Module, arm_branch_target, hex32
from pcm_frames import decode_alaw_rom


# Explicit roots from the annotated trace. The code reads and checks each edge.
PROFILES = {
    450: (0x50293CC0, 0x50294D30, 0x5029751C, 0x502979F8, 0x5029874C,
          (0x50297974, 0x50297AE8, 0x50297B28, 0x502982A0)),
    254: (0x50290570, 0x502915E0, 0x50293DCC, 0x502942A8, 0x50295000,
          (0x50294224, 0x50294398, 0x502943BC, 0x50294B54)),
}
TEARDOWN_CALLS = {
    450: (0x50297B58, 0x50297B78, 0x50297B80, 0x50297B90, 0x50297B98),
    254: (0x502943EC, 0x50294400, 0x502943F4, 0x50294424, 0x5029442C),
}
USE_CASES = ("recording IRQ clock fill", "steady-state playback",
             "playback startup/drain fill", "recording startup clock fill")


def require(ok, label):
    if not ok:
        raise ValueError(f"ROM evidence did not match: {label}")


def word(mod, address):
    return mod.read(address)[0]


def data_at(mod, address, count):
    off = address - mod.entry.address
    if not 0 <= off <= len(mod.payload) - count:
        raise ValueError(f"out of {mod.entry.path} payload: {hex32(address)}")
    return mod.payload[off:off + count]


def literal(mod, address, reg):
    ins = word(mod, address)
    require(ins & 0xff7ff000 == 0xe51f0000 | (reg << 12), "PC-relative word load")
    offset = ins & 4095
    slot = address + 8 + (offset if ins & (1 << 23) else -offset)
    return word(mod, slot)


def verified_stub(mod, kernel, entry, ordinal):
    w1, w2, slot = mod.read(entry, 3)
    require((w1, w2) == (0xe59fc000, 0xe59cf000), "two-load ROM thunk")
    require(word(mod, slot) == kernel.exports[ordinal - 1], f"import ordinal {ordinal}")
    return slot


def edge(mod, source, destination, kind):
    require(arm_branch_target(source, word(mod, source)) == destination, kind)
    return {
        "kind": kind, "instruction": mod.location(source, 1, "ARM branch"),
        "target": hex32(destination),
    }


def module(rom, name):
    matches = [e for e in rom.entries if e.path.casefold() == f"system/libs/{name}".casefold()]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one ROM module {name}")
    return Module(rom, matches[0])


def inspect(rom, export_table):
    build = rom.version_word >> 16
    require(build in PROFILES, "known static research build")
    lc, submit, pc, table_load, stub, callers = PROFILES[build]
    ldd = module(rom, "ESound.ldd")
    pdd = module(rom, "Esdrv.pdd")
    kernel = module(rom, "EKern.exe")
    profile = next(p for p in export_table["profiles"] if p["build"] == build)
    digest = sha256(rom.data).hexdigest()
    require(digest == profile["rom_sha256"], "pinned ROM SHA-256")

    ldd_table = literal(ldd, lc + 0x10, 3)
    pdd_table = literal(pdd, pc + 0x28, 3)
    irq_table = literal(pdd, pc + 0x20, 3)
    for mod, addr, ins in [(ldd, lc + 0x14, 0xe5843000),
                           (pdd, pc + 0x2c, 0xe5843000),
                           (pdd, pc + 0x24, 0xe5843018)]:
        require(word(mod, addr) == ins, "constructor installs vtable")

    request = word(ldd, ldd_table + 0x20)
    request_cases = request + 0xc0
    require(word(ldd, request_cases - 8) == 0x979ff107, "request jump table")
    first_case = word(ldd, request_cases)
    edges = [edge(ldd, first_case + 0x5c, submit, "request 0 to playback submit")]
    require(word(ldd, submit + 0x80) == 0xe593f04c, "LDD virtual playback start")
    start = word(pdd, pdd_table + 0x4c)
    stop = word(pdd, pdd_table + 0x50)
    require(word(pdd, stop + 0x28) == 0x1580301c, "stop writes drain state")
    record = word(pdd, pdd_table + 0x68)
    adjustment = word(pdd, irq_table + 8)
    require(pdd.read(adjustment, 2) == (0xe2400008, 0xe51ff004), "IRQ adjustor thunk")
    irq = word(pdd, adjustment + 8)
    require(pdd.read(irq + 0x18, 5)[:2] == (0xe595301c, 0xe3530001),
            "IRQ dispatches on mode at object +0x1c")
    playback = arm_branch_target(irq + 0x28, word(pdd, irq + 0x28))
    require(playback is not None, "state 2 takes playback path")
    edges.extend([edge(pdd, irq + 0x28, playback, "IRQ state 2 to playback guard"),
                  edge(pdd, playback + 8, table_load - 4, "playback guard to FIFO path")])

    table_ptr = literal(pdd, table_load, 6)
    table = data_at(pdd, table_ptr, 512)
    expected = pack("<256h", *(decode_alaw_rom(i) for i in range(256)))
    require(table == expected, "all 256 A-law entries equal decode / 4")
    convert = callers[1] - 0x44
    require(pdd.read(convert + 0x24, 2) == (0xe1a03983, 0xe1a00823),
            "low 13-bit magnitude shifted into the CPU word")
    require(pdd.read(callers[1] - 0x18, 6) ==
            (0xe5d13001, 0xe1a03083, 0xe0833006, 0xe5d33001, 0xe1b023a3, 0x13800004),
            "read next A-law code and set bit 2 from decoded sign")
    verified_stub(pdd, kernel, stub, 487)
    irq_name = word(pdd, start + 0x128)
    require(data_at(pdd, irq_name, 14) == b"IrqSerial4Ssp\0", "SSP interrupt name")
    start_offsets = (0x8c, 0xc0, 0xd0, 0xe0, 0xe8, 0xf8, 0x108)
    start_ordinals = (566, 667, 341, 486, 488, 43, 179)
    teardown_ordinals = (169, 667, 488, 43, 407)
    ownership = []
    for address, ordinal in [
        *zip((start + n for n in start_offsets), start_ordinals),
        *zip(TEARDOWN_CALLS[build], teardown_ordinals),
    ]:
        entry = arm_branch_target(address, word(pdd, address))
        require(entry is not None, "ownership call")
        slot = verified_stub(pdd, kernel, entry, ordinal)
        ownership.append({
            "ordinal": ordinal, "call": pdd.location(address, 1, "ARM branch to ROM thunk"),
            "import_slot": pdd.location(slot, 1, "resolved function pointer"),
        })
    edges.extend(edge(pdd, call, stub, label) for call, label in zip(callers, USE_CASES))
    return {
        "build": build,
        "rom_sha256": digest,
        "ldd_vtable": hex32(ldd_table),
        "request_entry": hex32(request),
        "submit": hex32(submit),
        "pdd_vtable": hex32(pdd_table),
        "playback_start_pdd_slot_0x4c": hex32(start),
        "playback_stop_pdd_slot_0x50": hex32(stop),
        "record_start_pdd_slot_0x68": hex32(record),
        "irq_secondary_vtable": hex32(irq_table),
        "irq_adjustor_thunk": hex32(adjustment),
        "irq_entry": hex32(irq),
        "ldd_supply_slot_0x30": hex32(word(ldd, ldd_table + 0x30)),
        "ldd_receive_slot_0x34": hex32(word(ldd, ldd_table + 0x34)),
        "conversion_block": hex32(convert),
        "alaw_table_address": hex32(table_ptr),
        "alaw_table_rom_offset": hex(pdd.offset(table_ptr)),
        "alaw_table_sha256": sha256(table).hexdigest(),
        "native_control_flow_edges": edges,
        "irq_name": "IrqSerial4Ssp",
        "irq_name_address": hex32(irq_name),
        "startup_and_teardown_calls": ownership,
    }, table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--psirom-root", required=True, type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--savaje", required=True, type=Path)
    parser.add_argument("--extract-alaw", type=Path, help="optional raw table output outside the project")
    parser.add_argument("rom", type=Path, nargs="+")
    args = parser.parse_args()
    sys.path.insert(0, str(args.psirom_root.resolve() / "Tools"))
    from psirom import EpocRom

    try:
        baseline = json.loads(args.baseline.read_text())
        maps = [inspect(EpocRom(path), baseline) for path in args.rom]
        require(all(table == maps[0][1] for _, table in maps), "both builds agree")
        if args.extract_alaw:
            with args.extract_alaw.open("xb") as stream:
                stream.write(maps[0][1])
    except (OSError, ValueError, StopIteration) as error:
        parser.exit(1, f"playback trace failed: {error}\n")
    image = args.savaje.read_bytes()
    require(sha256(image).hexdigest() ==
            "16d724b6ad42723eb39184dbcd39362a982bdda47b345a446d68a4ee678d3a05",
            "pinned SavaJe image")
    require(image[0x3abec:0x3ac0c] == pack(
        "<8I", 0xe1a02807, 0xe00327a2, 0x13822004, 0xe585206c,
        0xe5953074, 0xe1a07006, 0xe3130002, 0xe0d160b2
    ) and image[0x3ad88:0x3ad8c] == pack("<I", 0xfff8), "SavaJe PCM conversion words")
    print(json.dumps({
        "profiles": [result for result, _ in maps],
        "savaje": {
            "sha256": sha256(image).hexdigest(),
            "packing_file_offset": "0x3abd4",
            "packing_bytes_le": image[0x3abd4:0x3ac0c].hex(" "),
            "mask_literal_file_offset": "0x3ad88",
            "mask_literal": "0xfff8",
        },
    }, indent=2))


if __name__ == "__main__":
    main()
