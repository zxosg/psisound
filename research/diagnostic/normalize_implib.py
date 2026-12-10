#!/usr/bin/env python3
"""Use the member naming convention expected by the legacy EPOC PE linker."""

import argparse
from pathlib import Path
from struct import unpack_from


def normalize(data):
    if data[:8] != b"!<arch>\n":
        raise ValueError("expected a Unix ar archive")
    output = bytearray(data)
    names = set()
    offset = 8
    while offset < len(data):
        header = data[offset:offset + 60]
        if len(header) != 60 or header[58:60] != b"`\n":
            raise ValueError("bad archive member header")
        size = int(header[48:58])
        start = offset + 60
        member = data[start:start + size]
        if len(member) != size:
            raise ValueError("truncated import member")
        if header[:16].strip() not in {b"/", b"//", b"/SYM64/"}:
            machine, count, _, _, _, opt_size, _ = unpack_from("<HHIIIHH", member)
            if machine != 0x0a00 or opt_size:
                raise ValueError("expected an ARM COFF import object")
            sections = {}
            for i in range(count):
                pos = 20 + i * 40
                name = member[pos:pos + 8].rstrip(b"\0")
                length, pos = unpack_from("<II", member, pos + 16)
                if length and pos + length > len(member):
                    raise ValueError("section exceeds the import member")
                sections[name] = member[pos:pos + length]
            if b".idata$2" in sections:
                name = b"dh.o"
            elif sections.get(b".idata$7", b"").startswith(b"EKern[100000B7].exe\0"):
                name = b"dt.o"
            else:
                ordinal, = unpack_from("<I", sections[b".idata$4"])
                if ordinal & 0xffff0000 != 0x80000000:
                    raise ValueError("expected exactly one ordinal import")
                name = f"ds{ordinal & 0xffff:05}.o".encode()
            if name in names:
                raise ValueError(f"duplicate archive member {name!r}")
            names.add(name)
            # Changing just the fixed-width name preserves the ar index and offsets.
            output[offset:offset + 16] = (name + b"/").ljust(16, b" ")
        offset = start + size + size % 2
    if not {b"dh.o", b"dt.o"} <= names or len(names) <= 2:
        raise ValueError("incomplete import archive")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("generated", type=Path)
    parser.add_argument("normalized", type=Path)
    args = parser.parse_args()
    args.normalized.write_bytes(normalize(args.generated.read_bytes()))
