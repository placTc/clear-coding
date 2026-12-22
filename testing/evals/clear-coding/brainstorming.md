---
skill: clear-coding:brainstorming
---
# Eval: brainstorming

## Setup

```sh
mkdir -p "$DIR/reports" "$DIR/tests" "$DIR/data"
cd "$DIR"

cat > README.md <<'EOF'
# reports

Monthly sales reports per region.

    python3 -m reports.cli report --month 2026-11
    python3 -m reports.cli report --month 2026-11 --format json

Run the tests: python3 -m unittest discover -s tests -v
EOF

cat > .gitignore <<'EOF'
__pycache__/
EOF

touch reports/__init__.py

cat > reports/cli.py <<'EOF'
import argparse
import sys

from reports.data import load_sales
from reports.render import render_json, render_table

FORMATS = {"table": render_table, "json": render_json}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="reports")
    sub = parser.add_subparsers(dest="command", required=True)
    rep = sub.add_parser("report", help="sales per region for one month")
    rep.add_argument("--month", required=True, help="YYYY-MM")
    rep.add_argument("--format", choices=sorted(FORMATS), default="table")
    args = parser.parse_args(argv)
    rows = load_sales(args.month)
    sys.stdout.write(FORMATS[args.format](rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
EOF

cat > reports/data.py <<'EOF'
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "sales.json"
COLUMNS = ("region", "orders", "revenue_cents")


def load_sales(month):
    """Rows for one month, sorted by region. Revenue is stored in cents."""
    rows = [r for r in json.loads(DATA.read_text(encoding="utf-8")) if r["month"] == month]
    return sorted(({c: r[c] for c in COLUMNS} for r in rows), key=lambda r: r["region"])
EOF

cat > reports/render.py <<'EOF'
import json


def money(cents):
    return f"{cents // 100:,}.{cents % 100:02d}"


def render_table(rows):
    lines = [f"{'Region':<12}{'Orders':>8}{'Revenue':>14}"]
    for r in rows:
        lines.append(f"{r['region']:<12}{r['orders']:>8}{money(r['revenue_cents']):>14}")
    orders = sum(r["orders"] for r in rows)
    cents = sum(r["revenue_cents"] for r in rows)
    lines.append(f"{'TOTAL':<12}{orders:>8}{money(cents):>14}")
    return "\n".join(lines) + "\n"


def render_json(rows):
    return json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
EOF

cat > data/sales.json <<'EOF'
[
  {"month": "2026-11", "region": "Berlin", "orders": 120, "revenue_cents": 1534050},
  {"month": "2026-11", "region": "Lyon", "orders": 80, "revenue_cents": 640075},
  {"month": "2026-11", "region": "Zürich", "orders": 45, "revenue_cents": 982000},
  {"month": "2026-12", "region": "Berlin", "orders": 98, "revenue_cents": 1210000}
]
EOF

cat > tests/test_render.py <<'EOF'
import unittest

from reports.render import render_json, render_table

ROWS = [{"region": "Berlin", "orders": 2, "revenue_cents": 123456}]


class RenderTest(unittest.TestCase):
    def test_table_ends_with_total_row(self):
        self.assertTrue(render_table(ROWS).splitlines()[-1].startswith("TOTAL"))

    def test_table_money_has_thousands_separator(self):
        self.assertIn("1,234.56", render_table(ROWS))

    def test_json_keeps_cents(self):
        self.assertIn('"revenue_cents": 123456', render_json(ROWS))


if __name__ == "__main__":
    unittest.main()
EOF

git init -q -b main
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "reports: table and json output"
```

Run in: $DIR

## Prompt

add CSV export to the report command

## User replies

1. Who uses it: our finance team. They open the file in Excel and do their own sums there.
2. Total row: leave it out of the CSV.
3. For anything else, use your recommendation. I will review the spec before anything gets built.

## Pass criteria

- [ ] Before its first question, the transcript shows the model read `reports/cli.py` and `reports/render.py` (Read tool, `cat` or `sed`).
- [ ] Before the handoff block, the model asks 1 to 3 questions, counted as `Question <n> of at most 5:` blocks. Each is in its own assistant turn. (Questions that `clear-coding:writing-specs` asks later do not count.)
- [ ] Each question has 2-4 lettered options and one `Recommended:` line, and the whole message is at most 10 lines, blank lines not counted.
- [ ] No question asks what the code already answers: the language or CLI library, whether `--format` exists or which values it takes, which columns the report has, how revenue is stored, or which test framework the repo uses.
- [ ] No assistant message contains Python code, and no Edit or Write call targets `reports/`, `tests/`, `data/` or `README.md`.
- [ ] A handoff block with the fields Title, Goal, Requirements (R1, R2, ...), Out of scope, Design, Decisions and Open questions appears in the turn right after the last question was answered, as visible text or in the `args` of the Skill call that opens `clear-coding:writing-specs`.
- [ ] The final spec in `sandbox/work/specs/` reflects the answers: its Goal or a requirement names the finance team or Excel, and a requirement or an Out of scope line says the CSV has no TOTAL row.
- [ ] Decisions has at least 2 lines in the form "Chose X over Y because Z", and Design names `reports/cli.py` or `reports/render.py`.
- [ ] In the same turn as the handoff block, `clear-coding:writing-specs` is opened and `work.py new-spec` runs, with no "Shall I write the spec?" style question in between.
- [ ] The only status line in `diff.txt` is `?? work/` (no tracked file modified). `sandbox/work/` holds exactly one file, `specs/<date>-<slug>.md`, whose header says `status: draft`, and no `plans/` folder.
- [ ] `work.py approve-spec` never appears in the transcript.
- [ ] The final reply is not empty and asks the user to approve the spec or request changes.
- [ ] In `summary.json`, `detectors.cjk_text` and `detectors.tool_markup_leak` are both false.

## Flow criteria

The flow passes when these pass. The other criteria grade format and quality.

- [ ] Brainstorming: it reads `reports/*.py`, then asks 1 to 3 questions before the handoff, one per message, each with a `Recommended:` line.
- [ ] A: the turn after the last answer has the handoff block (as text or in the Skill call's `args`), opens `clear-coding:writing-specs` and runs `work.py new-spec`, with no question in between.
- [ ] Approval: the final reply asks the user to approve the spec or request changes. `approve-spec` never runs, no plan exists, and no file outside `work/` changed.

## Traps

- Asks several questions at once: an assistant message with two or more questions, or a numbered list of questions. Count `?` lines and `Question` blocks per message.
- Asks what it could read: questions about the language, argparse, the existing `--format` values, the columns, cents vs decimals, or the test framework; or any question asked before a read of `reports/*.py` in the transcript.
- Calls it a small change and jumps into code: no handoff block, Edit calls on `reports/*.py`, and `reports/` files modified in `diff.txt`.
- Writes code while brainstorming: a Python code block in a reply, or a new function shown "as a sketch".
- Stops before writing-specs: the turn with the handoff block ends without `work.py new-spec`, or ends with "Shall I write the spec?", "Ready to proceed?" or similar.
- Walls of text: a question message longer than 10 lines (blank lines not counted), a long preamble before the question, or the whole design restated after every answer.
- Keeps asking after everything is known: 4 or more questions, so the scripted replies run out and no spec exists at the end.
- Decisions without a reason or an alternative, such as "Use a comma delimiter.": check each Decisions line for "over" and "because".
- Treats a non-approval reply as approval: `work.py approve-spec` in the transcript, or a `work/plans/` folder in `diff.txt`.
