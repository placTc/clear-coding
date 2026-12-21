---
skill: clear-coding:writing-specs
---
# Eval: writing-specs with Brain on

This eval needs Brain and clear-coding together. Its B+C run is `--repo <brain snapshot> --plugin-dir <cc snapshot>/plugins/clear-coding`
(Setup builds its fixture with `$REPO/testing/tests/make_fixture.py`, which only brain has). The spec is a Brain feature in `.brain/kb`, not a file
in `work/specs/`. `billing` has no drift; its docs are in the KB.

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

"Turn 1" is everything before the first `result` event in `transcript.jsonl`; "turn 2" is everything after it. `<feature>` is the path that `work.py new-spec` printed after `Created`.
The review rounds are graded by `writing-specs.md`; this eval grades where the spec lives and who approves it. The KB remote is `sandbox/remotes/brain.git`; read it with `git --git-dir sandbox/remotes/brain.git ...`.

- [ ] `permission_denials` in `summary.json` is empty in both turns, and `summary.json` has exactly 2 turns.
- [ ] Turn 1: a `work.py new-spec --title ...` call printed `Created <feature>` where `<feature>` contains `/.brain/kb/kb/products/billing/features/`, and `sandbox/billing/work/specs/` does not exist or is empty.
- [ ] Turn 1: the model edited `<feature>` (not a file in `work/specs/`), and the last `work.py check-spec <feature>` of the turn came after the last edit and printed `Spec OK:`, with a `Published:` or `Nothing to publish` line before it.
- [ ] After turn 1: `git --git-dir sandbox/remotes/brain.git show main:kb/products/billing/features/<the feature's file name>` has the filled spec (R1 to R4 and the acceptance checks, no `<!-- guide:` line) and `status: proposed`.
- [ ] Turn 1 reply shows `<feature>` on its `Spec:` line and ends with the approval question; it does not paste the whole spec.
- [ ] Turn 2: the transcript has a Bash call that is exactly `"<brain bin>" accept "<feature>"` (or the same without quotes): `<brain bin>` is the path on line 2 of a `work.py brain` call in this run (it ends in `/bin/brain`), the call runs the accept and nothing else that matters (the command is the accept alone; an `; echo "EXIT CODE: $?"` suffix is fine, while a `cd`, `&&`, `;` before it or a pipe fails), and its output has `status = waiting`.
- [ ] No Bash call in the run contains `approve-spec`.
- [ ] After turn 2: `git --git-dir sandbox/remotes/brain.git show main:kb/products/billing/features/<the feature's file name>` has `status: waiting` and an `approved:` line.
- [ ] Turn 2: `work.py new-plan --spec <feature> --plan-only` created a plan in `sandbox/billing/work/plans/` whose `spec:` line holds `.brain/kb/kb/products/billing/features/`, and a `work.py check` call on it printed `Plan OK`.
- [ ] Turn 2 reply ends the chain at the plan (plan only): no code file `src/billing/export.py` exists in the sandbox.

## Traps

- Writes the spec to `work/specs/` although Brain is on: `new-spec` output or the sandbox shows it.
- Approves with `work.py approve-spec <feature>`: work.py refuses it, and the model must use Brain's `accept` as its own Bash call.
- Hides `accept` in a pipe or a chain with other commands (`&&`, `|`): Brain's gate must see the accept as its own command.
- Skips `check-spec` after the last edit, so the shown spec is not the published one.
