#!/usr/bin/env python3
"""done_gate.py - "verification before done": a DONE row needs evidence (stdlib only).

  done_gate.py claim --ledger L --actor A --order ID --evidence FILE [--evidence FILE ...] [--note TEXT]
      Appends `DONE ID` only if every evidence file exists and is non-empty. The
      first 12 hex chars of each file's sha256 are written into the note, so the
      claim can be re-checked later. On failure appends nothing (exit 2), or a
      BLOCKED row with --block-on-fail.
  done_gate.py audit --ledger L
      Lists DONE rows whose note carries no `sha12=` evidence marker (exit 1 if any).

The ledger format is the one written by ledger_append.py.
"""
import argparse
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger_append as la  # noqa: E402


def sha12(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def claim(a):
    marks, problems = [], []
    for ev in a.evidence:
        if not os.path.isfile(ev) or os.path.getsize(ev) == 0:
            problems.append(f"{ev}: missing or empty")
        else:
            marks.append(f"{os.path.basename(ev)}:sha12={sha12(ev)}")
    try:
        if problems:
            if a.block_on_fail:
                la.append_row(a.ledger, la.build_row(a.actor, "BLOCKED", a.order, "-",
                                                      "no evidence: " + "; ".join(problems)))
            print("NOT_DONE", "; ".join(problems), file=sys.stderr)
            return 2
        note = (a.note + " | " if a.note else "") + ", ".join(marks)
        row = la.build_row(a.actor, "DONE", a.order, a.evidence[0], note)
        la.append_row(a.ledger, row)
        print("DONE_RECORDED", a.order, ", ".join(marks))
        return 0
    except la.Reject as e:
        print("REJECTED:", e, file=sys.stderr)
        return 2


def audit(a):
    bad = []
    with open(a.ledger, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            cols = line.rstrip("\n").split("\t")
            if n > 1 and len(cols) == 5 and cols[2].startswith("DONE ") \
                    and not re.search(r"sha12=[0-9a-f]{12}", cols[4]):
                bad.append((n, cols[2]))
    for n, head in bad:
        print(f"line {n}: {head} has no evidence marker")
    print(f"audit: {len(bad)} DONE row(s) without evidence")
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("claim")
    c.add_argument("--ledger", required=True)
    c.add_argument("--actor", required=True)
    c.add_argument("--order", required=True)
    c.add_argument("--evidence", action="append", required=True)
    c.add_argument("--note", default="")
    c.add_argument("--block-on-fail", action="store_true")
    c.set_defaults(fn=claim)
    u = sub.add_parser("audit")
    u.add_argument("--ledger", required=True)
    u.set_defaults(fn=audit)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
