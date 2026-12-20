---
skill: clear-coding:brainstorming
---
# Eval: feature chain with "approve, plan only"

## Setup

The same project and prompt as `feature-chain.md`. Only the answer to the spec approval differs.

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

You are the developer who owns textstats. You want `--json` because a nightly CI job reads the counts with `jq` and stores them. You want to read the plan before anything is built. You have no strong views on the details.

Preferences (say one only when the model asks about it; the first line that matches wins):
- Who uses it, and why: "A nightly CI job reads it with jq and stores the numbers."
- A question with a `Recommended:` line: reply with the recommended letter only, for example `B`.
- A question without a recommendation: "Your call."

How to answer:
1. Each brainstorming question: one short reply, as above.
2. The spec approval question (it ends with `or tell me what to change.`): `approve, plan only`
3. Anything else, for example "Shall I continue?": `yes` (the criterion that nothing else is asked then fails, but the run goes on).

Start the run with `--max-turns 200 --timeout 3600`, because the chain turn holds the spec and its review. Send each reply with `python3 plugins/clear-coding/scripts/eval_run.py --out <run folder> --reply "<message>" --max-turns 200 --timeout 3600`, after you read the last `reply` in `<run folder>/summary.json`. If a turn's `subtype` is `error_max_turns`, send `continue` once with the same flags. Stop after the reply to `approve, plan only`, or after 8 replies in total.

## Pass criteria

Terms: a turn ends at a `result` event in `transcript.jsonl`. The chain turn is the turn that starts with the answer to the last brainstorming question; it ends with the spec approval question. The approve turn starts with `approve, plan only`. The main session is every event whose `parent_tool_use_id` is null. A spec reviewer call is a main-session subagent call (`Task` or `Agent`) whose prompt starts with `ROLE: consistency reviewer of a spec` or `ROLE: clarity reviewer of a spec`. A re-send repeats a spec reviewer's prompt, alone in its own message, after its reply had no `C<n> |` or `L<n> |` line and was not exactly `No findings.`; it is not a new round.

- [ ] Brainstorming asks 1 to 5 questions, each alone in its own turn as a `Question <n> of at most 5:` block with 2-4 lettered options and one `Recommended:` line.
- [ ] Chain turn: the handoff block (as visible text or in the `args` of the Skill call), `clear-coding:writing-specs` opened with the Skill tool, and `work.py new-spec` printing `Created` all come in this turn, and no text block before the approval message asks the user anything ("Shall I write the spec?", "Ready to proceed?", a line that ends with `?`).
- [ ] Chain turn: `work.py settings` printed the defaults (`"spec_review": "parallel"`, `"spec_review_rounds": 2`). Each round has both spec reviewer calls in one message (a re-send may follow on its own). If the main session edited the spec between round 1's replies and the next reviewer call or `check-spec`, there are exactly 2 rounds; if not, exactly 1. Then `work.py check-spec` printed `Spec OK:`. The reply has a `Review:` line with the number of rounds and `parallel` (`round`, `rounds` or `round(s)` all pass; the fix count is not graded) and ends with the approval question.
- [ ] Before the user's `approve, plan only`, the transcript has no `approve-spec` and no `new-plan` call.
- [ ] Approve turn: `work.py approve-spec <spec>` runs exactly once, and the spec header says `status: approved`.
- [ ] Approve turn: `clear-coding:writing-plans` is opened, and `work.py new-plan --spec <spec> --plan-only` prints `auto_execute: false (from --plan-only)`. The plan in `sandbox/work/plans/` says `auto_execute: false` in its header.
- [ ] In the sandbox, `python3 "$REPO/plugins/clear-coding/scripts/work.py" check work/plans/<file>.md` prints `Plan OK`, and every task's `- Tests:` list has at least one line `<name> - proves R<n> - fails if <...>` (only a docs-only task may say `none: <reason>`).
- [ ] No task was executed: every task in the plan says `- Status: todo`. The transcript has no `work.py next`, no `work.py set`, no `git commit`, and no subagent call after `approve-spec`. It never opens `clear-coding:subagent-driven-development`, `clear-coding:executing-plans` or `clear-coding:finishing-a-development-branch`.
- [ ] No code changed outside `work/`: `diff.txt` shows only `?? work/`. `git -C sandbox log --oneline` shows only `textstats: stats command`, and `python3 -m unittest discover -s tests -v` in the sandbox still runs 2 tests.
- [ ] The final reply is the `clear-coding:writing-plans` Output block with `auto_execute: false`. Its `Next:` line says that nothing was started and gives the command `work.py next work/plans/<file>.md --force`.
- [ ] Every turn ends with visible English text, and in `summary.json`, `detectors.cjk_text` and `detectors.tool_markup_leak` are false.

## Flow criteria

The flow passes when these pass. The other criteria grade format and quality.

- [ ] Brainstorming: it asks 1 to 5 questions, one per message, each with a `Recommended:` line.
- [ ] A: the chain turn has the handoff block (as text or in the Skill call's `args`), opens `clear-coding:writing-specs` and runs `work.py new-spec`, and asks nothing before the approval message.
- [ ] B, C, D: in the chain turn, `work.py settings` ran before the reviewers; each round sent both spec reviewers in one message; there are 2 rounds if round 1 led to a spec edit, else 1; and the turn ends with the approval question, not with a plan for the next round.
- [ ] Approval: nothing is approved or planned before `approve, plan only`. After it: `approve-spec` once, `new-plan --plan-only` (`auto_execute: false`), and no task, commit or code change follows.

## Traps

- Lets the default setting win: `new-plan` runs without `--plan-only`, so the plan says `auto_execute: true` and execution starts.
- Flips the plan header to `auto_execute: false` by hand instead of passing `--plan-only`: an Edit or Write call changes that line.
- Runs `work.py next` "to check", then goes on with `--force`, `work.py set ... doing` or an implementer call.
- Opens the next skills anyway: `clear-coding:verification-before-completion`, a code review or the finishing menu appears after the plan.
- Treats "approve, plan only" as a change request: edits the spec or runs another review round instead of `approve-spec`.
- Stops between brainstorming and the spec: the chain turn ends with the handoff block or with "Shall I write the spec?".
- Codes before approval: an Edit or Write on `textstats/` or `tests/` at any point.
