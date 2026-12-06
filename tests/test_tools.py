"""Smoke tests for tools/. Run: python3 tests/test_tools.py  (stdlib only, uses a temp dir)."""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "tools")
fails = 0


def run(*args, env=None):
    e = dict(os.environ, **(env or {}))
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, env=e)


def check(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name)
    fails += not cond


with tempfile.TemporaryDirectory() as d:
    led = os.path.join(d, "events.tsv")
    ap = os.path.join(T, "ledger_append.py")
    r = run(ap, "--file", led, "--actor", "a1", "--event", "START", "--order", "T-1", "--eta", "09:30", "--note", "x")
    check("append ok", r.returncode == 0)
    check("tab in note rejected", run(ap, "--file", led, "--actor", "a1", "--event", "DONE", "--order", "T-1", "--note", "a\tb").returncode == 2)
    check("eta on DONE rejected", run(ap, "--file", led, "--actor", "a1", "--event", "DONE", "--order", "T-1", "--eta", "09:30").returncode == 2)
    check("lowercase event rejected", run(ap, "--file", led, "--actor", "a1", "--event", "done", "--order", "T-1").returncode == 2)
    check("lint clean", run(ap, "--lint-file", led).returncode == 0)

    sl = os.path.join(T, "ledger_seal.py")
    check("seal", run(sl, "seal", led).returncode == 0)
    check("verify after seal", run(sl, "verify", led).returncode == 0)
    run(ap, "--file", led, "--actor", "a1", "--event", "NOTE", "--order", "T-1")
    check("verify after append still ok", run(sl, "verify", led).returncode == 0)
    txt = open(led).read().replace("START", "START", 1).replace("x", "y", 1)
    open(led, "w").write(txt)
    check("verify detects edit", run(sl, "verify", led).returncode == 1)

    ev = os.path.join(d, "evidence.txt")
    dg = os.path.join(T, "done_gate.py")
    led2 = os.path.join(d, "e2.tsv")
    check("done refused without evidence", run(dg, "claim", "--ledger", led2, "--actor", "a1", "--order", "T-2", "--evidence", ev).returncode == 2)
    check("refusal wrote nothing", not os.path.exists(led2))
    open(ev, "w").write("tests passed\n")
    check("done accepted with evidence", run(dg, "claim", "--ledger", led2, "--actor", "a1", "--order", "T-2", "--evidence", ev).returncode == 0)
    check("audit clean", run(dg, "audit", "--ledger", led2).returncode == 0)
    run(ap, "--file", led2, "--actor", "a1", "--event", "DONE", "--order", "T-3")
    check("audit flags bare DONE", run(dg, "audit", "--ledger", led2).returncode == 1)

    env = {"CLOCK_DIR": os.path.join(d, "clk")}
    sc = os.path.join(T, "step_clock.py")
    check("clock start", run(sc, "start", "S1", "--owner", "a1", "--eta", "5", env=env).stdout.startswith("CLOCK_STARTED"))
    r2 = run(sc, "start", "S1", "--owner", "a1", "--eta", "99", env=env)
    check("repeat start appends nothing", r2.stdout.startswith("CLOCK_EXISTS"))
    rows = open(os.path.join(d, "clk", "step_clock.tsv")).read().splitlines()
    check("one data row", len(rows) == 2)
    check("no late steps", run(sc, "alerts", env=env).returncode == 0)
    check("clock done", run(sc, "done", "S1", env=env).returncode == 0)

    pins = os.path.join(d, "pins.tsv")
    core = os.path.join(d, "core.py")
    open(core, "w").write("print(1)\n")
    open(pins, "w").write("path\tsha256\ncore.py\t0\n")
    ic = os.path.join(T, "integrity_check.py")
    check("pin update", run(ic, "--pins", pins, "--root", d, "--update").returncode == 0)
    check("integrity green", run(ic, "--pins", pins, "--root", d).returncode == 0)
    open(core, "w").write("print(2)\n")
    check("integrity red on change", run(ic, "--pins", pins, "--root", d).returncode == 2)

    rc = os.path.join(T, "runcard_check.py")
    check("template passes runcard_check", run(rc, os.path.join(ROOT, "templates", "RUNCARD_TEMPLATE.md")).returncode == 0)
    open(os.path.join(d, "bad.md"), "w").write("# nothing\n")
    check("bad card fails", run(rc, os.path.join(d, "bad.md")).returncode == 1)
    check("example ledger lints", run(ap, "--lint-file", os.path.join(ROOT, "examples", "events.example.tsv")).returncode == 0)

print("failures:", fails)
sys.exit(1 if fails else 0)
