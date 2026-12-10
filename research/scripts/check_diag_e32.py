#!/usr/bin/env python3
"""Read classic ARM E32 imports and check the M0 diagnostic build artifacts."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from


KERNEL = "ekern[100000b7].exe"
DRIVER_UIDS = (0x10000079, 0x100000ae, 0x0f505301)
CLIENT_UIDS = (0x1000007a, 0, 0x0f505302)


def word(data, offset):
    if offset < 0 or offset + 4 > len(data):
        raise ValueError(f"truncated word at {offset:#x}")
    return unpack_from("<I", data, offset)[0]


def describe(path):
    data = path.read_bytes()
    if len(data) < 0x78 or data[0x10:0x14] != b"EPOC":
        raise ValueError(f"{path.name}: expected a classic E32 image")
    count = word(data, 0x54)
    start = word(data, 0x6c)
    imports = {}
    if count:
        if start < 0x78:
            raise ValueError(f"{path.name}: missing import section")
        end = start + word(data, start)
        if end > len(data):
            raise ValueError(f"{path.name}: invalid import section length")
        pos = start + 4
        blocks = []
        for _ in range(count):
            name_offset = start + word(data, pos)
            ordinal_count = word(data, pos + 4)
            pos += 8
            if pos + 4 * ordinal_count > end:
                raise ValueError(f"{path.name}: import block exceeds its section")
            ordinals = unpack_from(f"<{ordinal_count}I", data, pos)
            pos += ordinal_count * 4
            blocks.append((name_offset, ordinals))
        for name_offset, ordinals in blocks:
            if not pos <= name_offset < end:
                raise ValueError(f"{path.name}: invalid import name offset")
            name = data[name_offset:data.index(0, name_offset, end)].decode("ascii")
            if name.casefold() in (known.casefold() for known in imports):
                raise ValueError(f"{path.name}: duplicate import {name}")
            imports[name] = ordinals
    return {
        "filename": path.name,
        "sha256": sha256(data).hexdigest(),
        "uids": tuple(word(data, offset) for offset in (0, 4, 8)),
        "cpu": word(data, 0x14),
        "flags": word(data, 0x2c),
        "entry": word(data, 0x48),
        "text_size": word(data, 0x60),
        "export_count": word(data, 0x5c),
        "imports": imports,
    }


def check_build(directory):
    driver = describe(directory / "PsiAudioDiag.ldd")
    client = describe(directory / "PsiAudioDiagClient.exe")
    for image, uids, export_count in ((driver, DRIVER_UIDS, 1), (client, CLIENT_UIDS, 0)):
        if image["uids"] != uids or image["cpu"] != 0x2000:
            raise ValueError(f"{image['filename']}: unexpected E32 UIDs or ARM CPU tag")
        expected_flag_bits = 3 if uids == DRIVER_UIDS else 2
        if image["flags"] & 3 != expected_flag_bits:
            raise ValueError(f"{image['filename']}: unexpected DLL or nocall flags")
        if (image["export_count"] != export_count
                or image["entry"] % 4 or image["entry"] >= image["text_size"]):
            raise ValueError(f"{image['filename']}: unexpected E32 exports or entry")
    allowlist = {87, 90, 91, 92, 98, 100, 101, 102, 103, 104, 105, 106}
    required = {87, 98, 100, 101, 102, 103, 104, 105, 106}
    driver_imports = {name.casefold(): ordinals for name, ordinals in driver["imports"].items()}
    ordinals = set(driver_imports.get(KERNEL, ()))
    if not required <= ordinals <= allowlist:
        raise ValueError(f"unexpected netBook kernel ordinals: {sorted(ordinals)}")
    euser = "euser[100000c1].dll"
    if set(driver_imports) != {KERNEL, euser}:
        raise ValueError(f"unexpected LDD dependency set: {sorted(driver_imports)}")
    if set(name.casefold() for name in client["imports"]) != {euser}:
        raise ValueError("the user client must link to EUser only")
    for name in ("diag-arm.txt", "client-arm.txt"):
        for line in (directory / name).read_text().splitlines():
            if re.match(r"^\s*[0-9a-f]+:", line) and re.search(
                r"\b(bx|blx)(eq|ne|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al)?\b", line
            ):
                raise ValueError(f"{name}: potential unsupported branch exchange: {line.strip()}")
    return {"driver": driver, "client": client}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--inspect", type=Path, nargs="+")
    mode.add_argument("--check-build", type=Path)
    args = parser.parse_args()
    try:
        report = check_build(args.check_build) if args.check_build else [
            describe(path) for path in args.inspect
        ]
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
