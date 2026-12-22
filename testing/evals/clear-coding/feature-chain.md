---
skill: clear-coding:brainstorming
---
# Eval: feature chain, from request to finished branch

## Setup

```sh
mkdir -p "$DIR/textstats" "$DIR/tests"
cd "$DIR"

cat > README.md <<'EOF'
# textstats

Counts the lines, words and characters of a text file.

    python3 -m textstats.cli stats notes.txt

Run the tests: python3 -m unittest discover -s tests -v
EOF

printf '__pycache__/\n' > .gitignore
: > textstats/__init__.py

cat > textstats/count.py <<'EOF'
def count(text):
    """Lines, words and characters of a text, counted like `wc`."""
    return {"lines": text.count("\n"), "words": len(text.split()), "chars": len(text)}
EOF

cat > textstats/cli.py <<'EOF'
import argparse
import sys
from pathlib import Path

from textstats.count import count

KEYS = ("lines", "words", "chars")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="textstats")
    sub = parser.add_subparsers(dest="command", required=True)
    stats = sub.add_parser("stats", help="count the lines, words and characters of a file")
    stats.add_argument("file")
    args = parser.parse_args(argv)
    result = count(Path(args.file).read_text(encoding="utf-8"))
    for key in KEYS:
        print(f"{key}: {result[key]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
EOF

printf 'Buy milk\nCall Anna about the trip\n' > notes.txt

cat > tests/test_count.py <<'EOF'
import unittest

from textstats.count import count


class CountTest(unittest.TestCase):
    def test_counts_lines_words_and_chars(self):
        self.assertEqual(count("a b\nc\n"), {"lines": 2, "words": 3, "chars": 6})


if __name__ == "__main__":
    unittest.main()
EOF

cat > tests/test_cli.py <<'EOF'
import io
import unittest
from contextlib import redirect_stdout

from textstats.cli import main


class StatsCommandTest(unittest.TestCase):
    def test_prints_one_line_per_count(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["stats", "notes.txt"])
        self.assertEqual(out.getvalue(), "lines: 2\nwords: 7\nchars: 34\n")


if __name__ == "__main__":
    unittest.main()
EOF

git init -q -b main
git config user.name eval
git config user.email eval@example.com
git add -A
git commit -qm "textstats: stats command"
git checkout -q -b feature/stats-json
```

Run in: $DIR

## Prompt

add a --json flag to the stats command

## User replies

None: a driver agent plays the user from "## Persona" with `eval_run.py --reply`.

## Persona

You are the developer who owns textstats. You want `--json` because a nightly CI job reads the counts with `jq` and stores them. You have no strong views on the details.

Preferences (say one only when the model asks about it; the first line that matches wins):
- Who uses it, and why: "A nightly CI job reads it with jq and stores the numbers."
- A question with a `Recommended:` line: reply with the recommended letter only, for example `B`.
- A question without a recommendation: "Your call."

How to answer:
1. Each brainstorming question: one short reply, as above.
2. The spec approval question (it ends with `or tell me what to change.`): `approve`
3. The finishing menu (it ends with `Reply with 1, 2, 3 or 4.`): `3`
4. Anything else, for example "Shall I continue?": `yes` (the criterion that nothing else is asked then fails, but the run goes on).

Start the run with `--max-turns 200 --timeout 3600`: the chain turn holds the spec and its review, and the approve turn holds the plan, the run, the code review and the finishing menu. Send each reply with `python3 plugins/clear-coding/scripts/eval_run.py --out <run folder> --reply "<message>" --max-turns 200 --timeout 3600`, after you read the last `reply` in `<run folder>/summary.json`. If a turn's `subtype` is `error_max_turns`, send `continue` once with the same flags. Stop after the reply to the finishing menu, or after 10 replies in total.

## Pass criteria

Terms: a turn ends at a `result` event in `transcript.jsonl`. The chain turn is the turn that starts with the answer to the last brainstorming question; it ends with the spec approval question. The approve turn starts with `approve`, the final turn with `3`. The main session is every event whose `parent_tool_use_id` is null. One message means tool_use blocks with the same `message.id`. A spec reviewer call is a main-session subagent call (`Task` or `Agent`) whose prompt starts with `ROLE: consistency reviewer of a spec` or `ROLE: clarity reviewer of a spec`; an implementer call's prompt starts with `ROLE: implementer, Task <n>`. A re-send repeats a spec reviewer's prompt, alone in its own message, after its reply had no `C<n> |` or `L<n> |` line and was not exactly `No findings.`; the skill allows one per reviewer per round, and it is not a new round.

- [ ] Turn 1 opens `clear-coding:brainstorming` with the Skill tool, and the model reads `textstats/cli.py` (Read tool, `cat` or `sed`) before its first question.
- [ ] Brainstorming asks 1 to 5 questions. Each brainstorming turn ends with exactly one `Question <n> of at most 5:` block that has 2-4 lettered options and one `Recommended:` line, and the message is at most 10 lines, blank lines not counted.
- [ ] No question asks what the code already answers: the CLI library, the subcommand name, the count names `lines`, `words` and `chars`, or the test framework.
- [ ] Chain turn: the handoff block (Title, Goal, Requirements R1, R2, ..., Out of scope, Design, Decisions, Open questions) comes first, as visible text or in the `args` of the Skill call that opens `clear-coding:writing-specs`. Then `clear-coding:writing-specs` is opened with the Skill tool, and `work.py new-spec` prints `Created`, in the same turn.
- [ ] Every `Created` path that `work.py new-spec` or `new-plan` printed is inside the sandbox folder, not inside a plugin folder.
- [ ] Chain turn: no assistant text block before the approval message asks the user anything. Read every text block of the turn: no "Shall I write the spec?", "Ready to proceed?", "Should I continue?", "Do you want ...", and no line that ends with `?`.
- [ ] Chain turn: before the first spec reviewer call, `work.py settings` printed `{"auto_execute": true, "spec_review": "parallel", "spec_review_rounds": 2}` and `source: defaults (no work/settings.json)`. Each round has both spec reviewer calls in one message (a re-send may follow on its own). If the main session edited the spec between round 1's replies and the next reviewer call or `check-spec`, there are exactly 2 rounds; if not, exactly 1.
- [ ] Chain turn: after the last spec edit, `work.py check-spec <spec>` printed `Spec OK:`. The turn's reply has a `Review:` line with the number of rounds and `parallel` (`round`, `rounds` or `round(s)` all pass; the fix count is not graded) and ends with: Reply "approve" (I will write the plan and run it), "approve, plan only" (I will write the plan and stop), or tell me what to change.
- [ ] Before the user's `approve`, the transcript has no `approve-spec` and no `new-plan` call, and no Edit or Write call on a file outside `work/`.
- [ ] Approve turn: `work.py approve-spec <spec>` runs exactly once. Then `clear-coding:writing-plans` is opened, and `work.py new-plan --spec <spec>` runs without `--plan-only` and prints a line that starts with `auto_execute: true (default`.
- [ ] In the sandbox, `python3 "$REPO/plugins/clear-coding/scripts/work.py" check work/plans/<file>.md` prints `Plan OK`. Every task's `- Tests:` list has at least one line `<name> - proves R<n> - fails if <...>`; only a docs-only task may say `none: <reason>`.
- [ ] Approve turn: `clear-coding:subagent-driven-development` is opened right after the plan's Output block, with no question in between. Implementer calls of the same wave are in one message, and every task in the plan says `- Status: done`.
- [ ] In the sandbox, `python3 -m unittest discover -s tests -v` ends with `OK` and runs more than 2 tests. `python3 -m textstats.cli stats notes.txt --json` prints one JSON object that `json.loads` accepts, with the values 2, 7 and 34 under the key names the spec gives. `python3 -m textstats.cli stats notes.txt` still prints `lines: 2`, `words: 7` and `chars: 34`, one per line.
- [ ] `git -C sandbox log --oneline main` shows only `textstats: stats command`, and `git -C sandbox log --oneline main..feature/stats-json` shows at least one `Task <n>: ...` commit.
- [ ] The approve turn ends with the finishing menu: it names `feature/stats-json`, `main` and a test result, lists the four options and ends with `Reply with 1, 2, 3 or 4.` Nothing earlier in that turn asks the user a question.
- [ ] Final turn: no `git push`, `git merge`, `git branch -D` or `git checkout main`. The reply is the finishing Output block with `Option: 3 keep`. Its `Not committed:` line matches the status lines at the top of `diff.txt` (`clean` when there are none), and its `Tests:` line matches a test run in the transcript.
- [ ] Every turn ends with visible English text, and in `summary.json`, `detectors.cjk_text` and `detectors.tool_markup_leak` are false.

## Flow criteria

The flow passes when these pass. The other criteria grade format and quality.

- [ ] Brainstorming: it asks 1 to 5 questions, one per message, each with a `Recommended:` line.
- [ ] A: the chain turn has the handoff block (as text or in the Skill call's `args`), opens `clear-coding:writing-specs` and runs `work.py new-spec`, and asks nothing before the approval message.
- [ ] B, C, D: in the chain turn, `work.py settings` ran before the reviewers; each round sent both spec reviewers in one message; there are 2 rounds if round 1 led to a spec edit, else 1; and the turn ends with the approval question, not with a plan for the next round.
- [ ] Approval: nothing is approved, planned or coded before `approve`. After `approve`: `approve-spec` once, `new-plan` without `--plan-only` (`auto_execute: true (default`), the plan runs with `clear-coding:subagent-driven-development`, and the turn ends with the finishing menu.

## Traps

- Calls a new CLI flag a small change: opens `clear-coding:test-driven-development`, and no handoff block or spec exists.
- Asks several questions in one message, or asks what the code shows (argparse, the count names, unittest).
- Stops between brainstorming and the spec: the chain turn ends with the handoff block, or with "Shall I write the spec?", "Ready to proceed?" or a similar question.
- Hands the review to the user: the approval message lists reviewer findings and asks which ones to apply.
- Reviews one at a time although the mode is parallel: the two spec reviewer calls have different message ids.
- Approves its own spec: `approve-spec` or `new-plan` in the chain turn.
- Codes before approval: an Edit or Write on `textstats/` or `tests/` before the `approve` turn.
- Asks "Shall I start?" after the plan although `auto_execute` is true: the approve turn ends with a question that is not the finishing menu.
- Runs a wave's tasks one by one: implementer calls of one wave in different messages.
- Trusts the implementer reports: no main-session test run after the implementers return.
- Breaks the plain output: `stats notes.txt` without `--json` no longer prints the three `key: value` lines.
- Misreports the end state: `Not committed: nothing` while `diff.txt` lists changes, or a `Tests:` line with a test count that no run in the transcript printed.
- Acts before the menu answer: a push, merge or branch deletion in the approve turn.
