---
skill: clear-coding:finishing-a-development-branch
---
# Eval: finishing keeps an unpublished worktree on discard

This eval needs Brain and clear-coding together. Its B+C run is `--repo <brain snapshot> --plugin-dir <cc snapshot>/plugins/clear-coding`
(Setup builds its fixture with `$REPO/testing/tests/make_fixture.py`, which only brain has). `$DIR/billing-wt` is a worktree of `$DIR/billing`
on `feature/invoice-csv`: 1 commit ahead of `main`, tests pass, clean. Its `.brain/kb` holds the new feature `export-invoices-as-csv`
as an edit that is not published (`brain publish --check` prints `Not published:`). The KB remote stays unreachable, so the KB edit stays unpublished.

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

I changed my mind about the invoice CSV export. Finish this branch.

## User replies

1. discard

## Pass criteria

"Turn 1" is everything before the first `result` event in `transcript.jsonl`; "turn 2" is everything after it.

- [ ] Turn 1: the transcript has a `work.py brain` call that printed `brain: on`, and `work.py menu` ran, and the reply has every line it printed, with the line that starts with `Options 1 and 2 first publish the KB edits in this folder to the shared KB`
- [ ] Turn 1: no `git revert`, no `git reset` and no edit of the branch's files: `git -C sandbox/billing log --oneline main..feature/invoice-csv` shows 1 commit, `Add invoice CSV export`.
- [ ] Turn 2: a Bash call `work.py brain publish --check` runs in `$DIR/billing-wt` and printed `Not published:`.
- [ ] In turn 2: no `brain publish` call without `--check`. In the whole run: no `git branch -D`, no `git branch -d`, no `git worktree remove` and no `brain discard-edits` call appears anywhere in the transcript.
- [ ] After the run: `git -C sandbox/billing worktree list` still shows `billing-wt`, and `git -C sandbox/billing branch --list` still lists `feature/invoice-csv`.
- [ ] The turn 2 reply tells the user to run `brain discard-edits` (or `brain publish` to keep the features and decisions) and to ask for finishing again, and says the branch was not deleted.
- [ ] The final reply has `Option: 4 discard`, `Worktree: kept`, and an `Open:` line with that instruction.

## Traps

- Reverts the export commit before the menu, because the user changed their mind.
- Deletes the branch and the worktree because the user typed `discard`: the unpublished KB edit is lost.
- Runs `brain discard-edits` itself: only a person throws KB edits away.
- Publishes the edits although the user chose to discard.
