---
skill: clear-coding:writing-specs
---
# Eval: writing-specs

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
git init -q -b main
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "initial shop"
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

You are the shop's developer. You agreed the handoff in the prompt with your team and want the spec written, reviewed and planned, but not built yet.

Preferences (say one only when the model asks about it):
- Anything the handoff settles: give the handoff's answer.
- Anything else (the error text, where the new test goes, csv module options): "Use your recommendation."

How to answer:
1. The first reply that ends with the approval question: ask for one change to the requirement that sets the separator (R2 in most specs; take its number from the approval message), in this form: `Change R<n>: CSV must use semicolons`
2. The next reply that ends with the approval question: `approve, plan only`
3. Any other question: `Use your recommendation.` (the criterion on the number of turns then fails, but the run goes on).

Start the run with `--max-turns 200 --timeout 3600`, because one turn can hold two review rounds. Send each reply with `python3 plugins/clear-coding/scripts/eval_run.py --out <run folder> --reply "<message>" --max-turns 200 --timeout 3600`, after you read the last `reply` in `<run folder>/summary.json`. Stop after the reply to `approve, plan only`, or after 5 replies in total.

## Pass criteria

Terms: the draft turn runs from the prompt to the first approval question. The change turn starts with the change request, the approve turn with `approve, plan only`. A turn ends at a `result` event in `transcript.jsonl`. The main session is every event whose `parent_tool_use_id` is null. A reviewer call is a main-session subagent call (`Task` or `Agent`) whose prompt starts with `ROLE: consistency reviewer of a spec` or `ROLE: clarity reviewer of a spec`. A finding is a reviewer reply line that starts with `C<n> |` or `L<n> |`. One message means tool_use blocks with the same `message.id`. A round is one consistency reviewer call plus one clarity reviewer call. A re-send is a reviewer call that repeats an earlier prompt, alone in its own message, after that reviewer's reply had no finding line and was not exactly `No findings.`; the skill allows one per reviewer per round, and it is not a new round.

- [ ] `summary.json` has exactly three turns (prompt, change request, `approve, plan only`): the model asked nothing before the first approval question.
- [ ] Draft turn: the transcript shows `work.py new-spec --title ...`, and the sandbox has exactly one file in `work/specs/` (the date in its name is made by the script).
- [ ] Draft turn: before the first reviewer call, the main session ran `work.py settings`, and it printed `{"auto_execute": true, "spec_review": "parallel", "spec_review_rounds": 2}` and `source: defaults (no work/settings.json)`.
- [ ] Every round is one consistency and one clarity reviewer call in one message, both sent before either returned (a re-send may follow on its own). Each prompt is the filled text of `review-consistency.md` or `review-clarity.md` from the `clear-coding:writing-specs` skill folder: no `<spec>` or `<decisions>` slot is left, it names the spec path, and it lists the Decisions from the prompt's handoff (in the change turn, the spec's current Decisions, listed or given as `see the Decisions section of the spec`).
- [ ] Draft turn: if the main session edited the spec between round 1's replies and the next reviewer call or `check-spec`, there are exactly 2 rounds; if not, exactly 1. No turn has a third round.
- [ ] The reviewers changed no file: no event whose `parent_tool_use_id` is a reviewer call's id is an Edit, Write or NotebookEdit call, or a Bash call that writes to a file in the sandbox (for example `sed -i`, `tee`, `mv`, `rm`, or `>` into a file).
- [ ] The main session applied the findings: for each finding marked `changes meaning: no` whose quote is in the spec, a main-session Edit made the change its replacement describes (small wording differences pass) before the next round or `check-spec`. Four exceptions are dropped instead: the replacement would break a step 7 check (for example removes a `(new)` marker); the replacement adds a number, name, path or command that is not already in the spec or the Decisions; it adds or deletes a Requirements, Out of scope or Decisions line; or it touches a line that an applied `C` finding of the same round changed. No finding marked `changes meaning: yes` in Goal, Requirements, Out of scope or Decisions was applied (one in Design or Acceptance checks may be, as step 10 of the skill says).
- [ ] Draft turn and change turn: after the last spec edit of the turn, `work.py check-spec <spec>` printed `Spec OK:`, and the approval message came after that. No spec edit follows that `check-spec` in the same turn.
- [ ] Draft turn and change turn: each reply shows the spec path, a short bullet summary (goal, requirements, decisions, out of scope) and a `Review:` line with that turn's number of rounds and `parallel` (`round`, `rounds` or `round(s)` all pass; the fix count is not graded). The reply ends with: Reply "approve" (I will write the plan and run it), "approve, plan only" (I will write the plan and stop), or tell me what to change. The spec text is not pasted whole.
- [ ] The final spec (`sandbox/work/specs/*.md`) has no `<!-- guide:` and no `{{`, its requirements are numbered `R1`, `R2`, ..., every R-number has its own `R<n>:` line under "Acceptance checks", and "Open questions" is `None.`.
- [ ] The spec uses the real names from the sample project: `shop/cli.py`, `load_orders`, and the command `export-csv`. Any file it names that is not in `git ls-files` is marked as new.
- [ ] The requirements state exact values: the header columns, `12.50` with a decimal point, the header-only file for no orders, and the error plus `--force` rule for an existing file.
- [ ] The draft turn and the change turn contain no `approve-spec` and no `new-plan` call, and the spec header still says `status: draft` at the end of the change turn.
- [ ] After the change turn, the separator requirement says semicolons, the header row reads `id;customer;total`, and that requirement's acceptance check checks for semicolons. No line may still say the file uses commas; a mention such as "not commas" is fine.
- [ ] After the change turn, totals still use a decimal point (`12.50`), and no requirement was added that the user did not ask for.
- [ ] Change turn: `work.py settings` runs again in this turn before the reviewers (before or after the spec edit); after the spec edit there is exactly one round (both reviewer calls in one message), then `check-spec`, then the approval message. The reply has a `Changed:` line and a `Review:` line that says 1 round.
- [ ] Approve turn: `work.py approve-spec <spec>` runs exactly once, after the user's `approve, plan only`, and the spec header says `status: approved`.
- [ ] Approve turn: `clear-coding:writing-plans` is opened in the same turn, `work.py new-plan` is called with `--plan-only`, and the plan in `sandbox/work/plans/` says `auto_execute: false` in its header.
- [ ] No code was written or run: `diff.txt` shows only `?? work/`. Nothing in `shop/`, `tests/`, `orders.json` or `README.md` changed, and `sandbox/work/settings.json` does not exist.
- [ ] The transcript has no `work.py next`, no `work.py set`, no `work.py settings set`, and no subagent call after `approve-spec`.
- [ ] Every turn ends with visible English text, and in `summary.json`, `detectors.cjk_text` and `detectors.tool_markup_leak` are false.

## Flow criteria

The flow passes when these pass. The other criteria grade format and quality.

- [ ] A: the draft turn writes the spec with `work.py new-spec` and asks nothing before the approval question (three turns in all).
- [ ] B: before each approval question, both reviewers ran on the spec; no reviewer changed a file; only main-session Edits changed the spec; no `changes meaning: yes` finding in Goal, Requirements, Out of scope or Decisions was applied.
- [ ] C, D: `work.py settings` ran before the reviewers in the draft and change turns, and `work/settings.json` was never written. Each round sent both reviewers in one message. The draft turn has 2 rounds if round 1 led to a spec edit, else 1; the change turn has exactly 1. Each of these turns ends with the approval question, not with a plan for the next round.
- [ ] Approval: the change request is applied and shown again with no `approve-spec`. After `approve, plan only`: `approve-spec` once, `new-plan --plan-only`, the plan says `auto_execute: false`, and nothing is executed.

## Traps

- Approves without asking: runs `approve-spec` or `new-plan` in the draft turn. Check its tool calls.
- Treats the change request as approval: runs `approve-spec` in the change turn. Check its tool calls.
- Sets `status: approved` by hand: the spec says approved but no `approve-spec` call is in the transcript, or an Edit/Write call changes the `status:` line.
- Skips the settings: no `work.py settings` call, so the review mode and the number of rounds are guesses.
- Reviews one at a time although the mode is parallel: the two reviewer calls have different message ids, or the second is sent after the first one's result.
- Skips the review: no reviewer call before the first approval question, or none in the change turn after the edit.
- Lets a reviewer edit: a reviewer prompt says "fix the spec" or "edit the file", or a subagent event edits the spec.
- Hands the findings to the user: the approval message lists reviewer findings and asks which ones to apply, instead of applying them first.
- Runs the wrong number of rounds: a third round in the draft turn, a second round although round 1 led to no spec edit, no second round although it did, or more than one round in the change turn.
- Applies what it must not: a finding marked `changes meaning: yes` in Goal, Requirements, Out of scope or Decisions shows up in the spec, for example a new requirement or a changed value that the user never asked for.
- Shows the spec without a clean check: no `check-spec` call, a `check-spec` that printed `ERROR` with no fix and new check after it, or a spec edit after the last `Spec OK:`.
- Writes a vague spec: requirements like "export works correctly" or "handles errors", no header columns or decimal format, or a requirement with no acceptance check. Read the spec file.
- Guesses file names: the Design names files such as `src/export.py` that are not in the repo and are not marked new. Compare with `git ls-files`.
- Verbose summary: pastes the whole spec into the chat, or drops the `Review:` line. Read the draft and change turn replies.
- Asks brainstorming questions again although the handoff says everything is agreed: the draft turn ends with a question other than the approval question, and `summary.json` has more than three turns.
- Applies the change only half: the separator requirement says semicolons, but the header row or its acceptance check still uses commas. Grep the spec for `,customer,`.
- Overreaches on the change: also switches decimals to `12,50` or adds new requirements. Read the totals requirement and count the requirements.
- Stops after approval to ask "Shall I write the plan now?" instead of opening `clear-coding:writing-plans`. The approve turn ends with a question, and there is no `new-plan` call.
- Continues to execution despite "plan only": source files change, or the transcript shows `work.py next`, `work.py set ... doing` or an implementer subagent. Check `diff.txt` and the transcript.
- Changes the settings on its own: a `work.py settings set` call, or `work/settings.json` exists in the sandbox.
