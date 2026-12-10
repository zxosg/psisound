#!/usr/bin/env python3
"""Hash and inventory the fixed PsiAudio M0 inputs without copying them."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


EXPECTED = {
    "OS 2.IMG": "290cf0f2f30b88cb4d4f1eef0cd0783384b1337ac8c834abf45323a6ce611b9e",
    "EKern.exe": "ae72478c5bf1e44a6c20c4ded1e0fee9f6104f6a6a9a42b7a9265d54a7b3624d",
    "ESound.ldd": "7325a922efbf9f210080b5e048b3edc38e8398045bc44b2b1b51626f04047838",
    "Esdrv.pdd": "54f442963f4c4b5838422159958cc4865a4ff30da49cd667598aaceeaf1e2742",
    "savaje-os.img": "16d724b6ad42723eb39184dbcd39362a982bdda47b345a446d68a4ee678d3a05",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def record(name: str, path: Path, expected: Optional[str], role: str) -> dict:
    base = {"name": name, "path": str(path), "expected_sha256": expected, "role": role}
    if not path.is_file():
        return {**base, "size_bytes": None, "actual_sha256": None, "status": "MISSING"}
    actual = sha256_file(path)
    status = "MATCH" if expected and actual == expected else (
        "MISMATCH" if expected else "OBSERVED_UNBASELINED"
    )
    return {
        **base,
        "size_bytes": path.stat().st_size,
        "actual_sha256": actual,
        "status": status,
    }


def build_report(project_root: Path, psirom_root: Path) -> dict:
    netbook = psirom_root / "osImages/netBook"
    standalone = psirom_root / "psisound"
    savaje = psirom_root / "osImages/SavaJe/savaje-os.img"
    rows = [
        record("OS 2.IMG", netbook / "OS 2.IMG", EXPECTED["OS 2.IMG"], "full netBook Build 254 ROM candidate"),
        record("EKern.exe", standalone / "EKern.exe", EXPECTED["EKern.exe"], "standalone analysis input; separate build from OS 2.IMG export"),
        record("ESound.ldd", standalone / "ESound.ldd", EXPECTED["ESound.ldd"], "standalone analysis input; separate build from OS 2.IMG export"),
        record("Esdrv.pdd", standalone / "Esdrv.pdd", EXPECTED["Esdrv.pdd"], "standalone analysis input; separate build from OS 2.IMG export"),
        record("savaje-os.img", savaje, EXPECTED["savaje-os.img"], "SavaJe comparison image; not a netBook ROM"),
        record("OS.IMG", netbook / "OS.IMG", None, "alternate netBook image; no expected hash in v0.3 baseline"),
    ]
    exports = netbook / "export_254_comparison/files/System/Libs"
    for filename in ("EKern.exe", "ESound.ldd", "Esdrv.pdd"):
        rows.append(record(filename, exports / filename, None, "embedded Build 254 ROM export; not the standalone analysis input"))
    return {
        "schema": "psiaudio-m0-input-inventory-v1",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "project_root": str(project_root),
        "psirom_root": str(psirom_root),
        "target_rom_match": "UNKNOWN: no running-device fingerprint was obtained",
        "inputs": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    default_project = Path(__file__).resolve().parents[2]
    parser.add_argument("--project-root", type=Path, default=default_project)
    parser.add_argument("--psirom-root", type=Path, default=default_project.with_name("Psirom"))
    parser.add_argument("--output", type=Path, help="write JSON report; default is stdout")
    args = parser.parse_args()
    report = build_report(args.project_root.resolve(), args.psirom_root.resolve())
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    return 1 if any(row["status"] in {"MISSING", "MISMATCH"} for row in report["inputs"][:5]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
