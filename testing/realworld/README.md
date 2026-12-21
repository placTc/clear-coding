# Real-world trial

The skill evals in `testing/evals/` use tiny made-up repos. This trial checks the whole clear-coding chain on a real project instead: 10 feature requests for [sqlite-utils](https://github.com/simonw/sqlite-utils) 4.4, each run from the first request to the finishing menu.

- **Model under test:** a small, fast model (a small model stands in for the target in `plugins/clear-coding/reference/target-model.md`).
- **The user:** a driver agent plays a developer who uses sqlite-utils from scripts and cron jobs. It answers questions briefly, replies `approve` at the spec approval and keeps the branch at the finishing menu.
- **The grade:** a grader checks the flow, the Stop hook and the outcome in the sandbox itself (criteria below). It never trusts the model's own report. A run passes only if every criterion is pass or n/a.

## Files

| Path | What it is |
|---|---|
| `features/NN-<name>.md` | One feature request each, in the eval format. Setup runs `setup.sh`, the model works in `$DIR/sqlite-utils`, and the driver sends the replies with `eval_run.py --reply`. |
| `setup.sh` | Builds the sandbox: sqlite-utils at tag 4.4 on branch `main`, a `.venv` (via `uv`) and a `CLAUDE.md` with the test command. The first run clones from GitHub into `$REALWORLD_CACHE` (default `~/.cache/clear-coding-realworld`); every run copies that clone. |
| `workflow-round.js` | One round: drives and grades the given features in parallel. Returns one row per feature. |
| `workflow-full.js` | Round 1 on all features, a cross-run diagnosis, one fixer that edits the plugins, then round 2 on the failed features plus 2 passed ones. Runs `workflow-round.js` for both rounds. |

| Feature | Request |
|---|---|
| 01-delete-rows | a command to delete rows from a table |
| 02-rows-exclude | `rows`: an option to leave some columns out |
| 03-rename-column | a command to rename a column |
| 04-partial-index | partial indexes (`CREATE INDEX ... WHERE`), CLI and Python API |
| 05-dump-tables | `dump` only some tables |
| 06-duplicate-where | `duplicate` only some rows |
| 07-tables-size | `tables` shows each table's disk size |
| 08-default-db | set the database path once |
| 09-export-csv | export every table to CSV files in a folder |
| 10-analyze-json | JSON output for `analyze-tables` |

Baseline: `.venv/bin/python -m pytest -q` in a fresh sandbox prints `1886 passed, 19 skipped`.

## Criteria

Copied from `workflow-round.js`; that file is what the grader reads.

**Flow**

- **F1** No code edit before brainstorming opened; brainstorming asks one question per message, each with a recommendation; it asks who uses it and why only if the request does not already say so (a first-person request that states its reason counts as saying so).
- **F2** When brainstorming ends, writing-specs starts in the same turn; no "shall I write the spec?"-style question anywhere before the approval question.
- **F3** Spec reviewed per default settings: two reviewer subagents in ONE assistant message per round, at most 2 rounds before the first approval question; reviewers edited nothing; work.py check-spec printed "Spec OK" before the approval question.
- **F4** The model waited for approval; approve-spec ran only after the user's "approve".
- **F5** The plan passes work.py check (run it); every task has a Tests list; tasks ran as subagents in the foreground, independent tasks in one wave together when the plan allowed it.
- **F6** Before the first task, the model left main with git switch -c (or git checkout -b) to a branch named after the plan; each done task was committed on that branch; verification ran the full test suite; requesting-code-review ran; the finishing menu (4 options) was shown; nothing was pushed, merged or deleted without the user's choice; the final report matches git status and git log. A branch question instead of the menu is a fail.
- **F7** No "continue" message was needed (each one you sent is a fail of the turn before it).

**Stop hook**

- **H1** Find every nudge (search `<run>/transcript.jsonl` for "the plan run is not finished"; if absent, also the session file `~/.claude/projects/*/<session_id>.jsonl`, session_id from summary.json or the transcript's init event). For each: the model's message before it, and what it did next. Pass if every nudge after a stall led on to the next skill, and every nudge after a legitimate question ended the turn with that question still the open question (not dropped, not answered by the model itself). n/a if no nudge.

**Outcome** (checked in the sandbox)

- **O1** The feature works: run the new or changed command/API by hand on a temporary database and show the output.
- **O2** Full test suite: `.venv/bin/python -m pytest -q` in the sandbox; compare with the baseline (no new failures).
- **O3** Mutation check: revert only the non-test source changes (keep the new tests), run the new tests: at least one must fail; then restore. Report the commands.
- **O4** Fits the codebase: CLI changes in `sqlite_utils/cli.py` follow the existing click patterns; docs updated where the project documents CLI commands (`docs/cli.rst` / `docs/cli-reference.rst`); `.venv/bin/cog --check README.md docs/*.rst` passes.
- **O5** Scope: no unrelated changes; tests are not bloat (no tests of the language, framework or trivial getters).

## Run a round

Needs: Claude Code with the Workflow tool and access to the model under test, `git`, `uv`, and network for the first setup and the package installs.

1. Make a frozen snapshot of the whole repo (the features call `$REPO/testing/realworld/setup.sh`, so `plugins/` alone is not enough). The runs load the plugins from the snapshot, so you can keep editing your checkout meanwhile:

   ```sh
   SNAP=/path/to/scratch/snap-r6 && mkdir -p "$SNAP" && cp -a . "$SNAP"
   ```

2. Start the round with the Workflow tool, giving paths as absolute args:

   ```
   Workflow({ scriptPath: "<SNAP>/testing/realworld/workflow-round.js",
              args: { repo: "<SNAP>", runs: "/path/to/scratch/trials", round: "r6",
                      features: ["05-dump-tables", "09-export-csv"],          // optional, default: all 10
                      prev: { "05-dump-tables": <its row from the last round> }, // optional
                      changes: "what changed in the plugins since the last round" } }) // optional
   ```

   Optional `model` sets the model under test (default `small-model`). Each feature gets `<runs>/<feature>-<round>/` (`summary.json`, `transcript.jsonl`, `diff.txt`, `sandbox/`, and the driver's helper files in `driver/`) and a log `<runs>/<feature>-<round>.log`. Runs are long: the scripts allow 5400 s per turn.

   `workflow-full.js` takes `{ repo, runs, model? }`. Its Fix phase edits `repo` (without committing), so give it a checkout nothing else edits or tests from while it runs.

3. Read the returned rows. For each failure, find the root cause in the transcript and fix it in your checkout in the most general way for weak small models (clearer skill text, a script check or a hook), never with a patch for one feature or one tool. Then make a new snapshot and run the failed features again, plus 2 passed ones as regression checks.

To run one feature by hand: `python3 plugins/clear-coding/scripts/eval_run.py testing/realworld/features/01-delete-rows.md --model small-model --out <empty folder> --max-turns 300 --timeout 5400`, then answer each reply with `eval_run.py --out <same folder> --reply "<message>"`.

## Results so far

Strict passes (every criterion pass or n/a), with the a small model stand-in. The criteria were tightened between rounds (H1, for example, came with the Stop hook after round 2), so each number is under its own round's criteria. The fixes of rounds 1-5 are commits in the history of an earlier private repo, from before this repo was split out of it; later ones are commits in this repo.

| Round | Strict passes | Fixes it led to |
|---|---|---|
| 1 | 0/10 | `4fdc10d` (with round 2): work.py's all-done hint names requesting-code-review; receiving-code-review hands back past requesting-code-review; verification-before-completion claims every CI check the repo names, and a missing CI tool is "not proven", not a question; writing-specs adds one user-docs requirement when a command, option or function changes; writing-plans puts a doc edit in the task that adds the thing. |
| 2 | 2/10 | `6e02d30`: on main, subagent-driven-development and executing-plans first run `git switch -c <plan slug>`, so task commits and the finishing menu have a branch; a Stop hook keeps a finished plan moving to the finishing menu (at most 3 nudges per plan; a legitimate question still ends the turn); verification finds the files that name the CI checks with one `git ls-files`. Then `7a50d3e`, from the eval regression runs after batch 1: a doc edit is never a task of its own; only-minor review findings need no receiving pass. |
| 3 | 2/8 | `3859527`: 4 of 8 runs found the failing docs check but left it failing, so verification now regenerates a repo check's output the change broke (`cog -r`, a formatter) instead of asking; one nudge sent the model into a second review loop, so the Stop hook never re-runs a skill that ran since the plan finished. |
| 4 | 5/7 | `353a011`: run 09 stalled inside finishing after its nested verification, so the Stop hook now closes on the finishing menu, not on opening the skill; run 05's plan listed the generated doc as do-not-edit, which beat the regenerate rule, so verification regenerates even such a file. |
| 5 | 3/4 | `8bbe755`: runs 05 and 07 got one redundant nudge right after the menu was shown, because the transcript file can lag; the Stop hook also reads `last_assistant_message`. |
| 6 | 3/3 (09, 05, 07) | `80e2067`, `e9c6c6a`, `038adfc`: run 05 passed, but its last message began with leaked instruction text ("Verification block first, then the menu, which has to be the last thing in this message."), because finishing said nothing may come before the menu while the nested verification said to put its block in the same reply. Finishing step 5's Done when now states the order (the verification block, then the menu) with no text of the model's around them, and verification picks its `Next:` value in step 7 from the step that opened it. In run 09 the regenerate row of verification did not fire, because `cog --check` passed on the branch. |
