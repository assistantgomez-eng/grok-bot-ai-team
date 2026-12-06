#!/usr/bin/env python3
"""ledger_append.py - append-only event ledger writer with pre-write lint (stdlib only).

Row shape (tab separated, 5 columns):
    time <TAB> actor <TAB> "EVENT order[ eta HH:MM]" <TAB> ref <TAB> note

Rules enforced before anything is written:
  * no tab / newline / CR inside any field
  * ref and note must not be empty (use '-')
  * actor matches  ^[a-z][a-z0-9_-]*$
  * EVENT is an UPPERCASE word; eta is allowed only on START and must be HH:MM
  * the timestamp comes from the system clock (there is no flag to pass a time)
  * the write is a single locked O_APPEND write + fsync; history is never rewritten

Environment:
  LEDGER_FILE  default ledger path (else --file is required)
  LEDGER_TZ    IANA time zone for the timestamp (default UTC)

Examples:
  ledger_append.py --file data/events.tsv --actor planner --event START \
      --order EX-0001 --eta 09:30 --ref plan.md --note "draft plan"
  ledger_append.py --lint-file data/events.tsv        # read-only check
Exit codes: 0 ok, 2 rejected by lint, 4 clock/IO error.
"""
import argparse
import fcntl
import os
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

HEADER = "time\tactor\tevent\torder_id\tdetail"
ACTOR_RE = re.compile(r"[a-z][a-z0-9_-]*\Z")
EVENT_RE = re.compile(r"[A-Z][A-Z0-9_]*\Z")
ETA_RE = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d\Z")
ORDER_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")


class Reject(Exception):
    pass


def stamp():
    tz = ZoneInfo(os.environ.get("LEDGER_TZ", "UTC"))
    return datetime.now(tz).strftime("%Y-%m-%d %H:%M")


def build_row(actor, event, order, ref, note, eta=None, when=None):
    for name, val in (("actor", actor), ("event", event), ("order", order),
                      ("ref", ref), ("note", note)):
        if val is None or val == "":
            raise Reject(f"{name} is empty (use '-' for ref/note)")
        if any(c in val for c in "\t\n\r"):
            raise Reject(f"{name} contains tab or newline")
    if not ACTOR_RE.match(actor):
        raise Reject("actor must match [a-z][a-z0-9_-]*")
    if not EVENT_RE.match(event):
        raise Reject("event must be an UPPERCASE word")
    if not ORDER_RE.match(order):
        raise Reject("order id has invalid characters")
    head = f"{event} {order}"
    if eta is not None:
        if event != "START":
            raise Reject("eta is only allowed on START")
        if not ETA_RE.match(eta):
            raise Reject("eta must be HH:MM")
        head += f" eta {eta}"
    return "\t".join([when or stamp(), actor, head, ref, note])


def append_row(path, row):
    """Locked append. Refuses to write after a half-written last line."""
    with open(path, "a+b") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0, os.SEEK_END)
        size = f.tell()
        if size:
            f.seek(size - 1)
            if f.read(1) != b"\n":
                raise Reject("ledger ends with an unfinished line; inspect before appending")
        data = ""
        if size == 0:
            data += HEADER + "\n"
        data += row + "\n"
        f.write(data.encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())


def lint_file(path):
    bad = 0
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for n, line in enumerate(lines, 1):
        if n == 1:
            if line != HEADER:
                print(f"{n}: header differs from expected")
                bad += 1
            continue
        cols = line.split("\t")
        if len(cols) != 5:
            print(f"{n}: {len(cols)} columns (want 5)")
            bad += 1
    print(f"lint: {len(lines) - 1} data rows, {bad} problem(s)")
    return bad


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--file", default=os.environ.get("LEDGER_FILE"))
    p.add_argument("--actor")
    p.add_argument("--event")
    p.add_argument("--order")
    p.add_argument("--ref", default="-")
    p.add_argument("--note", default="-")
    p.add_argument("--eta")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--lint-file")
    a = p.parse_args(argv)
    try:
        if a.lint_file:
            return 0 if lint_file(a.lint_file) == 0 else 2
        if not a.file:
            raise Reject("--file or LEDGER_FILE is required")
        row = build_row(a.actor, a.event, a.order, a.ref, a.note, a.eta)
        if a.dry_run:
            print(row)
            return 0
        append_row(a.file, row)
        print("APPENDED", row)
        return 0
    except Reject as e:
        print("REJECTED:", e, file=sys.stderr)
        return 2
    except OSError as e:
        print("IO ERROR:", e, file=sys.stderr)
        return 4


if __name__ == "__main__":
    sys.exit(main())
