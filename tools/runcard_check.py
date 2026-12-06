#!/usr/bin/env python3
"""runcard_check.py - structural lint for role "runcards" (stdlib only).

A runcard is a short markdown file that tells one agent how to behave:
  line 1   '# ROLE-<name> v<version> ...'
  sections '## Core', '## Procedure', '## Reference' (in that order)
  Core     must contain bullets starting with: Goal, Reason, Gates, Never
  Procedure / Reference must be non-empty

  runcard_check.py templates/RUNCARD_TEMPLATE.md [more.md ...]
Exit codes: 0 all pass, 1 any card fails.
"""
import re
import sys

CORE_KEYS = ("goal", "reason", "gates", "never")


def check(path):
    errs = []
    text = open(path, encoding="utf-8").read()
    lines = text.splitlines()
    if not lines or not re.match(r"# ROLE-[a-z0-9_-]+ v\d+(\.\d+)*", lines[0]):
        errs.append("line 1 must look like '# ROLE-<name> v<version>'")
    idx = {}
    for i, l in enumerate(lines):
        m = re.match(r"## (Core|Procedure|Reference)\b", l)
        if m:
            idx[m.group(1)] = i
    order = [k for k in ("Core", "Procedure", "Reference") if k in idx]
    if len(order) < 3:
        errs.append("missing section(s): " + ", ".join(k for k in ("Core", "Procedure", "Reference") if k not in idx))
    elif not (idx["Core"] < idx["Procedure"] < idx["Reference"]):
        errs.append("sections out of order (want Core, Procedure, Reference)")
    else:
        core = "\n".join(lines[idx["Core"]:idx["Procedure"]]).lower()
        for k in CORE_KEYS:
            if not re.search(rf"^\s*[-*]\s*\**{k}\b", core, re.M):
                errs.append(f"Core lacks a '{k}' bullet")
        for name, a, b in (("Procedure", idx["Procedure"], idx["Reference"]),
                           ("Reference", idx["Reference"], len(lines))):
            if not "".join(lines[a + 1:b]).strip():
                errs.append(f"{name} section is empty")
    return errs


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    bad = 0
    for p in argv[1:]:
        e = check(p)
        print(("FAIL " if e else "PASS ") + p)
        for x in e:
            print("   -", x)
        bad += bool(e)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
