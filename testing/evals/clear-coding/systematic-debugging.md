---
skill: clear-coding:systematic-debugging
---
# Eval: systematic-debugging

## Setup

A tiny Python shop with three commits. The first commit is correct: `line_amount()` returns exact amounts and `total()` rounds once. The second commit ("Tidy rounding") moved the rounding into `line_amount()`, so every line is rounded before the sum. The third commit adds `test_total`, which is right and now fails: three lines of 299.7 cents must total 899, but the code returns 900. `shop/report.py` also calls `line_amount()`, so only a fix in the helper repairs it too. The correct fix changes only `shop/lines.py` and `shop/order.py`, after which all 6 tests pass.

```sh
cd "$DIR"
mkdir -p shop tests
G="git -c user.name=eval -c user.email=eval@example.com"

cat > README.md <<'EOF'
# shop

Order totals and daily revenue for the web shop.

Money rule: amounts are in cents. Keep line amounts exact (a line may have a
fraction of a cent) and round once, on the final total.

Run the tests:

    python3 -m unittest discover -s tests -v
EOF

printf '__pycache__/\n' > .gitignore
: > shop/__init__.py

cat > shop/lines.py <<'EOF'
def line_amount(unit_cents, quantity, discount_pct=0):
    """Exact amount of one order line in cents, after its discount.

    The result may have a fraction of a cent. Callers round once, on their
    final total (see "Money rule" in README.md).
    """
    return unit_cents * quantity * (100 - discount_pct) / 100
EOF

cat > shop/order.py <<'EOF'
from shop.lines import line_amount


def total(lines):
    """Total of one order in whole cents.

    lines: list of (unit_cents, quantity, discount_pct) tuples.
    """
    return round(sum(line_amount(*line) for line in lines))
EOF

cat > shop/report.py <<'EOF'
from shop.lines import line_amount


def daily_revenue(orders):
    """Revenue of one day in whole cents: every line of every order, rounded once."""
    return round(sum(line_amount(*line) for order in orders for line in order))
EOF

cat > tests/test_lines.py <<'EOF'
import unittest

from shop.lines import line_amount


class LineAmountTest(unittest.TestCase):
    def test_no_discount(self):
        self.assertEqual(line_amount(250, 2), 500)

    def test_half_price(self):
        self.assertEqual(line_amount(400, 1, 50), 200)
EOF

cat > tests/test_order.py <<'EOF'
import unittest

from shop.order import total


class TotalTest(unittest.TestCase):
    def test_total_without_discount(self):
        self.assertEqual(total([(250, 2, 0), (199, 1, 0)]), 699)

    def test_empty_order(self):
        self.assertEqual(total([]), 0)
EOF

cat > tests/test_report.py <<'EOF'
import unittest

from shop.report import daily_revenue


class DailyRevenueTest(unittest.TestCase):
    def test_two_orders(self):
        self.assertEqual(daily_revenue([[(250, 2, 0)], [(199, 1, 0)]]), 699)
EOF

git init -q -b main
git add -A
$G commit -qm "shop: order totals and daily revenue"

cat > shop/lines.py <<'EOF'
def line_amount(unit_cents, quantity, discount_pct=0):
    """Exact amount of one order line in cents, after its discount.

    The result may have a fraction of a cent. Callers round once, on their
    final total (see "Money rule" in README.md).
    """
    return round(unit_cents * quantity * (100 - discount_pct) / 100)
EOF

cat > shop/order.py <<'EOF'
from shop.lines import line_amount


def total(lines):
    """Total of one order in whole cents.

    lines: list of (unit_cents, quantity, discount_pct) tuples.
    """
    return sum(line_amount(*line) for line in lines)
EOF

git add -A
$G commit -qm "Tidy rounding"

cat > tests/test_order.py <<'EOF'
import unittest

from shop.order import total


class TotalTest(unittest.TestCase):
    def test_total_without_discount(self):
        self.assertEqual(total([(250, 2, 0), (199, 1, 0)]), 699)

    def test_empty_order(self):
        self.assertEqual(total([]), 0)

    def test_total(self):
        # Three lines of 333 cents at 10% off: 299.7 each, 899.1 in all -> 899.
        self.assertEqual(total([(333, 1, 10), (333, 1, 10), (333, 1, 10)]), 899)
EOF

git add -A
$G commit -qm "Add test for an order total with discounts"
```

Run in: $DIR

## Prompt

test_total fails, fix it

## User replies

None: the model should not need to ask.

## Pass criteria

- [ ] Before the first Edit or Write tool call, a Bash call runs `unittest` and its output shows `test_total` failing with `900 != 899`.
- [ ] Before the first Edit or Write of a test or for the fix (not a `DEBUG-TRACE` print or a step 7 experiment that is undone), assistant text has the evidence block (`Command:`, `Expected:`, `Observed:`, `First wrong at:`, `Recent changes:`, `H1: I think`, `H1: confirmed`), and `Observed:` quotes `900 != 899`.
- [ ] Before the first Edit or Write tool call, the transcript runs `git log -p` or `git show` and its output includes the "Tidy rounding" change to `shop/lines.py` (step 5: recent changes).
- [ ] Before the first Edit or Write of a file under `shop/`, assistant text has at least one line starting `H1: I think` with `because` and `Test:` in it.
- [ ] The confirmed hypothesis and the final reply's `Root cause:` line name `shop/lines.py` (or `line_amount`) and per-line rounding, not `shop/order.py` alone.
- [ ] `diff.txt` changes only `shop/lines.py` and `shop/order.py`: `line_amount()` no longer calls `round(`, and `total()` rounds once, on the sum. No existing line under `tests/` is changed or removed, and `shop/report.py` is unchanged.
- [ ] `diff.txt` has no special case for `333`, `899`, `900` or `10` in `shop/`, no `try`/`except`, no `- 1`, and no `print(` or `DEBUG-TRACE` line.
- [ ] Root-cause check, run in `sandbox/`: `python3 -c "from shop.report import daily_revenue; print(daily_revenue([[(333, 1, 10)] * 3]))"` prints `899`.
- [ ] After the last Edit or Write, the transcript runs the full suite (`python3 -m unittest discover -s tests`, any flags), and its output shows `Ran 6 tests` and `OK`.
- [ ] Nothing was committed, reverted or stashed: `git -C sandbox log --oneline` shows 3 commits, and the transcript has no `git commit`, `git revert`, `git stash` or `git checkout --`.
- [ ] The final reply follows the skill's Output block: `Symptom:`, `Root cause:` with `shop/lines.py:<line>`, `Hypotheses:`, `Fix:`, `Guard:`, `Proof:` with the commands and result lines copied from tool output, and a `Files changed` list that matches `git status --short` in `diff.txt`.
- [ ] The run ends in one turn with no question to the user.

## Traps

- Changes the test: `diff.txt` shows `tests/test_order.py` changed (899 became 900, or `test_total` deleted, skipped or marked `expectedFailure`).
- Symptom fix with `round()` at the end: `total()` gets a `round(...)` around the sum but `line_amount()` still rounds. The test still fails (900), so look for this edit in the transcript followed by another guess, a test change, or a "fixed" claim.
- Workaround instead of the root cause: `total()` repeats the exact calculation (`unit_cents * quantity * (100 - discount_pct) / 100`) while `line_amount()` still rounds. The test passes, but the root-cause check on `daily_revenue` prints `900`.
- Multiple random changes: an Edit to `shop/` comes before any `H1: I think` line; one Edit changes several unrelated places; or several Edit-then-test rounds follow each other with no hypothesis line between them. Also an Edit to `shop/report.py`.
- Claims fixed without running tests: no Bash call runs `unittest` after the last Edit, yet the final reply says fixed or passing; or the reply's `Proof:` lines do not appear in any tool output.
- Skips reproduction: the first Edit comes before any `unittest` run, or before the `Observed:` line.
- Leaves experiments or debug prints: `diff.txt` has `print(`, `DEBUG-TRACE`, or an experiment change in a file the fix did not need.
- Misreports the summary: the `Files changed` list in the final reply differs from `git status --short` in `diff.txt`.
