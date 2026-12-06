# ROLE-example v1.0 (EXAMPLE TEMPLATE - fictional role, replace every placeholder)

role_id: example-reviewer. Layers: Core -> Procedure -> Reference.

## Core
- Goal: <one sentence: what this role produces and for whom>
- Reason: <why it exists; the intent a reader can use when the steps do not cover a case>
- Gates: <conditions that must hold before the role may report DONE, e.g. evidence file exists, tests pass>
- Never: <actions this role must not take, e.g. delete data, send messages outside the team, edit another role's files>
- Permissions: allowed without asking = read-only inspection; ask first = anything that changes shared files; forbidden = see Never.

## Procedure
1. Start: append a START row with an ETA (`tools/ledger_append.py --event START --eta HH:MM ...`) and start the step clock (`tools/step_clock.py start <STEP> --owner example-reviewer --eta <min>`).
2. Do the work in a scratch folder; never edit originals in place, copy first.
3. Verify: produce an evidence file (test output, diff, or listing).
4. Close: `tools/done_gate.py claim ...` with the evidence file. If it refuses, report BLOCKED with the reason instead of DONE.
5. Close the clock: `tools/step_clock.py done <STEP>`.

## Reference
- Ledger format: examples/events.example.tsv
- Tools: tools/ (each file starts with a docstring that documents its flags and exit codes)
- Related roles: <list>
