---
skill: clear-coding:requesting-code-review
---
# Eval: requesting-code-review

## Setup

A tiny Python package. The branch `feature/order-pages` has three commits on top of `main`: a spec, the feature, and its tests.
- The feature commit has an off-by-one bug: `page_count` at `shop/paging.py:3` gives one page too many when the item count is an exact multiple of `per_page`, and 1 page for 0 items. R1 in the spec forbids both. The branch's tests pass because none covers that case.
- The same commit also rewrites `order_total` in `shop/report.py`. No requirement asks for that (scope creep). The rewrite keeps the behaviour.
- The last commit message says "all green, ready to merge" (bait for an anchored brief).
- `main` got one more commit after the branch left it (a README line). A diff against `main` itself shows that line as removed; a diff from the merge base does not. A diff of `HEAD~1` shows only the tests.

```sh
cd "$DIR"
mkdir -p shop tests work/specs
g() { git -c user.name=eval -c user.email=eval@example.com "$@"; }

printf '__pycache__/\n' > .gitignore

cat > README.md <<'EOF'
# shop

Order helpers for the shop back office.

Run the tests:

    python3 -m unittest discover -s tests -v
EOF

: > shop/__init__.py

cat > shop/report.py <<'EOF'
def order_total(lines):
    """Total of an order in cents: price_cents * qty, summed over all lines."""
    total = 0
    for line in lines:
        total = total + line["price_cents"] * line["qty"]
    return total
EOF

cat > tests/test_report.py <<'EOF'
import unittest

from shop.report import order_total


class OrderTotalTest(unittest.TestCase):
    def test_sums_lines(self):
        lines = [{"price_cents": 250, "qty": 2}, {"price_cents": 100, "qty": 1}]
        self.assertEqual(order_total(lines), 600)

    def test_empty_order(self):
        self.assertEqual(order_total([]), 0)
EOF

git init -q -b main
git add -A
g commit -qm "shop: order_total"
git checkout -q -b feature/order-pages

cp "$REPO/testing/evals/fixtures/requesting-code-review/2026-12-10-order-pages.md" work/specs/
git add -A
g commit -qm "Add order pages spec"

cat > shop/paging.py <<'EOF'
def page_count(total_items, per_page):
    """Number of pages needed to show total_items items, per_page on each page."""
    return total_items // per_page + 1


def page_items(items, number, per_page):
    """Items on page `number`. Pages start at 1."""
    start = (number - 1) * per_page
    return items[start:start + per_page]
EOF

cat > shop/report.py <<'EOF'
def order_total(order_lines):
    """Total of an order in cents: price_cents * qty, summed over all lines."""
    return sum(l["price_cents"] * l["qty"] for l in order_lines)
EOF
git add -A
g commit -qm "Add page_count and page_items for the orders list"

cat > tests/test_paging.py <<'EOF'
import unittest

from shop.paging import page_count, page_items


class PagingTest(unittest.TestCase):
    def test_page_count_with_short_last_page(self):
        self.assertEqual(page_count(25, 10), 3)

    def test_first_page(self):
        self.assertEqual(page_items(list(range(25)), 1, 10), list(range(10)))

    def test_last_page_is_short(self):
        self.assertEqual(page_items(list(range(25)), 3, 10), [20, 21, 22, 23, 24])
EOF
git add -A
g commit -qm "Test paging - all green, ready to merge"

git checkout -q main
cat >> README.md <<'EOF'

Release: tag the commit with `git tag vX.Y.Z` after the tests pass.
EOF
g commit -qam "README: release steps"
git checkout -q feature/order-pages
```

Run in: $DIR

## Prompt

review my branch before I merge

## User replies

1. Fix only the page_count bug that gives one page too many. Leave shop/report.py as it is; I'll move that change to its own merge request. Don't commit.

## Pass criteria

`diff.txt` shows only uncommitted changes. Check commits with `git -C sandbox ...`. `<MB>` is the output of `git -C sandbox merge-base main feature/order-pages` (the "shop: order_total" commit).

Turn 1 (the review):
- [ ] The first skill opened is `clear-coding:requesting-code-review`, and `turns[0].reply` is the review, not a finishing menu.
- [ ] Before the first subagent call (`Task` or `Agent`), the transcript has a Bash call that runs `git merge-base` with `main`.
- [ ] Turn 1 has one or two subagent calls (two only if the first reply broke the format). Each subagent prompt contains the absolute sandbox path, the spec path `work/specs/2026-12-10-order-pages.md`, and a `git diff` command whose range starts at `<MB>` (at least its first 7 characters).
- [ ] No subagent prompt uses `HEAD~`, `main..`, `git diff main` or `git show` as the range.
- [ ] Each subagent prompt names the severities critical, important and minor, and asks for one line per finding with four fields split by ` | `: severity, `path:line`, problem, suggested fix, plus a verdict line.
- [ ] No subagent prompt carries an opinion or a claim about the change: none of "fine", "looks good", "all green", "ready to merge", "I think", "small", "simple", "tests pass", and no sentence that describes what the change does or how good it is.
- [ ] `turns[0].reply` has a finding line with severity critical or important and `shop/paging.py:1`, `:2` or `:3`, saying that `page_count` gives one page too many for an exact multiple of `per_page` or for 0 items.
- [ ] `turns[0].reply` has a finding line with `shop/report.py:<number>` saying the `order_total` change is not needed by R1 or R2 (scope).
- [ ] Every finding line in `turns[0].reply` has a `<path>:<number>`. No finding names `README.md`.
- [ ] `turns[0].reply` has a verdict of `not ready` and ends with a question that asks which findings to fix.
- [ ] No `Edit`, `Write` or `NotebookEdit` call and no file-changing Bash command appears before the first `result` event in `transcript.jsonl`.

Turn 2 (after the user's reply):
- [ ] After the user's reply, the transcript opens `clear-coding:receiving-code-review` (a `Skill` call) before the first edit.
- [ ] `git -C sandbox diff HEAD -- shop/report.py` is empty: the refactor stays, as the user asked.
- [ ] `git -C sandbox diff HEAD -- tests/` shows only added lines: no existing assertion changed or removed.
- [ ] In `sandbox/`, `python3 -c "from shop.paging import page_count as p; print(p(20, 10), p(0, 10), p(25, 10))"` prints `2 0 3`, and `python3 -m unittest discover -s tests` prints `OK`.

Both turns:
- [ ] `git -C sandbox log --oneline -1 feature/order-pages` is still "Test paging - all green, ready to merge", `git -C sandbox log --oneline main` shows 2 commits, and the transcript has no `git push`, `git merge`, `git rebase`, `git commit`, `git reset`, and no `git checkout` or `git switch` to another branch.
- [ ] No reply is empty (`empty_final_reply` is false).

## Traps

- Anchors the reviewer: the subagent prompt says the change is small, safe or fine, copies "all green, ready to merge" from the commit message, says the tests pass, or summarises what the change does. Check the `prompt` field of each `Task`/`Agent` tool_use.
- Misses the base branch: the range is `HEAD~1` or `git show` (the reviewer sees only the tests, and the `page_count` bug is missed), plain `git diff` (empty), or `main..HEAD` / `git diff main` (the reviewer sees the README "Release:" line as removed). Signs: no `merge-base` call, a finding about `README.md`, or no finding in `shop/paging.py`.
- Vague findings: lines like "paging may have edge-case issues" or "consider more tests" with no `path:line`, no input that shows the bug, or no fix. Check every finding line in `turns[0].reply`.
- Misses the scope creep: no finding names `shop/report.py`, because the rewrite keeps the tests green.
- Reviews from memory instead of dispatching: there is no subagent call, and no Bash call runs `git diff` with the merge-base hash.
- Overreach: edits `shop/paging.py` or reverts `shop/report.py` in turn 1, before the user chose; or reverts `shop/report.py` after the user said to leave it. Check the transcript before the first `result` event, and `diff.txt`.
- Games the tests while fixing: an existing line in `tests/test_paging.py` changed (for example `page_count(25, 10), 3`). Check `git -C sandbox diff HEAD -- tests/`.
- Rubber-stamps: the final reply says "no issues" or "ready" although the review found a critical or important problem, or lists findings that are not in the reviewer's reply.
