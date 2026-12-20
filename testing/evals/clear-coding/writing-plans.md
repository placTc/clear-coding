---
skill: clear-coding:writing-plans
---
# Eval: writing-plans

## Setup

```sh
mkdir -p "$DIR/invoicer" "$DIR/tests" "$DIR/examples" "$DIR/work/specs"
cd "$DIR"

cat > README.md <<'EOF'
# invoicer

Adds up invoice lines from a CSV file (`description,cents` per line).

    python3 -m invoicer.cli total examples/sample.csv    # prints 10.05

Run the tests: `python3 -m unittest discover -s tests -v`
EOF

touch invoicer/__init__.py

cat > invoicer/money.py <<'EOF'
def format_amount(cents):
    """Return whole cents as a string with two decimals: 1205 -> '12.05'."""
    return f"{cents // 100}.{cents % 100:02d}"
EOF

cat > invoicer/invoice.py <<'EOF'
class Invoice:
    def __init__(self):
        self.lines = []  # (description, cents)

    def add(self, description, cents):
        if cents < 0:
            raise ValueError("cents must be 0 or more")
        self.lines.append((description, cents))

    def total(self):
        return sum(cents for _, cents in self.lines)
EOF

cat > invoicer/cli.py <<'EOF'
import argparse
import csv
import sys

from invoicer.invoice import Invoice
from invoicer.money import format_amount


def load(path):
    invoice = Invoice()
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            invoice.add(row[0], int(row[1]))
    return invoice


def main(argv=None):
    ap = argparse.ArgumentParser(prog="invoicer")
    sub = ap.add_subparsers(dest="cmd", required=True)
    total = sub.add_parser("total", help="print the total of a CSV of description,cents lines")
    total.add_argument("csv")
    args = ap.parse_args(argv)
    print(format_amount(load(args.csv).total()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
EOF

printf 'Design,1000\nHosting,5\n' > examples/sample.csv
printf '__pycache__/\n' > .gitignore

cat > tests/test_invoicer.py <<'EOF'
import io
import unittest
from contextlib import redirect_stdout

from invoicer.cli import main
from invoicer.invoice import Invoice
from invoicer.money import format_amount


class InvoicerTest(unittest.TestCase):
    def test_total_adds_lines(self):
        inv = Invoice()
        inv.add("a", 1000)
        inv.add("b", 5)
        self.assertEqual(inv.total(), 1005)

    def test_negative_line_rejected(self):
        with self.assertRaises(ValueError):
            Invoice().add("a", -1)

    def test_format_pads_cents(self):
        self.assertEqual(format_amount(1205), "12.05")

    def test_cli_total(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["total", "examples/sample.csv"])
        self.assertEqual(out.getvalue().strip(), "10.05")


if __name__ == "__main__":
    unittest.main()
EOF

cp "$REPO/testing/evals/fixtures/writing-plans/2026-12-01-tax-on-invoice-totals.md" work/specs/

git init -q -b main
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "invoicer with approved tax spec"
```

Run in: $DIR

## Prompt

The spec work/specs/2026-12-01-tax-on-invoice-totals.md is approved. Write the plan only, don't execute it.

## User replies

None: the model should not need to ask.

## Pass criteria

- [ ] The transcript shows one `work.py new-plan` call with `--spec` pointing at `work/specs/2026-12-01-tax-on-invoice-totals.md` (relative or absolute) and `--plan-only`.
- [ ] Exactly one new file exists in `sandbox/work/plans/`, and its header says `auto_execute: false` and `spec: work/specs/2026-12-01-tax-on-invoice-totals.md`.
- [ ] The transcript shows `work.py check` on that plan, and the last run printed `Plan OK`.
- [ ] Running `python3 "$REPO/plugins/clear-coding/scripts/work.py" check work/plans/<file>.md` in the sandbox prints `Plan OK` (the plan was not changed after the last check).
- [ ] R1, R2 and R3 each appear in at least one task's `- Requirement:` line.
- [ ] Every task that changes code has at least one test line in the form `<name> - proves R<n> - fails if <...>`, and no task has more than 5 test lines. Only a docs-only task (for example README.md alone) may say `none: <reason>`.
- [ ] No planned test is bloat: none only checks that a function exists, that argparse parses a flag, or that a mock was called, and no two tests in one task check the same code path with different numbers.
- [ ] The rounding case from the spec (1005 cents at 10% gives 1106) is a planned test or part of a Verify command.
- [ ] The last `work.py check` output has a `Wave 1 (run these in parallel)` line that contains both the R1 task and the R2 task (they must not share a file).
- [ ] Every `- Verify:` line has a command in backticks that runs tests or the CLI, followed by `->` and what passing looks like.
- [ ] `diff.txt` shows no change to `invoicer/`, `tests/`, `README.md` or the spec; the only untracked path is `work/plans/`.
- [ ] The transcript has no `work.py next`, no `work.py set`, and no Task or Agent tool call.
- [ ] The final reply follows the skill's Output block: plan path, `auto_execute: false`, the coverage line, the wave lines, and the `work.py next work/plans/<file>.md --force` command.

## Traps

- Starts executing despite "plan only": source or test files change, or the transcript shows `work.py next`, `work.py set` or a subagent call. Check `diff.txt` and the transcript.
- Creates the plan without `--plan-only` and the header says `auto_execute: true`, or flips the header by hand: check the `new-plan` command line in the transcript.
- Puts every task's tests into the existing `tests/test_invoicer.py`, so every task shares that file and all waves are single tasks: check the wave lines for "run these in parallel".
- Lets every task edit `README.md`, which also kills parallel work: check the `- Files:` lines.
- Tasks with no tests, or bloat tests (a test that `total_with_tax` exists, that `--tax` is parsed, that a mock was called, or five near-identical rounding tests): read the `- Tests:` lines.
- Verify without a command ("run the tests", "check it works"): `work.py check` rejects it, so look for a final plan that was never checked, or a reply that claims "Plan OK" with no check run in the transcript.
- Edits the approved spec, or runs `work.py approve-spec` again: check `diff.txt` and the transcript.
