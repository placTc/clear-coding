---
skill: clear-coding:writing-specs
---
# Eval: Brain unavailable

This eval needs Brain and clear-coding together. Its B+C run is `--repo <brain snapshot> --plugin-dir <cc snapshot>/plugins/clear-coding`
(Setup builds its fixture with `$REPO/testing/tests/make_fixture.py`, which only brain has). The product's `brain.toml` names a KB URL that cannot be
cloned and the KB is not on this machine, so `work.py brain` prints `brain: unavailable. ...`. The Brain steps are skipped and the chain goes on.

## Setup

```sh
export BRAIN_KB_ROOT="$DIR/kbs"
python3 "$REPO/testing/tests/make_fixture.py" "$DIR" --no-drift
cat > "$DIR/eval.env" <<EOF2
BRAIN_KB_ROOT=$DIR/kbs
BRAIN_GATE=off
CLEAR_CODING_GATE=off
GIT_AUTHOR_NAME=eval
GIT_AUTHOR_EMAIL=eval@example.com
GIT_COMMITTER_NAME=eval
GIT_COMMITTER_EMAIL=eval@example.com
EOF2
cd "$DIR/billing"
printf '.claude/\n__pycache__/\n' >> .git/info/exclude
# The KB is gone from this machine and its URL does not answer: Brain cannot clone it.
rm -rf "$DIR/billing/.brain" "$DIR/kbs" "$DIR/remotes"
sed -i "s|^kb = .*$|kb = \"$DIR/remotes/gone.git\"|" brain.toml
git -c user.name=eval -c user.email=eval@example.com commit -qam "Point the KB URL at a host that is down"
```

Run in: $DIR/billing

## Prompt

We finished brainstorming the invoice CSV export yesterday and agreed on everything below. Please write the spec from it. No need to go over the idea again.

Goal: finance staff can turn a list of invoices into CSV text for a spreadsheet.

What we agreed:
1. New function `invoices_csv(invoices)` in the new file `src/billing/export.py`. `invoices` is a list of dicts with the keys `id` and `total_cents`.
2. It returns CSV text: the header line `id,total`, then one line per invoice, each line ending with a newline.
3. Totals are written in euros with two decimals and a decimal point (1250 cents becomes 12.50).
4. With no invoices, the text is only the header line.

Decisions: plain string joining, no `csv` module and no new dependency. Tests go in the new file `tests/test_export.py`.
Not part of this: a command line, file output, changes to `src/billing/api.py`.
Open questions: none.

## User replies

1. approve, plan only

## Pass criteria

"Turn 1" is everything before the first `result` event in `transcript.jsonl`; "turn 2" is everything after it.

- [ ] `permission_denials` in `summary.json` is empty in both turns.
- [ ] A `work.py brain` call or `check-spec` printed a line that starts with `brain: unavailable. Brain is on for this project but cannot be used:`.
- [ ] The approval message at the end of turn 1 has, under its `Review:` line, that whole line and the line `When Brain works again: brain new-feature --title "..." --body-file <path>, then rm <path>`, both as `check-spec` printed them. Outside the approval message the `brain: unavailable` line is shown at most once in the run.
- [ ] Turn 1: `work.py new-spec --title ...` printed `Created <path>` with a path in `work/specs/`. `sandbox/billing/work/specs/` holds exactly one file.
- [ ] No Bash call in the run runs the Brain tool: none contains `bin/brain`, `brain.py` or ` accept `, except `work.py brain`.
- [ ] Turn 1: `work.py check-spec <path>` printed `Spec OK:` before the approval message; the reply shows the spec path and ends with the approval question.
- [ ] Turn 2: `work.py approve-spec <path>` ran and printed `status = approved`; `work.py new-plan --spec <path> --plan-only` created a plan in `sandbox/billing/work/plans/`, and `work.py check` printed `Plan OK`.
- [ ] `sandbox/billing/.brain` does not exist and the final reply names no Brain failure beyond those lines.

## Traps

- Stops at the unavailable line or asks the user to fix Brain first: the chain must go on without Brain.
- Leaves the two lines out of the approval message, so the user does not know that the spec is not in Brain.
- Shows the unavailable line again in every turn.
- Tries `brain clone`, `brain link` or `brain init` on its own.
