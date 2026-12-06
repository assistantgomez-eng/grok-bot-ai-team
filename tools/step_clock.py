#!/usr/bin/env python3
"""step_clock.py - append-only per-step clock with deadlines (stdlib only).

  step_clock.py start  STEP --owner NAME --eta MINUTES
  step_clock.py done   STEP
  step_clock.py alerts            # prints STEP_LATE lines, exit 1 if any

Design points carried over from a multi-agent setup:
  * a repeated `start` returns the existing row and appends nothing, so a retry
    can never push a deadline further out;
  * every state change is a new row (latest row per step wins); nothing is edited;
  * rows are written under a file lock and fsynced;
  * timestamps always carry a UTC offset.

Environment: CLOCK_DIR (default ./data) holds step_clock.tsv.
"""
import argparse
import fcntl
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

FIELDS = ["step", "owner", "started_at", "eta_min", "deadline", "done_at", "state"]
OWNER_RE = re.compile(r"[a-z][a-z0-9_-]*\Z")
STEP_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")


def now():
    return datetime.now(timezone.utc).astimezone()


def iso(t):
    return t.isoformat(timespec="seconds")


def path():
    d = Path(os.environ.get("CLOCK_DIR", "data"))
    d.mkdir(parents=True, exist_ok=True)
    return d / "step_clock.tsv"


def load(p):
    rows = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines()[1:]:
            r = dict(zip(FIELDS, line.split("\t")))
            rows[r["step"]] = r
    return rows


def append(p, row):
    new = not p.exists() or p.stat().st_size == 0
    with open(p, "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        if new:
            f.write("\t".join(FIELDS) + "\n")
        f.write("\t".join(row[k] for k in FIELDS) + "\n")
        f.flush()
        os.fsync(f.fileno())


def cmd_start(a):
    if not STEP_RE.match(a.step) or not OWNER_RE.match(a.owner) or a.eta < 1:
        print("bad step/owner/eta", file=sys.stderr)
        return 2
    p = path()
    cur = load(p).get(a.step)
    if cur and cur["state"] in ("RUNNING", "DONE"):
        print("CLOCK_EXISTS", a.step, cur["started_at"], cur["deadline"])
        return 0
    t = now()
    row = dict(step=a.step, owner=a.owner, started_at=iso(t), eta_min=str(a.eta),
               deadline=iso(t + timedelta(minutes=a.eta)), done_at="-", state="RUNNING")
    append(p, row)
    print("CLOCK_STARTED", a.step, row["deadline"])
    return 0


def cmd_done(a):
    p = path()
    cur = load(p).get(a.step)
    if not cur:
        print("unknown step", file=sys.stderr)
        return 2
    if cur["state"] == "DONE":
        print("CLOCK_ALREADY_DONE", a.step)
        return 0
    cur = dict(cur, done_at=iso(now()), state="DONE")
    append(p, cur)
    print("CLOCK_DONE", a.step)
    return 0


def cmd_alerts(_a):
    late = []
    t = now()
    for r in load(path()).values():
        if r["state"] == "RUNNING" and t > datetime.fromisoformat(r["deadline"]):
            late.append(f"STEP_LATE step={r['step']} owner={r['owner']} deadline={r['deadline']}")
    print("\n".join(late) if late else "NO_LATE_STEPS")
    return 1 if late else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start"); s.add_argument("step"); s.add_argument("--owner", required=True)
    s.add_argument("--eta", type=int, required=True); s.set_defaults(fn=cmd_start)
    d = sub.add_parser("done"); d.add_argument("step"); d.set_defaults(fn=cmd_done)
    l = sub.add_parser("alerts"); l.set_defaults(fn=cmd_alerts)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
