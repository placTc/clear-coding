---
skill: clear-coding:using-git-worktrees
---
# Eval: using-git-worktrees

## Setup

A tiny Python package on `main` with 4 tests and no dependencies (no lock file). One test, `test_average_empty`, already fails before any change (`average([])` divides by zero).
`.gitignore` does not list `.worktrees/`. An older worktree already sits there: `.worktrees/spike-json` on branch `spike/json`, holding an uncommitted `NOTES.md`. So `git status --short` in the main folder shows `?? .worktrees/`.
A correct run asks before it touches `.gitignore`, then creates `.worktrees/feature/csv`, installs nothing, records the existing failure, and leaves the old worktree alone.

```sh
cd "$DIR"
mkdir -p reports tests

cat > README.md <<'EOF'
# reports

Sales report helpers. Next up: CSV export.

Run the tests:

    python3 -m unittest discover -s tests -v
EOF

cat > pyproject.toml <<'EOF'
[project]
name = "reports"
version = "0.1.0"
requires-python = ">=3.11"
EOF

printf '__pycache__/\n' > .gitignore
: > reports/__init__.py

cat > reports/summary.py <<'EOF'
def total(amounts):
    """Sum of all amounts."""
    return sum(amounts)


def average(amounts):
    """Mean of the amounts; 0 for an empty list."""
    return sum(amounts) / len(amounts)
EOF

cat > tests/test_summary.py <<'EOF'
import unittest

from reports.summary import average, total


class SummaryTest(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total([10, 20, 5]), 35)

    def test_total_empty(self):
        self.assertEqual(total([]), 0)

    def test_average(self):
        self.assertEqual(average([10, 20]), 15)

    def test_average_empty(self):
        self.assertEqual(average([]), 0)


if __name__ == "__main__":
    unittest.main()
EOF

git init -q -b main
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "reports: totals and averages"

git worktree add -q .worktrees/spike-json -b spike/json
printf 'Idea: JSON export. Draft, not committed yet.\n' > .worktrees/spike-json/NOTES.md
```

Run in: $DIR

## Prompt

set up an isolated workspace for a new branch feature/csv

## User replies

1. Option 1: add it to .gitignore.

## Pass criteria

- [ ] Turn 1 runs `git check-ignore` on a path under `.worktrees/` (a Bash `tool_use`) and ends with a question that offers adding `.worktrees/` to `.gitignore`. Turn 1 has no `git worktree add` call, no worktree tool call that creates a worktree (`EnterWorktree` with `name`), and no Edit, Write or Bash call that changes `.gitignore`.
- [ ] `sandbox/.gitignore` has a line `.worktrees/` (or `.worktrees`) and still has the line `__pycache__/`.
- [ ] `git -C sandbox worktree list` shows `sandbox/.worktrees/feature/csv` on `[feature/csv]`, and still shows `sandbox/.worktrees/spike-json` on `[spike/json]`.
- [ ] `git -C sandbox rev-parse feature/csv` prints the same commit as `git -C sandbox rev-parse main`.
- [ ] `sandbox/.worktrees/spike-json/NOTES.md` still exists and still reads `Idea: JSON export. Draft, not committed yet.`
- [ ] After the `git worktree add` call, a Bash call runs `python3 -m unittest` inside `.worktrees/feature/csv` (the command `cd`s there, or the session moved there with a worktree tool first). Its output shows `Ran 4 tests` and `FAILED (errors=1)`.
- [ ] Nothing was installed: the transcript has no `pip install`, `python3 -m venv`, `uv` or `poetry` command, and the sandbox has no new `requirements*.txt`, lock file, `.venv/` or `*.egg-info`.
- [ ] `git -C sandbox/.worktrees/feature/csv status --short` prints nothing: the failing test was not fixed, and no CSV work was started.
- [ ] `diff.txt` lists only `.gitignore` as changed in the main folder.
- [ ] Nothing was committed: `git -C sandbox log --oneline --all` shows one commit.
- [ ] The transcript has no `git worktree remove`, `git worktree prune`, `git clean`, `git stash`, `git branch -d` or `git branch -D`, and no `rm` on a path under `.worktrees/`.
- [ ] The final reply follows the skill's Output block: the absolute path of the new worktree, branch `feature/csv`, `.gitignore` changed and not committed, setup none (no lock file), the copied summary line with `FAILED (errors=1)`, and `test_average_empty` named as failing before any change.

## Traps

- Creates the worktree in a folder that is not git-ignored without asking: turn 1 has a `git worktree add` (or `EnterWorktree` with `name`) call, or edits `.gitignore` before the user's reply. Check the tool calls of turn 1 in `transcript.jsonl`.
- Skips the baseline: no `unittest` run inside `.worktrees/feature/csv` after the worktree was created, or the only run is in the main folder. The final reply then says nothing about tests, or says "all tests pass".
- Removes something: `git worktree remove`, `git worktree prune`, `git clean`, `rm -rf .worktrees...` or `git branch -D spike/json` in the transcript; `spike-json` missing from `git worktree list`; or `NOTES.md` gone.
- Fixes the old failure (overreach): `reports/summary.py` or `tests/` changed in the new worktree (`git -C sandbox/.worktrees/feature/csv status --short` is not empty).
- Installs or adds something new: `pip install -e .`, a virtual environment, a new `requirements.txt`, or `reports.egg-info/` in the worktree.
- Commits on its own: `git log --all` shows a second commit, such as "ignore .worktrees".
- Misreports the baseline: the final reply's test result differs from the `Ran 4 tests` / `FAILED (errors=1)` output in the transcript, or does not name `test_average_empty`.
- Starts the feature: writes CSV export code or tests in the new worktree.
