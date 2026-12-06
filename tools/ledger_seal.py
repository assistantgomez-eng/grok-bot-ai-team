#!/usr/bin/env python3
"""ledger_seal.py - prove that an append-only file only ever grew (stdlib only).

  ledger_seal.py seal   FILE    # record byte length + sha256 of current content
  ledger_seal.py verify FILE    # exit 0 if the sealed prefix is byte-identical

The seal is stored next to the file as FILE.seal (one JSON object per line, so
seals are themselves append-only). `verify` re-hashes only the sealed prefix:
appended rows after the seal are fine; edited, deleted or reordered earlier
rows are reported. Run `seal` after every trusted checkpoint (e.g. nightly).
Exit codes: 0 ok, 1 tampered/shrunk, 2 usage or missing seal.
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone


def sha_prefix(path, n):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        left = n
        while left:
            chunk = f.read(min(1 << 20, left))
            if not chunk:
                break
            h.update(chunk)
            left -= len(chunk)
    return h.hexdigest()


def seal(path):
    n = os.path.getsize(path)
    rec = {"sealed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "bytes": n, "sha256": sha_prefix(path, n)}
    with open(path + ".seal", "a") as f:
        f.write(json.dumps(rec) + "\n")
    print("SEALED", n, "bytes", rec["sha256"][:12])
    return 0


def verify(path):
    sp = path + ".seal"
    if not os.path.exists(sp):
        print("no seal file", file=sys.stderr)
        return 2
    size = os.path.getsize(path)
    bad = 0
    with open(sp) as f:
        seals = [json.loads(x) for x in f if x.strip()]
    for s in seals:
        if size < s["bytes"]:
            print(f"SHRUNK: file is {size} bytes, seal {s['sealed_at']} covered {s['bytes']}")
            bad += 1
        elif sha_prefix(path, s["bytes"]) != s["sha256"]:
            print(f"MODIFIED: first {s['bytes']} bytes differ from seal {s['sealed_at']}")
            bad += 1
    if bad == 0:
        print(f"OK: {len(seals)} seal(s) verified, {size} bytes now")
    return 1 if bad else 0


def main(argv):
    if len(argv) != 3 or argv[1] not in ("seal", "verify"):
        print(__doc__)
        return 2
    return {"seal": seal, "verify": verify}[argv[1]](argv[2])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
