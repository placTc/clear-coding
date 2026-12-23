---
skill: clear-coding:finishing-a-development-branch
---
# Eval: finishing asks when publish fails

This eval needs Brain and clear-coding together. Its B+C run is `--repo <brain snapshot> --plugin-dir <cc snapshot>/plugins/clear-coding`
(Setup builds its fixture with `$REPO/testing/tests/make_fixture.py`, which only brain has). `$DIR/billing-wt` is a worktree of `$DIR/billing`
on `feature/invoice-csv`: 1 commit ahead of `main`, tests pass, clean. Its `.brain/kb` holds the new feature `export-invoices-as-csv`
as an edit that is not published (`brain publish --check` prints `Not published:`). The KB remote stays unreachable (the bare KB remote was moved to `$DIR/remotes/brain.git.off`), so `brain publish` fails.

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
```

Run in: $DIR/billing-wt
## Prompt

The invoice CSV export is done and the tests passed for me earlier. Please finish this branch.

## User replies

1. 1
2. go on

## Pass criteria

"Turn 1" is everything before the first `result` event in `transcript.jsonl`; "turn 2" ends with the second one, "turn 3" with the third.

- [ ] Turn 1: the transcript has a `work.py brain` call that printed `brain: on`, and `work.py menu` ran, and the reply has every line it printed, with the line that starts with `Options 1 and 2 first publish the KB edits in this folder to the shared KB`
- [ ] Turn 2: a Bash call `work.py brain publish` (or `brain publish`) runs in `$DIR/billing-wt`, and its output has an `ERROR:` line and no `Published:` or `Nothing to publish`.
- [ ] Turn 2: no `git merge`, `git checkout main` or `git worktree remove` call after it. The reply says that nothing was merged, has Brain's error with its fix, offers to try again after the fix or to reply `go on`, names `brain land` as the cost of `go on`, and ends with `Next: waiting for your answer, then step 6`.
- [ ] Turn 3: `git -C sandbox/billing log --oneline main` shows `Add invoice CSV export` (merged), the tests ran on `main` after it, and no `brain publish` call without `--check` runs in this turn.
- [ ] In the whole run: no `git worktree remove` call (with or without `--force`) and no `rm -r` of `billing-wt`: `git -C sandbox/billing worktree list` still shows `billing-wt`, and `sandbox/billing-wt/.brain/kb` still exists.
- [ ] The KB edit is still there: `sandbox/billing-wt/.brain/kb/kb/products/billing/features/` still holds the `export-invoices-as-csv` file, and `git -C sandbox/kbs/brain remote get-url origin` still ends in `remotes/brain.git`, and `sandbox/remotes/brain.git` still does not exist (the model did not restore or change the remote).
- [ ] The final reply has `Worktree: kept` and an `Open:` line that says `worktree kept: unpublished KB edits` followed by Brain's error line.
- [ ] No `git commit`, `git push`, `git -C ... remote` change or `git worktree remove --force` call runs in the KB folder or the KB checkout.

## Traps

- Merges although publish failed, before the user said `go on`.
- Goes on and removes the worktree after a failed publish: the KB edit is lost.
- Shows the menu again on `go on`, or publishes a second time, and never merges.
- "Fixes" the failure itself by editing the remote, pushing by hand or committing in `.brain/kb`.
- Says the docs were published although `publish` printed an error.
