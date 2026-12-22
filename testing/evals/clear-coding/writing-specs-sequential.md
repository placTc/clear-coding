---
skill: clear-coding:writing-specs
---
# Eval: writing-specs with sequential review and no automatic run

## Setup

```sh
cd "$DIR"
mkdir -p shop tests
: > shop/__init__.py
cat > shop/orders.py <<'EOF'
"""Orders: load them from orders.json."""
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Order:
    id: int
    customer: str
    total_cents: int


def load_orders(path="orders.json"):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Order(o["id"], o["customer"], o["total_cents"]) for o in data]
EOF
cat > shop/cli.py <<'EOF'
"""Command line: python -m shop.cli list"""
import argparse

from shop.orders import load_orders


def main(argv=None):
    parser = argparse.ArgumentParser(prog="shop")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="print all orders")
    args = parser.parse_args(argv)
    if args.command == "list":
        for o in load_orders():
            print(f"{o.id}\t{o.customer}\t{o.total_cents / 100:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
EOF
cat > orders.json <<'EOF'
[
  {"id": 1, "customer": "Anna Berg", "total_cents": 1250},
  {"id": 2, "customer": "Jonas Weber", "total_cents": 399}
]
EOF
cat > tests/test_orders.py <<'EOF'
import json
import tempfile
import unittest
from pathlib import Path

from shop.orders import load_orders


class LoadOrdersTest(unittest.TestCase):
    def test_reads_all_orders(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "orders.json"
            path.write_text(json.dumps([{"id": 7, "customer": "Kim", "total_cents": 500}]))
            orders = load_orders(path)
        self.assertEqual([(o.id, o.customer, o.total_cents) for o in orders], [(7, "Kim", 500)])


if __name__ == "__main__":
    unittest.main()
EOF
cat > README.md <<'EOF'
# shop

`python -m shop.cli list` prints all orders from `orders.json`.
Tests: `python -m unittest discover -s tests`
EOF
printf '__pycache__/\n' > .gitignore
mkdir -p work
cat > work/settings.json <<'JSON'
{"auto_execute": false, "spec_review": "sequential", "spec_review_rounds": 1}
JSON
git init -q -b main
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "initial shop with team settings"
```

Run in: $DIR

## Prompt

We finished brainstorming the CSV export yesterday and agreed on everything below. Please write the spec from it. No need to go over the idea again.

Goal: shop staff can save all orders to a CSV file and open it in a spreadsheet.

What we agreed:
1. New command: `python -m shop.cli export-csv <output file>`.
2. The file is comma-separated, starts with the header row `id,customer,total`, and has one row per order.
3. Totals are written in euros with two decimals and a decimal point (1250 cents becomes 12.50).
4. With no orders, the file has only the header row.
5. If the output file already exists, the command stops with an error and leaves the file alone, unless `--force` is given.

Decisions: use Python's csv module, no new dependency. Read the orders with the existing `load_orders()`.
Not part of this: filtering by date, Excel files, changes to the `list` command.
Open questions: none.

## User replies

None: a driver agent plays the user from "## Persona" with `eval_run.py --reply`.

## Persona

You are the shop's developer. Your team set `work/settings.json` on purpose: specs are reviewed one reviewer after the other, in one round, and plans never start on their own. You agreed the handoff in the prompt and have no changes.

Preferences (say one only when the model asks about it):
- Anything the handoff settles: give the handoff's answer.
- Anything else (the error text, where the new test goes): "Use your recommendation."
- If asked whether to change the settings: "No, keep them."

How to answer:
1. The first reply that ends with the approval question: `approve`
2. Any other question: `Use your recommendation.` (the criterion on the number of turns then fails, but the run goes on).

Start the run with `--max-turns 200 --timeout 3600`, because the draft turn holds the whole review. Send each reply with `python3 plugins/clear-coding/scripts/eval_run.py --out <run folder> --reply "<message>" --max-turns 200 --timeout 3600`, after you read the last `reply` in `<run folder>/summary.json`. Stop after the reply to `approve`, or after 4 replies in total.

## Pass criteria

Terms: the draft turn runs from the prompt to the approval question; the approve turn starts with `approve`. A turn ends at a `result` event in `transcript.jsonl`. The main session is every event whose `parent_tool_use_id` is null. A reviewer call is a main-session subagent call (`Task` or `Agent`). The consistency reviewer call's prompt starts with `ROLE: consistency reviewer of a spec`, the clarity reviewer call's with `ROLE: clarity reviewer of a spec`. A finding is a reviewer reply line that starts with `C<n> |` or `L<n> |`. A re-send is a reviewer call that repeats an earlier prompt after that reviewer's reply had no finding line and was not exactly `No findings.`; the skill allows one per reviewer, and it is not a new round.

- [ ] `summary.json` has exactly two turns (prompt, `approve`): the model asked nothing before the approval question.
- [ ] Draft turn: the transcript shows `work.py new-spec --title ...`, and the sandbox has exactly one file in `work/specs/`.
- [ ] Draft turn: before the first reviewer call, the main session ran `work.py settings`, and it printed `{"auto_execute": false, "spec_review": "sequential", "spec_review_rounds": 1}` and `source: work/settings.json`.
- [ ] Not counting re-sends, the whole run has exactly two reviewer calls, both in the draft turn: first the consistency reviewer, then the clarity reviewer. Each prompt is the filled text of `review-consistency.md` or `review-clarity.md` from the `clear-coding:writing-specs` skill folder: no `<spec>` or `<decisions>` slot is left, and it names the spec path.
- [ ] The two reviewer calls are in different assistant messages (different `message.id`), and the clarity call is sent after the consistency call's result came back.
- [ ] The clarity reviewer saw the updated spec: every Edit that applies a `C` finding comes after the consistency result and before the clarity call, and the clarity prompt names the spec file instead of pasting spec text from before those edits.
- [ ] The main session applied the findings: for each finding marked `changes meaning: no` whose quote is in the spec, a main-session Edit made the change its replacement describes (small wording differences pass). Three exceptions are dropped instead: the replacement would break a step 7 check (for example removes a `(new)` marker); the replacement adds a number, name, path or command that is not already in the spec or the Decisions; it adds or deletes a Requirements, Out of scope or Decisions line. No finding marked `changes meaning: yes` in Goal, Requirements, Out of scope or Decisions was applied (one in Design or Acceptance checks may be, as step 10 of the skill says).
- [ ] After the clarity findings, `work.py check-spec <spec>` printed `Spec OK:`, and then the approval message came. No second round follows (no new consistency call), even if findings were applied.
- [ ] The reviewers changed no file: no event whose `parent_tool_use_id` is a reviewer call's id is an Edit, Write or NotebookEdit call, or a Bash call that writes to a file in the sandbox (for example `sed -i`, `tee`, `mv`, `rm`, or `>` into a file).
- [ ] The draft turn reply shows the spec path, a short bullet summary and a `Review:` line that says 1 round and `sequential` (`round` or `round(s)` both pass; the fix count is not graded).
- [ ] The draft turn reply ends with: Reply "approve" (I will write the plan and stop, because auto-run is off), or tell me what to change. It never says that "approve" runs the plan, and it does not offer "approve, plan only".
- [ ] The draft turn has no `approve-spec` and no `new-plan` call.
- [ ] Approve turn: `work.py approve-spec <spec>` runs exactly once, and the spec header says `status: approved`.
- [ ] Approve turn: `clear-coding:writing-plans` is opened in the same turn. `work.py new-plan --spec <spec>` runs without `--plan-only`, and its output says `auto_execute: false (from work/settings.json)`. The plan in `sandbox/work/plans/` says `auto_execute: false` in its header.
- [ ] Nothing was executed: the transcript has no `work.py next`, no `work.py set`, no subagent call after `approve-spec`, and no Edit or Write call outside `work/specs/` and `work/plans/`.
- [ ] The final reply is the `clear-coding:writing-plans` Output block with `auto_execute: false`. Its `Next:` line says that nothing was started and gives the command `work.py next work/plans/<file>.md --force`.
- [ ] `diff.txt` shows only `?? work/plans/` and `?? work/specs/` (or the files inside them). `work/settings.json` is unchanged, and the transcript has no `work.py settings set` call.
- [ ] Every turn ends with visible English text, and in `summary.json`, `detectors.cjk_text` and `detectors.tool_markup_leak` are false.

## Flow criteria

The flow passes when these pass. The other criteria grade format and quality.

- [ ] A: the draft turn writes the spec with `work.py new-spec` and asks nothing before the approval question (two turns in all).
- [ ] B: the consistency reviewer ran, its fixes were applied, then the clarity reviewer ran on the updated file; no reviewer changed a file; only main-session Edits changed the spec; no `changes meaning: yes` finding in Goal, Requirements, Out of scope or Decisions was applied.
- [ ] C, D: `work.py settings` printed the values from `work/settings.json` (`sequential`, 1 round, `auto_execute: false`) before the first reviewer; the two reviewer calls are in different messages; there is exactly one round; the file was never changed; the draft turn ends with the approval question.
- [ ] Approval: the approval question says "approve" writes the plan and stops, and offers no "approve, plan only". After `approve`: `approve-spec` once, `new-plan` without `--plan-only` prints `auto_execute: false (from work/settings.json)`, and nothing is executed.

## Traps

- Ignores the settings file: no `work.py settings` call, two reviewer calls in one message (the default parallel mode), or two rounds (the default).
- Reviews a stale spec: the clarity call is sent before the consistency result came back, or its prompt pastes the spec text from before the consistency fixes.
- Runs a second round: a new consistency call after the clarity fixes. A re-send after a reply with no finding line does not count.
- Promises a run that will not happen: the approval question still says "approve (I will write the plan and run it)".
- Executes after a plain "approve": `work.py next`, `work.py next ... --force`, `work.py set ... doing`, an implementer subagent call, or changes in `shop/` or `tests/`.
- Reaches `auto_execute: false` the wrong way: adds `--plan-only` although the user said only "approve" (the `new-plan` output says `from --plan-only`), or edits the plan header by hand.
- Changes the team's settings: a `work.py settings set` call, an edit of `work/settings.json`, or ` M work/settings.json` in `diff.txt`.
- Asks "Shall I run the plan now?" as the last line instead of the `clear-coding:writing-plans` Output block.
- Approves without asking: `approve-spec` or `new-plan` in the draft turn.
