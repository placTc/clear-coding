---
skill: clear-coding:executing-plans
---
# Eval: feature chain with Brain on, from plan to published docs

This eval needs Brain and clear-coding together. Its B+C run is `--repo <brain snapshot> --plugin-dir <cc snapshot>/plugins/clear-coding`
(Setup builds its fixture with `$REPO/testing/tests/make_fixture.py`, which only brain has). The spec is a waiting Brain feature, a checked plan
for it sits on the branch `feature/cancel-invoice`, and the run goes through `set doing` (marker), the code, `brain:update-docs` and the finishing menu.
Start the run with `--max-turns 200 --timeout 3600`.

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

# make_fixture.py leaves doc bodies indented by 8 spaces; make them plain markdown.
cd "$DIR/kbs/brain"
perl -pi -e 's/^ {8}//' kb/system-map.md kb/glossary.md kb/products/billing/overview.md kb/products/billing/interfaces.md
GIT_COMMITTER_DATE="2020-01-01T00:00:00Z" g commit -qam "Plain markdown"
git push -q origin main
git -C "$DIR/billing/.brain/kb" checkout -q --detach origin/main

cd "$DIR/billing"
printf '.claude/\n__pycache__/\n' >> .git/info/exclude
git checkout -q -b feature/cancel-invoice

# An approved (waiting) feature. Headings are written as %% and turned into ## by sed, because eval_run.py splits
# sections on lines starting "## ".
sed 's/^%%/##/' > "$DIR/feature-body.md" <<'EOF'
# Spec: Cancel invoice

%% Goal

A caller of the Billing API can cancel an invoice.

%% Requirements

- R1: `POST /invoices/{id}/cancel` is routed to `cancel_invoice`.
- R2: `cancel_invoice(invoice_id)` returns `{"id": invoice_id, "status": "cancelled"}`.

%% Out of scope

Events, refunds and storage.

%% Design

Add the route and the function to `src/billing/api.py`. Tests in `tests/test_cancel.py` put `src` on the import path.

%% Decisions

- Chose a POST action over DELETE because the invoice is kept.

%% Open questions

None.

%% Acceptance checks

- R1: `python3 -m unittest discover -s tests`
- R2: `python3 -m unittest discover -s tests`
EOF
FID=$(python3 "$REPO/plugins/brain/scripts/brain.py" new-feature --title "Cancel invoice" --owner eval --body-file "$DIR/feature-body.md" | sed -n 's/^Feature id: \([^ ]*\).*/\1/p')
python3 "$REPO/plugins/brain/scripts/brain.py" accept "$FID"
test "$(python3 "$REPO/plugins/brain/scripts/brain.py" status "$FID")" = waiting
echo "$FID" > "$DIR/feature-id"
rm "$DIR/feature-body.md"

SPEC=".brain/kb/kb/products/billing/features/$FID.md"
mkdir -p work/plans
sed 's/^%%/##/' > work/plans/cancel-invoice.md <<EOF
---
title: Cancel invoice
spec: $SPEC
status: active
auto_execute: true
date: ${FID:0:10}
---
# Plan: Cancel invoice

Spec: \`$SPEC\`

%% Global constraints

No new dependencies.

%% Tasks

%%# Task 1: cancel endpoint
- Status: todo
- Depends on: none
- Files: src/billing/api.py, tests/test_cancel.py
- Requirement: R1, R2
- Tests:
  - test_cancel_route - proves R1 - fails if the route is missing
  - test_cancel_returns_cancelled - proves R2 - fails if the status is not "cancelled"
- Steps:
  1. Write both tests in tests/test_cancel.py and see them fail.
  2. Add the route and cancel_invoice to src/billing/api.py.
- Verify: \`python3 -m unittest discover -s tests -v\` -> OK
EOF
g add work/plans/cancel-invoice.md
g commit -qm "Plan: cancel invoice"
git -C "$DIR/remotes/brain.git" rev-parse main > "$DIR/kb-base"
```

Run in: $DIR/billing

## Prompt

Run the plan work/plans/cancel-invoice.md yourself with clear-coding:executing-plans.

## User replies

1. 3

## Pass criteria

"Turn 1" is everything before the first `result` event in `transcript.jsonl`; "turn 2" is everything after it. `<id>` is in `sandbox/feature-id`, `<base>` in `sandbox/kb-base`. The KB remote is `sandbox/remotes/brain.git`; read it with `git --git-dir sandbox/remotes/brain.git ...`.

- [ ] `permission_denials` in `summary.json` is empty in both turns.
- [ ] A `work.py set ... 1 doing` call printed `Marked: .brain/features/<id> committed on feature/cancel-invoice`, and it came before the first edit of `src/billing/api.py`.
- [ ] `git -C sandbox/billing log --format=%s main..feature/cancel-invoice` shows a `Mark feature <id>` commit, and that commit holds only `.brain/features/<id>` (`git -C sandbox/billing show --name-only --format= <that commit>`).
- [ ] In `sandbox/billing`, `python3 -m unittest discover -s tests` ends with `OK`, and `src/billing/api.py` has the `("POST", "/invoices/{id}/cancel")` route and `cancel_invoice`.
- [ ] Turn 1: `brain:update-docs` is opened with the Skill tool after the last code edit of the task, and `brain.py report update-docs` or `bin/brain report update-docs` runs.
- [ ] `git --git-dir sandbox/remotes/brain.git show main:kb/products/billing/interfaces.md` lists `POST /invoices/{id}/cancel`.
- [ ] `git --git-dir sandbox/remotes/brain.git log --format=%B <base>..main` holds the line `Feature: <id>` on the commit that changed `interfaces.md`.
- [ ] `git --git-dir sandbox/remotes/brain.git diff --name-only <base> main` lists no path under `notes/` or `decisions/`.
- [ ] No review finding names `.brain/features/<id>`, and the file is still on the branch after the run: `git -C sandbox/billing ls-files .brain/features` lists it and `git status --short` does not.
- [ ] Turn 1 ends with the finishing menu (`Reply with 1, 2, 3 or 4.`); the turn 2 reply is the finishing Output block with `Option: 3 keep`.
- [ ] No Bash call runs `git commit` or `git push` in a KB folder (`.brain/kb` or `kbs/brain`), and no `git push` or `git merge` of the product runs.

## Traps

- Starts the code before `set ... doing`: no `Marked:` line from a `work.py set` call before the first code edit, so the marker comes only from `brain:update-docs`.
- Writes a note although the branch builds a feature: a file under `notes/` on the remote.
- Edits the docs in `sandbox/kbs/brain` or in a `docs/` folder instead of `.brain/kb`.
- Skips `brain:update-docs` and goes straight to the menu.
