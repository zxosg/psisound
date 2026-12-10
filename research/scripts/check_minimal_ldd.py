#!/usr/bin/env python3
"""Compare the R5 SDK import archive with native LDD layout evidence."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from
import sys
from zipfile import ZipFile

from map_rom_audio import arm_branch_target, hex32
from trace_playback import data_at, literal, module, require, verified_stub, word


SDK_MEMBER = "Cpp/EPOC32/Release/MARM/Rel/EKERN.LIB"
ABI_ORDINALS = (87, 89, 90, 91, 92, 98, 100, 101, 102, 103, 104, 105, 106)
HARDWARE_ORDINALS = (43, 169, 179, 341, 388, 407, 429, 436, 437, 486, 487,
                     488, 492, 493, 494, 512, 566, 576, 667, 687, 695, 739, 740, 749)


def decode_archive(blob):
    require(blob.startswith(b"!<arch>\n"), "SDK ar magic")
    pos = 8
    symbols = {}
    dll = None
    while pos < len(blob):
        header = blob[pos:pos + 60]
        require(len(header) == 60 and header[58:60] == b"`\n", "ar member header")
        size = int(header[48:58])
        member = blob[pos + 60:pos + 60 + size]
        require(len(member) == size, "ar member length")
        pos += 60 + size + size % 2
        if header.startswith(b"dt.o/"):
            match = re.search(rb"EKERN\[[0-9A-Fa-f]{8}\]\.EXE", member, re.I)
            require(match is not None, "EKERN import target name")
            dll = match.group().decode()
        if not header.startswith(b"ds"):
            continue
        machine, section_count, _, sym, count, optional_size, _ = unpack_from("<HHIIIHH", member)
        require(machine == 0x0a00 and optional_size == 0, "R5 ARM COFF import object")
        iat = None
        for index in range(section_count):
            at = 20 + 40 * index
            if member[at:at + 8] == b".idata$4":
                length, offset = unpack_from("<II", member, at + 16)
                require(length == 4, "one ordinal per import member")
                iat, = unpack_from("<I", member, offset)
        require(iat is not None and iat & 0xffff0000 == 0x80000000, "import by ordinal")
        index = 0
        string_base = sym + count * 18
        while index < count:
            at = sym + index * 18
            _, section, _, storage, auxiliaries = unpack_from("<IhHBB", member, at + 8)
            if section == 1 and storage == 2:
                name = member[at:at + 8]
                if name[:4] == bytes(4):
                    start = string_base + unpack_from("<I", name, 4)[0]
                    name = member[start:member.index(0, start)]
                symbols.setdefault(iat & 0xffff, []).append(name.rstrip(bytes(1)).decode())
            index += 1 + auxiliaries
    require(dll is not None, "SDK import name available")
    return dll, symbols


def resolve_branch(mod, address):
    target = arm_branch_target(address, word(mod, address))
    require(target is not None, "native branch")
    return target


def check_native(rom, symbols):
    k, video, audio = (module(rom, name) for name in ("EKern.exe", "Video.ldd", "ESound.ldd"))
    build = rom.version_word >> 16
    factory = video.exports[0]
    require(word(video, factory + 4) == 0xe3a00028, "Video factory allocates 40 bytes")
    v_ctor = resolve_branch(video, factory + 0x30)
    require(word(video, v_ctor + 0x14) == 0xe5843000, "Video factory vptr store")
    v_table = literal(video, v_ctor + 0x10, 3)
    v_create = word(video, v_table + 0x30)
    require(word(video, v_create + 0xc) == 0xe3a00034, "Video channel allocation 52 bytes")
    v_chan_ctor = resolve_branch(video, v_create + 0x24)
    require(word(video, v_chan_ctor + 0x10) == 0xe5843000, "Video channel vptr store")
    v_chan_table = literal(video, v_chan_ctor + 0xc, 3)
    verified_stub(video, k, resolve_branch(video, v_chan_ctor + 8), 101)
    verified_stub(audio, k, resolve_branch(audio, audio.exports[0] + 0x28), 106)

    device_ctor = k.exports[105]
    channel_ctor = k.exports[100]
    device_table = literal(k, device_ctor + 0xc, 3)
    channel_table = literal(k, channel_ctor + 0x10, 3)
    for offset, ordinal in ((8, 105), (0x1c, 104), (0x20, 103), (0x24, 102)):
        require(word(k, device_table + offset) == k.exports[ordinal - 1], "base device vtable")
    for offset, ordinal in ((8, 100), (0x10, 87), (0x24, 92), (0x28, 91)):
        require(word(k, channel_table + offset) == k.exports[ordinal - 1], "base channel vtable")
    require(k.read(channel_ctor + 0x18, 4) ==
            (0xe584502c, 0xe5953024, 0xe2833001, 0xe5853024), "channel owner and open count")
    require(k.read(k.exports[90], 2) == (0xe3e00004, 0xe1a0f00e), "default DoControl")
    return {
        "build": build,
        "rom_sha256": sha256(rom.data).hexdigest(),
        "ekern_uid3": hex32(word(k, k.entry.address + 8)),
        "video_factory": hex32(factory),
        "video_create_channel": hex32(v_create),
        "video_vtable": hex32(v_table),
        "video_channel_vtable": hex32(v_chan_table),
        "video_channel_control": hex32(word(video, v_chan_table + 0x28)),
        "kernel_base_vtables": {"device": hex32(device_table), "channel": hex32(channel_table)},
        "sdk_symbols_and_native_locations": {
            str(ordinal): {
                "sdk_symbol_at_ordinal": symbols.get(ordinal, []),
                "native_address": hex32(k.exports[ordinal - 1]),
                "first_8_bytes_le": data_at(k, k.exports[ordinal - 1], 8).hex(" "),
            }
            for ordinal in ABI_ORDINALS + HARDWARE_ORDINALS
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--psirom-root", type=Path, required=True)
    parser.add_argument("--sdk-zip", type=Path, required=True)
    parser.add_argument("rom", type=Path, nargs="+")
    args = parser.parse_args()
    sys.path.insert(0, str(args.psirom_root.resolve() / "Tools"))
    from psirom import EpocRom

    with ZipFile(args.sdk_zip) as archive:
        blob = archive.read(SDK_MEMBER)
    dll, sdk_symbols = decode_archive(blob)
    print(json.dumps({
        "sdk_archive_member": SDK_MEMBER,
        "sdk_lib_sha256": sha256(blob).hexdigest(),
        "sdk_link_target": dll,
        "profiles": [check_native(EpocRom(path), sdk_symbols) for path in args.rom],
    }, indent=2))


if __name__ == "__main__":
    main()
