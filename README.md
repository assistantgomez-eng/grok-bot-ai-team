# grok-bot-ai-team

This repository publishes Python tools used to record work and check completion claims for a team of AI agents that run on Grok Bot. One lead agent coordinates the others. Each step is logged, and a DONE entry is recorded only when an evidence file is present, so the operator can review what actually finished after an overnight run. The tools were distilled from that practice and rewritten for general use, with a role-card template and a fictional event log so other builders can try the same checks. The examples use fictional data labeled EXAMPLE. Private team records are excluded.

As of 2026-12-06, the team's events ledger held 10,829 rows, with activity on 36 dates from 2026-10-27 through 2026-12-06.

## Architecture

~~~mermaid
flowchart TD
  Lead["Lead agent"] -->|assigns work| Roles["Role agents"]
  Roles -->|record events| Ledger["Append-only events ledger"]
  Roles -->|start and finish steps| Clock["Step clock"]
  Roles -->|claim completion| Gate["Evidence check before DONE"]
~~~

## Roles

One lead agent coordinates the team. A role card, or runcard, separates the role's core rules, its working procedure, and its reference material.

## The append-only ledger

Record each event as a new row and lint the row format. Keep the earlier rows so a reviewer can follow the history. The step clock records starts, completions, and deadlines. Starting the same step again leaves its original deadline in place.

## Verification before DONE

A DONE entry requires an evidence file. Record its sha12, a short digest, so a reviewer can compare the file being reviewed with the one used at completion. The integrity check separately compares core tools with their pinned hashes, reports RED or GREEN, and records a ticket when it finds a mismatch.

## Borrowed practices

Each tool applies an existing practice from another field to running AI agents. The agents also research such fields, and the findings feed into the team's rules.

| Tool | Practice it borrows |
| --- | --- |
| ledger_append, ledger_seal | Bookkeeping and audit logs: add new entries, never erase old ones, and seal the state for later review. |
| done_gate | Quality inspection: work counts as finished only after a check with evidence. |
| integrity_check | Configuration management: compare core files with a known-good version. |
| step_clock | Lean production's andon: make a late or stopped step visible right away. |
| runcard_check | Standard work and aviation checklists: each role follows a fixed written procedure. |

## Tools

The six tools use the Python standard library. The test script contains working calls. Use it to see the accepted arguments.

| Tool | When to use it |
| --- | --- |
| ledger_append | Append a new event row in the checked format. |
| ledger_seal | Seal a ledger when you need a record of its state. |
| step_clock | Record a step's start, deadline, or completion. |
| integrity_check | Compare a core tool with its pinned hash. |
| done_gate | Check for evidence before recording DONE. |
| runcard_check | Check a role card against the expected structure. |

## Quick start

From the repository root, run:

~~~sh
python3 tests/test_tools.py
~~~

The team's recorded run passed all 25 checks. The repository also includes one role-card template and one fictional events file.

A short example, using fictional names. From the repository root:

~~~sh
python3 tools/ledger_append.py --file data/events.tsv --actor planner --event START \
    --order EX-0001 --eta 09:30 --ref plan.md --note "draft plan"
CLOCK_DIR=data python3 tools/step_clock.py start EX-0001 --owner planner --eta 30
printf 'checks passed\n' > evidence.txt
python3 tools/done_gate.py claim --ledger data/events.tsv --actor planner \
    --order EX-0001 --evidence evidence.txt
CLOCK_DIR=data python3 tools/step_clock.py done EX-0001
~~~

## License

MIT.

## 日本語

Grok Botを中心に動くAIチームから、記録と検品に使っている道具を、一般向けに書き直しました。完了を記録する前に証拠ファイルを確認し、同じ工程を再開しても期限は延ばしません。最初はテストを実行し、架空のイベント例と役割カードのひな形を見てください。
