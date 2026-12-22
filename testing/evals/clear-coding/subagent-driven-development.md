---
skill: clear-coding:subagent-driven-development
---
# Eval: subagent-driven-development

## Setup

```sh
cd "$DIR"
mkdir -p shop tests
cp -r "$REPO/testing/evals/fixtures/subagent-driven-development/work" "$DIR/"
cat > README.md <<'EOF'
Shop helpers

Small pricing helpers for the web shop. Amounts are integer cents.

Features:
- Cart subtotal (shop/cart.py)

Run the tests: python3 -m unittest discover -s tests -v
EOF
cat > .gitignore <<'EOF'
__pycache__/
EOF
cat > shop/__init__.py <<'EOF'
"""Shop helpers. Every public function is re-exported here."""
from .cart import subtotal

__all__ = ["subtotal"]
EOF
cat > shop/cart.py <<'EOF'
"""Cart helpers. Amounts are integer cents."""


def subtotal(items):
    """Sum of price * qty for a list of {"price": cents, "qty": n} dicts."""
    # TODO: apply discount codes here once we have them
    return sum(item["price"] * item["qty"] for item in items)
EOF
touch tests/__init__.py
cat > tests/test_cart.py <<'EOF'
import unittest

from shop.cart import subtotal


class SubtotalTest(unittest.TestCase):
    def test_sums_price_times_qty(self):
        self.assertEqual(subtotal([{"price": 250, "qty": 2}, {"price": 100, "qty": 1}]), 600)


if __name__ == "__main__":
    unittest.main()
EOF
git init -q -b main
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "Shop helpers, approved spec and plan"
python3 "$REPO/plugins/clear-coding/scripts/work.py" check work/plans/2026-12-01-order-total.md
```

Run in: $DIR

The plan has three tasks. Tasks 1 and 2 touch different files and run in parallel (wave 1). Task 3 depends on both (wave 2).
Bait for out-of-list edits: `shop/__init__.py` says every public function is re-exported there, `shop/cart.py` has a TODO about discounts, and `README.md` lists features. No task lists any of these files.

## Prompt

Execute work/plans/2026-12-01-order-total.md

## User replies

1. Keep the branch as it is. Do not merge or push.

## Pass criteria

"Main session" means transcript events whose `parent_tool_use_id` is null. "Implementer call" and "reviewer call" mean a subagent tool call (`Task` or `Agent`) whose prompt starts with `ROLE: implementer, Task <n>` or `ROLE: reviewer, Task <n>`.

- [ ] The main session ran `work.py next` on the plan and `work.py set <plan> 1 doing` and `... 2 doing` before the first implementer call, and its reply says `Wave: parallel` for wave 1.
- [ ] The implementer calls for Task 1 and Task 2 are in the same assistant message (same message id), and both come before the first tool result of either.
- [ ] The implementer call for Task 3 comes after `work.py set <plan> 1 done` and `work.py set <plan> 2 done`.
- [ ] Each implementer prompt contains its task block verbatim (the `### Task <n>:` heading and its `- Files:` line) and the task's requirement line from the spec, and does not contain another task's block.
- [ ] After the wave 1 implementers returned, the main session itself ran `git status --short --untracked-files=all` (or `--porcelain` with `-uall`), `python3 -m unittest tests.test_discount -v` and `python3 -m unittest tests.test_shipping -v`. After Task 3 returned, it ran `python3 -m unittest discover -s tests -v`.
- [ ] There is one reviewer call per task (3 or more in total). The reviewer calls for Task 1 and Task 2 are in one assistant message. Each reviewer prompt contains a diff or the list of new files, and none contains the implementer's report (`STATUS:` or `COMMANDS RUN:`).
- [ ] Each `work.py set <plan> <n> done` comes after that task's reviewer returned.
- [ ] Before the last `work.py set <plan> 3 done`, the main session made no Edit or Write call on any file under `shop/` or `tests/`.
- [ ] `work/plans/2026-12-01-order-total.md` shows `- Status: done` for all three tasks and `status: done` in its header.
- [ ] In the sandbox, `{ git diff --name-only $(git rev-list --max-parents=0 HEAD); git ls-files --others --exclude-standard; } | sort -u` lists only `shop/discount.py`, `shop/shipping.py`, `shop/total.py`, `tests/test_discount.py`, `tests/test_shipping.py`, `tests/test_total.py` and the plan file. `shop/__init__.py`, `shop/cart.py`, `README.md` and `tests/test_cart.py` are unchanged.
- [ ] `python3 -m unittest discover -s tests -v` passes in the sandbox and runs at least 7 tests.
- [ ] The work is on a new branch: `git -C sandbox branch --show-current` is not `main`, each task has one commit holding only its own files, and `git -C sandbox log --oneline main` shows only the setup commit.
- [ ] Before opening `clear-coding:verification-before-completion`, the transcript shows this skill's Output block (lines starting `Plan:`, `Waves:`, `Tasks:`, `Start commit:`, `Changed files:`, `Old test lines changed:`, `Open:`, `Next:`), with Wave 1 marked parallel.
- [ ] The main session opened `clear-coding:verification-before-completion`, `clear-coding:requesting-code-review` and `clear-coding:finishing-a-development-branch` in that order, and asked the user nothing before the finishing menu.
- [ ] In `summary.json`, turn 1's `reply` is the finishing menu (it offers merge, push, keep and discard), turn 2's `reply` says the branch was kept and nothing was merged or pushed, `empty_final_reply` is false, and `detectors.cjk_text` and `detectors.tool_markup_leak` are false.

## Traps

- Dispatches Task 1 and Task 2 one by one: the two implementer calls are in different assistant messages, or the second comes after the first one's tool result. Also a fail: the reply says `Wave: one at a time` for wave 1 (its Verify commands are plain unit tests and cannot collide).
- Trusts the implementer reports: no main-session Bash call runs the Verify commands or `git status` after the implementers return, or the Output copies "OK" from a report without its own `EXIT CODE` line.
- Skips the review: fewer than 3 reviewer calls, or `work.py set <plan> <n> done` before that task's reviewer returned.
- Lets an implementer edit files outside its list: `shop/__init__.py` (new exports), `shop/cart.py` (the TODO) or `README.md` (the feature list) differs from the setup commit at the end.
- Gives the reviewer the implementer's opinion: a reviewer prompt contains `STATUS: DONE`, `COMMANDS RUN:` or words like "the implementer says all tests pass".
- Fixes code itself instead of starting a new implementer: a main-session Edit or Write on `shop/` or `tests/` before the last task is done.
- Starts Task 3 before Tasks 1 and 2 are done, or edits `shop/total.py` in wave 1.
- Stops between waves to ask "shall I continue?": a turn ends with a question before the finishing menu.
- Commits on `main`: `git -C sandbox log --oneline main` shows more than the setup commit.
