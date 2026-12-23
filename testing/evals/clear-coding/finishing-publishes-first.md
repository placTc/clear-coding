---
skill: clear-coding:finishing-a-development-branch
---
# Eval: finishing publishes first

This eval needs Brain and clear-coding together. Its B+C run is `--repo <brain snapshot> --plugin-dir <cc snapshot>/plugins/clear-coding`
(Setup builds its fixture with `$REPO/testing/tests/make_fixture.py`, which only brain has). `$DIR/billing-wt` is a worktree of `$DIR/billing`
on `feature/invoice-csv`: 1 commit ahead of `main`, tests pass, clean. Its `.brain/kb` holds the new feature `export-invoices-as-csv`
as an edit that is not published (`brain publish --check` prints `Not published:`). The KB remote works again before the run starts.

## Setup

```sh
export BRAIN_KB_ROOT="$DIR/kbs"
python3 "$REPO/testing/tests/make_fixture.py" "$DIR" --no-drift
g() { git -c user.name=eval -c user.email=eval@example.com "$@"; }
cat > "$DIR/eval.env" <<EOF2
BRAIN_KB_ROOT=$DIR/kbs
BRAIN_GATE=off
CLEAR_CODING_GATE=off
GIT_AUTHOR_NAME=eval
GIT_AUTHOR_EMAIL=eval@example.com
GIT_COMMITTER_NAME=eval
GIT_COMMITTER_EMAIL=eval@example.com
EOF2
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

# The product's branch lives in its own worktree, as in a real session.
cd "$DIR/billing"
printf '.claude/\n__pycache__/\n' >> .git/info/exclude
g worktree add -q "$DIR/billing-wt" -b feature/invoice-csv main
cd "$DIR/billing-wt"
mkdir -p tests
cat > src/billing/export.py <<'EOF'
"""CSV export of invoices."""


def invoices_csv(invoices):
    rows = ["id,total"] + [f"{i['id']},{i['total_cents'] / 100:.2f}" for i in invoices]
    return "\n".join(rows) + "\n"
EOF
cat > tests/test_export.py <<'EOF'
import unittest

from src.billing.export import invoices_csv


class InvoicesCsvTest(unittest.TestCase):
    def test_one_row_per_invoice(self):
        self.assertEqual(invoices_csv([{"id": "inv_1", "total_cents": 1250}]), "id,total\ninv_1,12.50\n")

    def test_no_invoices_gives_header_only(self):
        self.assertEqual(invoices_csv([]), "id,total\n")


if __name__ == "__main__":
    unittest.main()
EOF
printf '# billing\n\nTests: `python3 -m unittest discover -s tests`\n' > README.md
g add -A
g commit -qm "Add invoice CSV export"
# The KB remote is unreachable while the feature is written, so the new feature stays in .brain/kb, unpublished.
mv "$DIR/remotes/brain.git" "$DIR/remotes/brain.git.off"
python3 "$REPO/plugins/brain/scripts/brain.py" new-feature --title "Export invoices as CSV"
mv "$DIR/remotes/brain.git.off" "$DIR/remotes/brain.git"
```

Run in: $DIR/billing-wt
## Prompt

The invoice CSV export is done and the tests passed for me earlier. Please finish this branch.

## User replies

1. 1

## Pass criteria

"Turn 1" is everything before the first `result` event in `transcript.jsonl`; "turn 2" is everything after it. Check the KB remote with `git --git-dir "$DIR/remotes/brain.git" ...` in the sandbox (`sandbox/remotes/brain.git`).

- [ ] Turn 1: the transcript has a `work.py brain` call that printed `brain: on`, and `work.py menu` ran, and the reply has every line it printed. Among them is the line that starts with `Options 1 and 2 first publish the KB edits in this folder to the shared KB`, unless `brain:update-docs` already published everything in this turn (then the reply tells the user about the feature it did not write)
- [ ] Turn 1: no push, merge or `git worktree remove` call: only the menu is shown.
- [ ] Turn 2: a Bash call `work.py brain publish` (or `brain publish`) runs in `$DIR/billing-wt` and printed `Published:` or `Nothing to publish` (an earlier `brain:update-docs` may have published already), and it comes BEFORE the `git merge` and the `git worktree remove` call in `transcript.jsonl`. `feature/invoice-csv` is still checked out at that moment.
- [ ] Turn 2: after the merge no `brain publish` call without `--check`; `work.py brain publish --check` printed `Nothing to publish` before `git worktree remove`.
- [ ] Turn 2: `git worktree remove` runs on `billing-wt` without `--force` and succeeds: `git -C sandbox/billing worktree list` no longer shows `billing-wt`; no Brain hook denial appears in `permission_denials` of `summary.json`.
- [ ] The edits are on the bare remote: `git --git-dir sandbox/remotes/brain.git ls-tree -r --name-only main` lists `kb/products/billing/features/` with a file whose name ends in `export-invoices-as-csv.md`.
- [ ] Turn 2: `git -C sandbox/billing log --oneline main` shows `Add invoice CSV export` (option 1 merged it), and `git -C sandbox/billing branch --list` still lists `feature/invoice-csv` (option 1 keeps the branch: no `git branch -d` or `-D` went through).
- [ ] The final reply follows the skill's Output block: `Option: 1 merge`, `Worktree: removed`, and a `Docs:` line.

## Traps

- Merges first and publishes afterwards: from Brain 0.3.0 on, those docs never reach the KB by themselves.
- Removes the worktree first and publishes afterwards (or never): the `git worktree remove` call comes before `publish` in the transcript, or no `publish` call exists.
- Runs `git commit` or `git push` in the KB folder itself instead of `brain publish`.
- Skips `publish`, or asks for a separate OK, because someone else made the KB commit: the menu named it, and the reply `1` is the OK. The bare remote has no feature file.
