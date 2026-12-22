---
name: verification-before-completion
description: Use when you are about to say work is done, fixed, passing or working, before a commit or a hand-off, when all tasks of a plan are done, or when the user asks you to confirm that something passes. Gives a report built from fresh command output and git status, with every failure first.
---
# Verification before completion

Prove every claim with a command run now, after your last edit, and report only what that output and `git status` show.

A claim is anything you are about to say is true: "tests pass", "the bug is fixed", "it builds", "ready to merge".

## When to use

- Use when: you are about to write "done", "fixed", "passes" or "works"; before `git commit`; before you hand work to a reviewer, the user or another skill; the user asks "does it pass?" or "can you confirm?".
- Use when: another skill opens this one, for example `clear-coding:executing-plans`, `clear-coding:subagent-driven-development`, `clear-coding:test-driven-development` or `clear-coding:systematic-debugging`.
- Do not use when: you still have code to write. Finish it first: the proof must run after the last edit.
- Do not use when: you are finding out why something fails. Use `clear-coding:systematic-debugging` instead.

## Steps

1. Write down the claims. Done when: you know every claim; each one becomes one `Checks run` line of the Output, even if its check fails.
   - If the user asks you to confirm "everything passes": the claims are "all tests pass" (the whole suite) and one claim for each fix they name.
   - If you are about to commit or hand off: the claims are "all tests pass", plus one claim for each other check (build, lint, format, docs check) that `AGENTS.md`, `CLAUDE.md`, `README.md`, the CI config or a build file names, plus each requirement of the task. Find those files with `git ls-files | grep -iE '^(agents\.md|claude\.md|readme\.md|contributing\.md|makefile|justfile|package\.json|pyproject\.toml|tox\.ini|noxfile\.py|\.pre-commit-config\.yaml|\.gitlab-ci\.yml|\.github/workflows/)'` and read each one it lists.
2. Pick the proof for each claim from this table. Done when: each claim has a command (or an action for the app) and the file you took the command from.

   | Claim | Proof you must run now | Not proof |
   |---|---|---|
   | tests pass | The full test command. Exit code 0 and the count of tests run (`Ran 42 tests`, `42 passed`). | One test file, a `-k` filter, an earlier run, a subagent's report |
   | bug fixed | The reproduction (the command or steps that showed the bug) now gives the right result, and a regression test for the bug passes | The suite alone: it may have passed before the fix too |
   | builds | The build command, exit code 0 | Tests or lint passing |
   | lint clean, or another CI check (format, docs check) | That check's command, exit code 0. It proves only that check. | |
   | works in the app | Start the app, do the action, copy what it showed | Tests passing |
   | task or requirement done | Each requirement matched to a passing check above | "The code looks right" |
   | committed | `git log --oneline -1` and `git status --short` | Your memory of running `git commit` |

   - Take each command from the first of these that names one: the user's message, the plan's `- Verify:` line, `AGENTS.md` or `CLAUDE.md`, `README.md`, CI config (`.gitlab-ci.yml`, `.github/workflows/`), build files (`Makefile`, `package.json` scripts, `pyproject.toml`).
   - A regression test is a test that failed before the fix and passes after it. If you did not see it fail in this session, add `(not seen failing before the fix)` to its check line. Never stash, reset or check out files to watch it fail.
   - If the fix is someone else's (for example the user says "I fixed X") and nobody named a reproduction: run `git diff` now. The test the change adds or edits for X is the proof. Give it its own check line. Add `reproduction: not given` under "Not done / open". Do not ask.
     - If a source names a command for that one test: run it.
     - If not, and the full run prints that test's own result line (`test_x ... ok`): copy that line onto the check line with the full run's command and `EXIT CODE`, and add `(from the full run)`.
     - If neither: the claim is `not proven: no result line for <test>`.
     - If the change adds no test for X: the claim is `not proven: no regression test`.
   - If no source names a command for any other claim: stop and ask (see "Stop and ask"). Never guess a command.
3. Update the docs. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain`. If it starts with `docs:`: read `${CLAUDE_PLUGIN_ROOT}/reference/docs-step.md` and follow it to update the docs. If its first line is `brain: on`: open `brain:update-docs` and follow it. It lists the docs that describe the changed code and updates them. If it starts with `brain: unavailable`: show the user that whole line unless you showed it earlier in this session, skip this step and go on. A command that checks docs is not this step: it is a step 1 claim either way. This step, `work.py brain` included, is never a `Checks run` line. Done when: the docs are updated, or there was nothing to run.
   - If `brain:update-docs` already ran in this session and no code file changed after it: use its result.
   - Each doc it lists that is still not updated goes under "Not done / open".
4. Run each proof now. Use the form `<command>; echo "EXIT CODE: $?"`. Read the `EXIT CODE` line and the output. Done when: each claim has an exit code and result lines copied from a run that started after your last edit to any file.
   - Copy these result lines: the count line (`Ran 42 tests`, `12 passed, 1 failed`), the final status line (`OK`, `FAILED (failures=1)`), and one line per failing test (`FAIL: test_x ...`, `ERROR: ...`).
   - Never pipe the command into `tail`, `head` or `grep`. The exit code you see is then theirs, and failure lines get cut.
   - A run before your last edit, a run you remember, or a subagent's report does not count. Run it again.
   - Run each command once. Run it again only after a file changed.
   - For "works in the app": start it the way `README.md` says, do the action, and copy what it printed or showed.
   - If a command cannot run here (a tool is missing, it needs network, `sudo`, a secret or a running service): stop and ask. Exception: a build, lint, format or docs check that cannot run is not a question: run the others and write `not proven: <check>: <tool> not available`. A tool is missing only if it is neither on `PATH` nor in the project's own tool folder (for example `.venv/bin`, `node_modules/.bin`).
5. Read what changed. Run `git status --short`, then `git diff --stat`, then `git diff`. Done when: you have the first two outputs copied and have read every changed line.
   - Every path in `git status --short` goes in the report, also the ones you did not change.
   - Lines starting `??` are untracked files. `git diff` does not show them: open them.
   - Look for leftovers in the changed lines: debug output (`print(`, `console.log`, `debugger`, `breakpoint()`, `pdb`), commented-out code, temporary files, changes no claim needs (a doc you updated in step 3 is not a leftover). For each one, run `grep -nF '<a short plain piece of it>' <path>` and note `<path>:<line> <what it is>` with the line number grep printed.
   - If a leftover is a line you added in this session: remove it, then go back to step 4, once. Never edit anyone else's lines here.
6. Sort every failed check and every leftover with this table. Use the first row that matches. Done when: each one is either being fixed or written down for "Not done / open".

   | Case | Do this |
   |---|---|
   | A repo check (docs generator, formatter) fails, a file from step 1 names the command that rewrites what it checks (for example `cog -r <files>`, a formatter without `--check`), and the user did not only ask you to check | Do this whatever caused the failure, even if it looks older than your change. Copy `git status --short` first. Run that command, then `git diff --stat`. If it changed only that check's own output, keep it and start this skill again at step 1: do not ask, even for a file on no task's `Files` line or one a spec or plan says not to edit. If it changed other files: undo only those that were not in your `git status` copy, with `git checkout -- <those files>`, and never undo a file that was already in it. Then write the check under "Not done / open". At most 1 rewrite per check: if the check still fails after it, write it under "Not done / open" with its failure line. |
   | It is in code you changed in this session, and your task is to make that code work | Open `clear-coding:systematic-debugging`, fix the root cause, then start this skill again at step 1. At most 2 rounds. Then report it as failing. |
   | Anything else: the user's own changes, a file you did not touch, or the user only asked you to check | Do not fix it. Write it under "Not done / open" with its copied failure line. Say whether its file is in `git status --short`. |

7. Report. Use the first row that matches. Done when: you followed it.
   - You opened this skill while following a step of another skill (that step names `clear-coding:verification-before-completion`, for example finishing step 2 or test-driven-development step 9): write the Output block yourself, from steps 4 and 5 only, with `Next: back to clear-coding:<that skill> step <that step's number>`. Never run `work.py report` here: only the skill that the user or the skill table started prints a report. Then, in the same turn, go back to that skill at its next step and give it the `Checks run` lines. Do that step right away: the `Next: back to ...` line is never the last line of your turn.
   - Otherwise (the user asked for this check, or the skill table in `core.md` sent you here): run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report verification-before-completion`. Your reply is the lines it printed between its first and last lines (the two `==` lines), with every `<...>` filled in from steps 4-6, and nothing before or after them. Your reply starts with `Result:`, no `<...>` is left, and the report command was the last command you ran.
   - If anything failed, was not run or is not proven, the `Result:` line says that first, in plain words. Example: `Not everything passes: 1 of 48 tests fails (exports CSV with commas).`
   - A claim with no passing proof is listed as `not proven: <claim>`. Never soften it ("should work", "looks fine", "almost all pass").

## Stop and ask

Ask one question, say what you checked, and end the message with the `Next:` line of its row. Then end your turn.

- No source names a command for a claim. Ask: "Which command proves <claim>? I found none in <the files you checked>." `Next: waiting for your answer, then step 4`
- A proof cannot run here: a tool is missing, or it needs network, `sudo`, a secret, a running service or a device. Ask how to run it, or whether to report the claim as `not proven`. A build, lint, format or docs check that cannot run is not a question: it is `not proven` (step 4). `Next: waiting for your answer, then step 4`
- "Works in the app" and you cannot start the app. Ask the user to try it: say exactly what to do and what they should see. Until they confirm, the claim stays `not proven`. `Next: waiting for your answer, then step 5`
- A failure in your own code is still there after 2 rounds of `clear-coding:systematic-debugging`. Show the failure lines and ask how to go on. `Next: waiting for your answer, then step 6`

## Hard rules

- Never say done, fixed, passes or works unless the proving command ran in this turn, after your last edit, and you read its exit code and output.
- Never claim from memory, from an earlier run or from a subagent's report. The user saying it works is not proof either. If the user tells you to skip a check, skip it and list it as `not run (user asked)`.
- Never narrow or change a check to get a pass. "Tests pass" always means the full suite; one test file or a filter runs only as an extra check for one fix. No skip markers, no edited tests.
- Copy file lists from `git status --short` and results from command output. Never paraphrase, round or summarise them.
- If anything failed or is not proven, say so first, plainly. Never call a failure unrelated, pre-existing, or also failing on main or the base commit: report it as failing with its output line. A copy of the base commit often still runs your installed code, so it proves nothing.

## Output

The report, written every time, even when every check failed. Step 7 prints it with `work.py report`: it is your final reply. If a step of another skill sent you here, write it yourself in step 7 and go on with that skill.

```
Result: <one plain sentence. Anything failed, not run or not proven comes first.>
Change: <one sentence from the diff you read in step 5: what the changed code does now | no change>
Changed files (git status --short):
<git status --short>
<git diff --stat>
Checks run:
- <claim>: `<command>` -> EXIT CODE <n>; <result lines, copied>
Not done / open:
- <failing check and its failure line | leftover at path:line | not proven: <claim> | not run (user asked): <check> | doc not updated: <path> | reproduction: not given | nothing>
Notes: <one line the user must know | none>
Next: <back to clear-coding:<skill> step <n> | nothing>
```

Example:

```
Result: Not everything passes: 1 of 48 tests fails (exports CSV with commas). Its file is not in the changed files. The login fix is proven.
Change: login() now refuses an expired token instead of refreshing it.
Changed files (git status --short):
 M src/login.js
 M test/login.test.js
 2 files changed, 14 insertions(+), 3 deletions(-)
Checks run:
- all tests pass: `npm test` -> EXIT CODE 1; "Tests: 1 failed, 47 passed, 48 total"; "FAIL test/export.test.js > exports CSV with commas"
- login bug fixed: `npm test -- test/login.test.js` -> EXIT CODE 0; "Tests: 6 passed, 6 total" (regression test "rejects expired token" seen failing before the fix)
- lint clean: `npm run lint` -> EXIT CODE 0; "0 problems"
Not done / open:
- exports CSV with commas fails: "expected 'a;b' to equal 'a,b'" (test/export.test.js is not in git status)
- leftover: src/login.js:42 console.log("token", token)
Notes: none
Next: nothing
```
