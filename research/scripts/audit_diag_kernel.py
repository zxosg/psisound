#!/usr/bin/env python3
"""Check linked diagnostic ABI slots and resolve imports against both netBook ROMs."""

import argparse
import json
from pathlib import Path
import re
import sys

from check_diag_e32 import check_build, word
from map_rom_audio import hex32
from trace_playback import module


def ensure(condition, reason):
    if not condition:
        raise ValueError(reason)


def map_address(map_text, symbol):
    matches = re.findall(r"^\s*(0x[0-9a-f]+)\s+" + re.escape(symbol) + r"\s*$",
                         map_text, flags=re.MULTILINE)
    ensure(len(matches) == 1, f"missing or ambiguous link-map symbol: {symbol}")
    return int(matches[0], 16)


def check_slots(build_path, generic):
    map_text = (build_path / "diag.map").read_text()
    image = (build_path / "PsiAudioDiag.ldd").read_bytes()
    base = word(image, 0x4c)
    code_start = word(image, 0x64)
    code_size = word(image, 0x30)
    text_size = word(image, 0x60)
    pe_entry = map_address(map_text, "_E32Dll")
    entry = generic["driver"]["entry"]

    def address(symbol):
        return base + entry + map_address(map_text, symbol) - pe_entry

    def read(address):
        offset = address - base
        ensure(0 <= offset <= code_size - 4 and offset % 4 == 0,
               f"invalid code pointer {hex(address)}")
        return word(image, code_start + offset)

    factory = address("CreateLogicalDevice(void)")
    ensure(word(image, word(image, 0x58)) == factory - base, "ordinal 1 factory pointer")
    ensure(read(factory + 4) == 0xe3a00028, "factory allocates 40 bytes")
    create = address("DPsiAudioDiagDevice::CreateL(void)")
    ensure(read(create + 8) == 0xe3a00030, "CreateL allocates 48 bytes")

    control = address("DPsiAudioDiagChannel::DoControl(int, void *, void *)")
    instructions = [read(control + offset) for offset in range(0, 20, 4)]
    ensure(instructions == [0xe3a00a05, 0xe2800053, 0xe3510000, 0x13e00004, 0xe1a0f00e],
           "DoControl does not match the reviewed constant and return sequence")

    flat_imports = [(name, ordinal) for name, ordinals in generic["driver"]["imports"].items()
                    for ordinal in ordinals]
    def kernel_thunk(addr, ordinal):
        ensure([read(addr), read(addr + 4)] == [0xe59fc000, 0xe59cf000],
               "expected ARM import stub at virtual slot")
        slot = read(addr + 8)
        index, remainder = divmod(slot - (base + text_size), 4)
        ensure(remainder == 0 and 0 <= index < len(flat_imports), "IAT slot outside table")
        name, imported = flat_imports[index]
        ensure(name.casefold() == "ekern[100000b7].exe" and imported == ordinal
               and read(slot) == ordinal, f"virtual slot does not import EKern ordinal {ordinal}")
        return {"address": hex32(addr), "iat_address": hex32(slot), "kernel_ordinal": ordinal}

    device = address("DPsiAudioDiagDevice virtual table")
    channel = address("DPsiAudioDiagChannel virtual table")
    slots = {
        "device.remove": kernel_thunk(read(device + 0x1c), 104),
        "device.query_version": kernel_thunk(read(device + 0x20), 103),
        "device.is_available": kernel_thunk(read(device + 0x24), 102),
        "channel.close": kernel_thunk(read(channel + 0x10), 87),
    }
    for table, offset, symbol in (
        (device, 0x28, "DPsiAudioDiagDevice::Install(void)"),
        (device, 0x2c, "DPsiAudioDiagDevice::GetCaps(TDes8 &) const"),
        (device, 0x30, "DPsiAudioDiagDevice::CreateL(void)"),
        (channel, 0x1c, "DPsiAudioDiagChannel::DoCancel(int)"),
        (channel, 0x20, "DPsiAudioDiagChannel::DoRequest(int, void *, void *)"),
        (channel, 0x24, "DPsiAudioDiagChannel::DoCreateL(int, CBase *, TDesC8 const *, TVersion const &)"),
        (channel, 0x28, "DPsiAudioDiagChannel::DoControl(int, void *, void *)"),
    ):
        addr = read(table + offset)
        ensure(addr == address(symbol), f"unexpected compiled virtual slot for {symbol}")
        slots[symbol] = {"slot_offset": hex(offset), "address": hex32(addr)}
    return {
        "factory": hex32(factory),
        "allocation_bytes": {"device": 40, "channel": 48},
        "device_vtable": hex32(device),
        "channel_vtable": hex32(channel),
        "constant_control_words": [hex32(value) for value in instructions],
        "virtual_slots": slots,
    }


def check_rom(rom, generic):
    dependencies = {}
    for image in generic.values():
        for name, ordinals in image["imports"].items():
            dependencies.setdefault(name, set()).update(ordinals)
    result = {}
    for name, ordinals in dependencies.items():
        match = re.fullmatch(r"(\w+)\[([a-fA-F0-9]{8})\]\.(\w+)", name)
        ensure(match is not None, f"unexpected import name {name}")
        basename, uid, extension = match.groups()
        dll = module(rom, f"{basename}.{extension}")
        ensure(dll.read(dll.entry.address + 8)[0] == int(uid, 16), f"{name}: ROM UID mismatch")
        targets = {}
        for ordinal in sorted(ordinals):
            ensure(0 < ordinal <= len(dll.exports), f"{name}: missing ordinal {ordinal}")
            target = dll.exports[ordinal - 1]
            ensure(dll.code <= target < dll.text_end and target % 4 == 0,
                   f"{name}: ordinal {ordinal} is not an aligned text address")
            targets[str(ordinal)] = hex32(target)
        result[name] = targets
    return {"build": rom.version_word >> 16, "imports": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--psirom-root", required=True, type=Path)
    parser.add_argument("--build-dir", required=True, type=Path)
    parser.add_argument("rom", type=Path, nargs="+")
    args = parser.parse_args()
    sys.path.insert(0, str(args.psirom_root.resolve() / "Tools"))
    from psirom import EpocRom

    try:
        generic = check_build(args.build_dir)
        result = {
            "linked_slots": check_slots(args.build_dir, generic),
            "rom_profiles": [check_rom(EpocRom(path), generic) for path in args.rom],
        }
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
