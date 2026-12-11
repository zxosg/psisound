#!/usr/bin/env python3
"""Check M1 EXE imports, the probe's load isolation and the linked ROM targets."""

import argparse
import json
from pathlib import Path
import re
import sys

from audit_diag_kernel import check_rom
from check_diag_e32 import describe


PROGRAMS = ("PsiAudioProbe", "PsiAudioOnce", "PsiAudioStress")
LOAD_SYMBOLS = ("User::LoadLogicalDevice(", "User::FreeLogicalDevice(")
DEPENDENCIES = {"efsrv[100000bd].dll", "euser[100000c1].dll"}


def audit(build_dir):
    images = {}
    for index, name in enumerate(PROGRAMS):
        image = describe(build_dir / f"{name}.exe")
        deps = {dependency.casefold() for dependency in image["imports"]}
        if (image["uids"] != (0x1000007a, 0, 0x0f505303 + index)
                or image["cpu"] != 0x2000 or image["flags"] & 3 != 2 or image["export_count"]
                or image["entry"] % 4 or image["entry"] >= image["text_size"] or deps != DEPENDENCIES):
            raise ValueError(f"{name}: unexpected classic ARM E32 executable metadata")
        link_map = (build_dir / f"{name}.map").read_text()
        if any((symbol in link_map) != (index != 0) for symbol in LOAD_SYMBOLS):
            raise ValueError(f"{name}: unexpected logical-device load/unload imports")
        text = (build_dir / f"{name}-arm.txt").read_text()
        for line in text.splitlines():
            if re.match(r"^\s*[0-9a-f]+:", line) and re.search(
                r"\b(bx|blx)(eq|ne|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al)?\b", line
            ):
                raise ValueError(f"{name}: possible branch exchange: {line.strip()}")
        images[name] = image
    return images


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--psirom-root", required=True, type=Path)
    parser.add_argument("--build-dir", required=True, type=Path)
    parser.add_argument("rom", type=Path, nargs="+")
    args = parser.parse_args()
    sys.path.insert(0, str(args.psirom_root.resolve() / "Tools"))
    from psirom import EpocRom

    try:
        images = audit(args.build_dir)
        result = {
            "images": images,
            "probe_has_load_or_unload_import": False,
            "rom_profiles": [check_rom(EpocRom(path), images) for path in args.rom],
        }
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
