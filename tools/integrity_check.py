#!/usr/bin/env python3
"""integrity_check.py - sha-pin patrol for core tools and tracked directories (stdlib only).

  integrity_check.py --pins pins.tsv                # check
  integrity_check.py --pins pins.tsv --update       # (re)write pins from current files
  integrity_check.py --pins pins.tsv --json --ticket-dir tickets/

pins.tsv: header `path<TAB>sha256`, one core file per row (relative paths are
resolved against --root, default current directory). Extra checks:
  --must-dir DIR   (repeatable) a directory that must exist and not be empty.

Read-only apart from the optional ticket file. Never messages anyone.
Exit codes: 0 GREEN, 2 RED (missing file / pin mismatch / missing dir), 3 usage.
Last stdout line: INTEGRITY status=GREEN|RED missing=N pin_fail=N dirs=N
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_pins(pins):
    out = []
    lines = Path(pins).read_text(encoding="utf-8").splitlines()
    for line in lines[1:]:
        if line.strip() and not line.startswith("#"):
            path, digest = line.split("\t")[:2]
            out.append((path, digest))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pins", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--must-dir", action="append", default=[])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ticket-dir")
    a = ap.parse_args(argv)
    root = Path(a.root)

    if a.update:
        pins = read_pins(a.pins)
        lines = ["path\tsha256"]
        for path, _ in pins:
            lines.append(f"{path}\t{sha256(root / path)}")
        Path(a.pins).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"PINS_UPDATED {len(pins)}")
        return 0

    missing, pin_fail, dirs_bad = [], [], []
    for path, digest in read_pins(a.pins):
        f = root / path
        if not f.is_file():
            missing.append(path)
        elif sha256(f) != digest:
            pin_fail.append(path)
    for d in a.must_dir:
        dp = root / d
        if not dp.is_dir() or not any(dp.iterdir()):
            dirs_bad.append(d)

    red = bool(missing or pin_fail or dirs_bad)
    report = {"status": "RED" if red else "GREEN", "missing": missing,
              "pin_fail": pin_fail, "dirs_bad": dirs_bad}
    if a.json:
        print(json.dumps(report))
    if red and a.ticket_dir:
        td = Path(a.ticket_dir)
        td.mkdir(parents=True, exist_ok=True)
        name = datetime.now(timezone.utc).strftime("ticket_%Y%m%dT%H%M%SZ.json")
        (td / name).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"INTEGRITY status={report['status']} missing={len(missing)} "
          f"pin_fail={len(pin_fail)} dirs={len(dirs_bad)}")
    return 2 if red else 0


if __name__ == "__main__":
    sys.exit(main())
