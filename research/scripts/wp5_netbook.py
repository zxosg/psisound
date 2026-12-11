#!/usr/bin/env python3
"""Local netBook boot checks and offline validation of a future guest test."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

REVISION = "774e230e8f9e9c4cf188b164910f6bb8d54609c6"
BOOTLOADER = "76d18f8b9cc86a7a338274d151b14ef4bdb36d86402e169debc3e56313cc7d1a"
IMAGES = {
    254: "290cf0f2f30b88cb4d4f1eef0cd0783384b1337ac8c834abf45323a6ce611b9e",
    450: "ff27cf57144a803701ddb7f63682604ad236f50c39caba7b75153a9dbb26cf18",
}
DESKTOP_CHROME = "ba9b3d6df377f76eb7246cbcbc3a7b70fd37d1ea945a5eb6b4ecdbe6b6084d1c"
MARKER = b"PsiSound WP5 harmless file transport marker\n"
PHASES = {"fingerprint": 0, "once": 1, "stress": 50}
ARTIFACTS = {
    "01-fingerprint/PsiAudioProbe.exe": "bc254cd2d9bdbc65c4a2c12c4ef340069c43a83dc7b0476bfb6617e9a93abecb",
    "02-approval-required/PsiAudioDiag.ldd": "c0b193550522e1c52770678796356c60b269bb13d476b23694433c54b036b729",
    "02-approval-required/PsiAudioOnce.exe": "f1ee6f38eba33e0a524ffc7e0fde5d3598559dbfa0cb210b83dac71f4fc018f3",
    "02-approval-required/PsiAudioStress.exe": "a3290ab20bf73291c2cca4f67e9cc7f9fc7217f43d9e159f8dccbd8c0489020a",
}
CYCLE = [
    "before_load_lookup=-1", "ABOUT_TO_LOAD", "load=0", "unopened_guard=-8",
    "device_open=0", "version_0_1_0=1", "capability_bytes=0",
    "incompatible_version=-5", "channel_open=0", "control_0=20563",
    "unknown_control=-5", "second_channel_open=0", "second_channel_control=20563",
    "closed_guard=-8", "ABOUT_TO_UNLOAD", "unload=0", "after_unload_lookup=-1",
]
FAULTS = {
    "panic_or_reset": r"\b(?:M?KERN-(?:EXEC|ISA|FAULT|NO-SESSION)|(?:kernel )?panic)\s*[:= ]\s*-?\d+|RSRR software-reset requested",
    "cpu_exception": r"prefetch (?:abort|error)|data abort|undefined instruction|stack underflow",
    "memory_fault": r"(?:MMU|translation|permission|alignment) fault|STUCK in fault loop",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_input(path, expected):
    if sha(path.read_bytes()) != expected:
        raise ValueError(f"Unexpected SHA-256 for {path}")


def check_emulator(path):
    head = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
    if head != REVISION:
        raise ValueError(f"Expected PsionEmulators {REVISION}, found {head}")
    subprocess.run(["git", "-C", str(path), "diff", "--quiet", "HEAD"], check=True)


def make_card(emulator, output, entries):
    helper = Path(__file__).with_name("wp5_fat16.mjs").resolve()
    args = [f"{guest}={source}" for guest, source in entries.items()]
    subprocess.run(["node", "--experimental-strip-types", str(helper), str(emulator),
                    str(output), *args], env={**os.environ, "TZ": "UTC"},
                   check=True, timeout=30)


def chrome_digest(path):
    header = b"P5\n640 480\n255\n"
    ppm = path.read_bytes()
    if not ppm.startswith(header) or len(ppm) != len(header) + 640 * 480:
        raise ValueError("Unexpected screenshot encoding")
    pixels = memoryview(ppm)[len(header):]
    return sha(b"".join(pixels[row * 640 + 570:(row + 1) * 640] for row in range(355)))


def boot(args):
    emulator, output = args.emulator.resolve(), args.out.resolve()
    loader, image = args.bootloader.resolve(), args.os_image.resolve()
    check_emulator(emulator)
    check_input(loader, BOOTLOADER)
    check_input(image, IMAGES[args.build])
    output.mkdir(parents=True, mode=0o700)
    env = {key: value for key, value in os.environ.items() if not key.startswith("PSION_")}
    env.update(LC_ALL="C", TZ="UTC", PSION_RTC_SEED="2d3f0b00", PSION_S7_FAST_OSCR="1")
    if args.no_recpatch:
        env["PSION_NB_NO_RECPATCH"] = "1"
    if args.real_timer:
        del env["PSION_S7_FAST_OSCR"]
        env["PSION_S7_REAL_OSCR"] = "1"
    target = float(args.seconds or (90 if args.mode == "raw" else 180))
    cmd = [str(emulator / "harness/run"), str(loader), "--device", "netbook",
           "--boot-seconds", "3", "--pc-sample-hz", "64", "--min-variance", "5000",
           "--summary-json", "boot.json", "--screenshot", "screen.pgm"]
    if args.mode == "empty":
        cmd += ["--skip-card"]
    else:
        card = output / "card.img"
        if args.mode == "fat":
            (output / "marker.txt").write_bytes(MARKER)
            make_card(emulator, card, {"OS.IMG": image, "WP5.TXT": output / "marker.txt"})
            env.update(PSION_NB_NATIVE_CF="1", PSION_NB_NATIVE_CF_NO_HANDOFF="1")
        else:
            card.write_bytes(image.read_bytes())
            env["PSION_NB_SYNTHETIC_CF"] = "1"
        cmd += ["--card-path", str(card), "--post-attach-seconds", str(target)]
    status = None
    with (output / "run.log").open("xb") as log:
        try:
            status = subprocess.run(cmd, cwd=output, env=env, stdout=log,
                                    stderr=subprocess.STDOUT, timeout=args.timeout).returncode
        except subprocess.TimeoutExpired:
            pass
    check_input(loader, BOOTLOADER)
    check_input(image, IMAGES[args.build])
    log = (output / "run.log").read_text(errors="replace")
    matches = {key: sum(bool(re.search(pattern, line, re.I)) for line in log.splitlines())
               for key, pattern in FAULTS.items()}
    counters = re.search(r"^CF_STATS:.*?ata_cmds=(\d+) sector_drains=(\d+)", log, re.M)
    ata, drains = map(int, counters.groups()) if counters else (None, None)
    data = json.loads((output / "boot.json").read_text()) if (output / "boot.json").exists() else {}
    screenshot = output / "screen.pgm"
    chrome = chrome_digest(screenshot) if screenshot.exists() else None
    errors = []
    if status is None:
        errors.append("wall-timeout")
    elif status:
        errors.append(f"harness-exit-{status}")
    errors.extend(key for key, count in matches.items() if count)
    if data.get("traps", 0):
        errors.append("harness-traps")
    wanted = 3 if args.mode == "empty" else 3 + target
    if data.get("sim_seconds", 0) < wanted - 0.1:
        errors.append("early-stop")
    desktop = chrome == DESKTOP_CHROME
    if args.mode == "empty":
        if desktop:
            errors.append("unexpected-desktop-without-card")
    else:
        if "attachCard() returned true" not in log:
            errors.append("card-attach-failed")
        if not desktop:
            errors.append("desktop-not-recognized")
        if data.get("unique_pcs", 0) < 8:
            errors.append("insufficient-pc-progress")
        if args.mode == "fat" and (drains or 0) < image.stat().st_size // 1024:
            errors.append("insufficient-boot-sector-reads")
    report = {
        "build": args.build, "mode": args.mode, "emulator_revision": REVISION,
        "reference_hashes_unchanged": True, "os_sha256": IMAGES[args.build],
        "bootloader_sha256": BOOTLOADER, "no_recpatch": args.no_recpatch,
        "real_timer": args.real_timer, "harness_exit": status, "harness_pass": data.get("pass"),
        "desktop": desktop, "desktop_crop_sha256": chrome, "fault_counts": matches,
        "ata_commands": ata, "sector_drains": drains,
        **{key: data.get(key) for key in ("sim_seconds", "variance", "unique_pcs", "traps")},
        "kernel_exclusivity_patched": "exclusivity bypass" in log,
        "audio_in_memory_patches": "Patched open+constructor" in log,
        "pass": not errors, "failures": errors,
    }
    result = json.dumps(report, indent=2) + "\n"
    (output / "result.json").write_text(result)
    print(result, end="")
    return 0 if report["pass"] else 1


def verify_log(path, build, phase):
    lines = path.read_text(encoding="ascii").splitlines()
    count = PHASES[phase]
    if not lines or lines[0] != f"requested_cycles={count}" or lines[-1] != "result=0":
        raise ValueError("Wrong phase or missing successful final result")
    required = ("machine_info=0", f"rom_version=1.5.{build}",
                "ekern_read=0", "euser_read=0", f"matched_rom_build={build}")
    if any(lines.count(line) != 1 for line in required):
        raise ValueError("Missing or repeated ROM fingerprint fields")
    if not any(line.startswith("machine_name=") and "netbook" in line.casefold() for line in lines):
        raise ValueError("Missing netBook machine name")
    if not any(re.fullmatch(r"display_pixels=\d+,\d+", line) for line in lines):
        raise ValueError("Missing display observation")
    profiles = Path(__file__).resolve().parents[1] / "m1" / "rom_profiles.h"
    profile = re.search(
        rf'\{{ {build}, (\d+), "([a-f0-9]{{64}})", (\d+), "([a-f0-9]{{64}})" \}}',
        profiles.read_text(),
    )
    if profile is None:
        raise ValueError("Missing pinned core-file profile")
    for key, size, digest in zip(("ekern", "euser"), profile.groups()[::2], profile.groups()[1::2]):
        if lines.count(f"{key}_bytes={size}") != 1 or lines.count(f"{key}_sha256={digest}") != 1:
            raise ValueError(f"{key} fingerprints differ from the pinned profile")
    if any(line.startswith(("ROM_REJECTED", "LDD_REJECTED", "ONCE_PASS_REQUIRED")) for line in lines):
        raise ValueError("Guest recorded a rejection")
    starts = [i for i, line in enumerate(lines) if line.startswith("cycle=")]
    if [lines[i] for i in starts] != [f"cycle={n}" for n in range(1, count + 1)]:
        raise ValueError("Missing, duplicate or reordered cycles")
    if count and not {"ldd_read=0", "ldd_bytes=1772", "LDD_HASH_MATCH"}.issubset(lines[:starts[0]]):
        raise ValueError("Missing verified LDD hash")
    for start, end in zip(starts, starts[1:] + [len(lines) - 1]):
        block = lines[start + 1:end]
        if (block[:len(CYCLE)] != CYCLE or len(block) != len(CYCLE) + 2
                or block[-2] != "memory_info=0"
                or not re.fullmatch(r"free_ram_bytes=\d+", block[-1])):
            raise ValueError(f"Incomplete or unexpected diagnostic checks in {lines[start]}")
    if lines.count("ABOUT_TO_LOAD") != count or lines.count("ABOUT_TO_UNLOAD") != count:
        raise ValueError("Unexpected driver lifecycle marker")


def stage(args):
    if args.phase != "fingerprint":
        if args.prior_log is None:
            raise ValueError("Supply the preceding phase's retrieved guest log")
        previous = "fingerprint" if args.phase == "once" else "once"
        verify_log(args.prior_log, args.build, previous)
    check_emulator(args.emulator)
    check_input(args.os_image, IMAGES[args.build])
    output = args.out.resolve()
    output.mkdir(parents=True, mode=0o700)
    names = {
        "fingerprint": ("01-fingerprint/PsiAudioProbe.exe",),
        "once": ("02-approval-required/PsiAudioDiag.ldd", "02-approval-required/PsiAudioOnce.exe"),
        "stress": ("02-approval-required/PsiAudioDiag.ldd", "02-approval-required/PsiAudioStress.exe"),
    }
    entries = {"OS.IMG": args.os_image.resolve()}
    with zipfile.ZipFile(args.package) as package:
        for name in names[args.phase]:
            member = package.getinfo(name)
            if member.file_size > 64 * 1024:
                raise ValueError(f"Unexpected package entry size: {name}")
            content = package.read(member)
            if sha(content) != ARTIFACTS[name]:
                raise ValueError(f"Unexpected package entry hash: {name}")
            extracted = output / member.filename.rsplit("/", 1)[-1]
            extracted.write_bytes(content)
            card_name = {
                "PsiAudioProbe.exe": "PROBE.EXE", "PsiAudioDiag.ldd": "DIAG.LDD",
                "PsiAudioOnce.exe": "ONCE.EXE", "PsiAudioStress.exe": "STRESS.EXE",
            }[extracted.name]
            entries["PSIAUDIO/" + card_name] = extracted
    if args.phase == "stress":
        (output / "once.log").write_bytes(args.prior_log.read_bytes())
        entries["PSIAUDIO/once.log"] = output / "once.log"
    make_card(args.emulator.resolve(), output / "card.img", entries)
    check_input(args.os_image, IMAGES[args.build])
    print("Staged disposable CF image. Guest copy, launch and log retrieval still required.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    for name in ("boot", "stage", "verify-log"):
        sub = modes.add_parser(name)
        sub.add_argument("--build", required=True, choices=IMAGES, type=int)
        if name != "verify-log":
            sub.add_argument("--emulator", required=True, type=Path)
            sub.add_argument("--os-image", required=True, type=Path)
            sub.add_argument("--out", required=True, type=Path)
        if name != "boot":
            sub.add_argument("--phase", required=True, choices=PHASES)
    smoke = modes.choices["boot"]
    smoke.add_argument("--bootloader", required=True, type=Path)
    smoke.add_argument("--mode", choices=("raw", "fat", "empty"), default="fat")
    smoke.add_argument("--timeout", type=int, default=120)
    smoke.add_argument("--seconds", type=int)
    smoke.add_argument("--no-recpatch", action="store_true")
    smoke.add_argument("--real-timer", action="store_true")
    modes.choices["stage"].add_argument("--package", required=True, type=Path)
    modes.choices["stage"].add_argument("--prior-log", type=Path)
    modes.choices["verify-log"].add_argument("log", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "boot":
            if args.timeout <= 0 or (args.seconds is not None and args.seconds < 1):
                parser.error("--timeout and --seconds must be positive")
            return boot(args)
        if args.action == "stage":
            return stage(args)
        verify_log(args.log, args.build, args.phase)
        print(f"Guest log passed for Build {args.build}, phase {args.phase}")
        return 0
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        print(f"WP5: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
