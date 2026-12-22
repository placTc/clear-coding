---
name: executing-plans
description: Use when a checked plan in work/plans/ must run and no subagent tool is available, when the user asks you to run a plan's tasks yourself in this session, or when resuming such a run after a context reset. Gives the plan's tasks done one by one, each proved by its own Verify command.
---
# Executing plans

Run a plan's tasks yourself, one at a time: each task is built test-first, proved by its own Verify command, and its status is written to the plan file.

`W` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py"`. It is shorthand in this file, not a shell variable: write the full command each time. How this skill fits the chain: `${CLAUDE_PLUGIN_ROOT}/reference/workflow.md`.

"Open `<skill>`" means: call the Skill tool with that full name, read all of it, and follow its steps. A step that says "Open" is not done until that call is in this session. Never work from memory of a skill.

## When to use

- Use when: a plan exists in `work/plans/` and you have no tool to start subagents, or the user asks you to run the tasks yourself.
- Use when: you lost the conversation (a context reset) in the middle of such a run. The plan file holds every task's status. Start again at step 1.
- Do not use when: you can start subagents and the user did not ask for inline work. Use `clear-coding:subagent-driven-development` instead.
- Do not use when: there is no plan yet. Use `clear-coding:writing-plans` instead.

## Steps

1. Check the plan. Run `W check <plan>`. Done when: it prints `Plan OK`.
   - If the user named no plan: run `grep -l "^status: active" work/plans/*.md`. If it lists exactly one file, use it. Otherwise stop and ask which plan to run.
   - If it prints problems: stop and report them. Never fix the plan or approve the spec yourself.
2. Note what was already changed. Run `git status --short`. Done when: you have written down the paths it lists, apart from files in `work/`.
   - If a listed path is on the `Files` line of a `todo` task, and of no `done` or `doing` task: stop and ask. It may hold the user's unsaved work.
   - A listed path that is on no task's `Files` line is not yours: never edit, stage or commit it.
   - Run `git branch --show-current`. If it prints `main` or `master`: run `git switch -c <plan file name without the date and .md>`, so the task commits and the finishing menu get a branch of their own. Uncommitted changes move with you. If the command fails, go on: step 10 then leaves the work uncommitted.
3. Get the next task. Run `W next <plan>` (with `--force` if you used `--force` earlier in this run). Run it even when `W check` already showed the waves: only `W next` says which task to start. Done when: you have done what the row for its output says.

   | `W next` prints | Do this |
   |---|---|
   | `auto_execute is false` | If the user's latest message asks you to run or execute this plan: run `W next <plan> --force` and read that output instead. Otherwise stop and ask: "auto_execute is false (plan only, or auto-run is off in the settings). Start executing it now?" |
   | `Start now` | Take only the first task listed (call its number `<n>`). Go to step 4. |
   | `Finish or reset these first` | That task was started before a context reset. Run `git diff` on its files to see what exists, then continue it from step 5. |
   | `All tasks are done` | Go to step 11. |
   | `BLOCKED:` lines and no `Start now` | Every task left is blocked or waits on a blocked task. Go to step 14. |

4. Start the task. Run `W set <plan> <n> doing`. Done when: it prints `Task <n>: status = doing`.
5. Read the task. Read its block in the plan (`Files`, `Depends on`, `Requirement`, `Tests`, `Steps`, `Verify`), the plan's "Global constraints" section, and the spec lines for its R-numbers. Done when: you can name its files, its planned tests and its Verify command.
6. Build it test-first. Open `clear-coding:test-driven-development`. Use the task's `Tests` lines as the test list: write each test, run it and see it fail, then write the code that makes it pass. Follow the task's `Steps` in order. Done when: every test on the list exists, failed once, and now passes.
   - If `Tests` says `none: <reason>`: follow the Steps without writing tests.
   - If you need to change a file that is not on the task's `Files` line: stop and ask (see "Stop and ask").
   - If you think a test is missing from the list: note it for the report. Do not add it.
7. Check the scope. Run `git status --short`. Done when: every path it lists is on the task's `Files` line, is the plan file, or was in your list from step 2. Cache folders a test run creates, such as `__pycache__/`, do not count.
   - If another path changed and the task needs that change: stop and ask.
   - If another path changed and the task does not need it: undo it with `git checkout -- <path>` (delete the file instead if you created it), then repeat this step.
8. Run the Verify command. Copy the command between the backticks on the task's `- Verify:` line and run it exactly as written. Read the exit code and the output, and compare them with the text after `->`. It passes when the exit code is 0 and the output matches that text. For a test run the `OK` line is enough: a test count there is a minimum, so more tests pass too and fewer do not. Done when: you can quote the lines that show pass or fail.
   - If it passed: go to step 10.
9. Fix a failure, at most 2 attempts. Open `clear-coding:systematic-debugging` and find the root cause before you change code. One attempt is one change, then steps 7 and 8 again. Done when: Verify passes, or 2 attempts failed.
   - If the failing test is on no task's `Tests` list and the code it tests is in a file on no task's `Files` line: this plan did not break it, and it costs no attempt. Stop and ask (TEST_SUSPECT, see "Stop and ask").
   - If 2 attempts failed: run `W set <plan> <n> blocked`. Write `BLOCKED: Task <n> - <cause in one line>` and quote the last failing output lines. Do not commit. Go back to step 3.
10. Close the task. Run `W set <plan> <n> done`, then `git branch --show-current`. Done when: `W set` printed `Task <n>: status = done` and you followed the commit rule below. Then go back to step 3.
    - If the branch is `main`, `master` or empty: do not commit, unless the user told you in this conversation to commit there. Note "not committed" for the report.
    - Otherwise: run `git add` with each path on the task's `Files` line, then `git commit -m "Task <n>: <task title>"`. Run `git show --stat HEAD`: it must list only the task's files. The user's `approve` or "run the plan" is their request for these task commits: make them without asking.
Steps 11-14 run every time all tasks are done, also when the last task finished after a user's answer. Do them in order, without asking "shall I continue?".
If a skill opened in steps 11-14 asks the user a question, end your turn with it. The next user message continues this run: finish that skill with the answer, then go on with the next step. If the message does not answer the question (for example it already says what to do with the branch), write the question under `Open:` and go on.

11. Prove the whole plan. Run `W waves <plan>` and copy its `Progress:` line. Open `clear-coding:verification-before-completion` and follow it. Done when: its Output block, which starts with `Result:`, is in your reply.
12. Get a review. Open `clear-coding:requesting-code-review` for the changes this run made and follow it: it gives the critical and important findings to `clear-coding:receiving-code-review` and leaves minor ones under `Open:`. Done when: its Output block, with a `Verdict:` line, is in your reply, and every critical and important finding is fixed (with Verify run again) or answered with evidence.
    - Do not commit the review fixes and do not ask about them: `clear-coding:finishing-a-development-branch` commits them in step 14.
13. Update the docs. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain`. If it starts with `docs:`: read `${CLAUDE_PLUGIN_ROOT}/reference/docs-step.md` and follow it to update the docs. If its first line is `brain: on`: open `brain:update-docs` and follow it, unless its Output is already in this session after the last code change. If it starts with `brain: unavailable`: show the user that whole line unless you showed it earlier in this session, skip this step and go on. Done when: the docs are updated, an earlier update still holds, or there was nothing to run.
14. Print the report, then hand off. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report executing-plans --plan <plan>`. Write the lines it printed between its first and last lines (the two `==` lines) as your message, with every `<...>` filled in, and nothing before or after them. Done when: the filled report is in your reply with no `<...>` left, and you did what the first matching row says.
    - Every task left is blocked: the report is your final reply. End your turn.
    - All tasks are done: the report is the first text of the same message that opens `clear-coding:finishing-a-development-branch`. Follow that skill; never write a menu of your own. Your turn ends with that skill's menu line, `Reply with 1, 2, 3 or 4.`

## Stop and ask

Ask one question, give the options, say which one you recommend, end the message with the `Next:` line of its row, and wait.

- A task needs a file that its `Files` line does not list. Ask: "Task <n> needs to change `<path>` because <reason>. Options: 1) add `<path>` to Task <n>'s Files line, 2) add a new task for it, 3) stop here." After the user's OK, edit the plan, run `W check <plan>` (it must print `Plan OK`), then continue. `Next: waiting for your answer, then step 6`
- A test the task did not write fails and looks wrong, or it tests code you did not change. Start with `TEST_SUSPECT: <path:line> <reason>`. Options: 1) I fix the test and add its file to Task <n>'s Files line, 2) I mark Task <n> blocked and go on with the tasks that do not depend on it, 3) stop here. `Next: waiting for your answer, then step 9`
- A path that was changed before you started is on the `Files` line of a `todo` task only (step 2). It may hold the user's unsaved work. Ask whether to continue. `Next: waiting for your answer, then step 3`
- The Verify command cannot run here (a tool is missing, or it needs network, `sudo` or a secret). Ask how to run it. Never mark the task done without it. `Next: waiting for your answer, then step 8`
- The task's Steps do not match the spec or the code (a function, file or command they name does not exist). Ask. Do not guess. `Next: waiting for your answer, then step 5`
- `W next` printed `auto_execute is false` and the user's latest message did not ask to run or execute this plan. `Next: waiting for your answer, then step 3`

## Hard rules

- Never set a task `done` unless you ran its Verify command after your last edit, read the output, and it passed.
- Edit only the files on the current task's `Files` line. Take the next task only from `W next`, and change task status only with `W set`.
- Never change a test the task did not write, weaken an assertion, or special-case inputs to make Verify pass. Report `TEST_SUSPECT: <path:line> <reason>` instead.
- Never commit on `main` or `master` without the user's OK, and never push. A commit holds only the task's own files.
- When all tasks are done, open each skill of steps 11-14 with the Skill tool, in order, also when the user answered a question in between, and write the report from `W waves`, `git` and command output. Never skip a skill, never replace one with your own summary or menu, and never report from memory.

## Output

Step 14 prints this block with `work.py report`, after steps 11-13 ran, or when every task left is blocked. It does not end the run when all tasks are done: `clear-coding:finishing-a-development-branch` comes next.

```
Result: <one sentence: <n> of <m> tasks done; blocked tasks and failed checks first>
Plan: <plan>
Progress: <plan progress>
Tasks:
- Task <n>: <title> - done - Verify `<command>` -> <the output line that shows the pass> - <commit hash | not committed: on main>
- Task <n>: <title> - blocked - <cause in one line>
Files changed: <git status --short>
Old test lines changed: <old test lines changed>
Checks: <each `Checks run` line from clear-coding:verification-before-completion, copied | not run: every task left is blocked>
Review: <the Verdict line from clear-coding:requesting-code-review, and each critical or important finding fixed or answered | not run: every task left is blocked>
Open: <blocked tasks, TEST_SUSPECT lines, tests you think are missing, minor review findings, unanswered questions, uncommitted work | nothing>
Notes: <one line the user must know | none>
Next: <clear-coding:finishing-a-development-branch | nothing: every task left is blocked>
```

Example:

```
Result: Both tasks are done, the full suite passes and the review found nothing left to fix.
Plan: work/plans/2026-11-03-config-loader.md
Progress: 2/2 tasks done
Tasks:
- Task 1: parse file - done - Verify `python3 -m unittest tests.test_config -v` -> "Ran 3 tests ... OK" - 4f2a9c1
- Task 2: env override - done - Verify `python3 -m unittest discover -s tests` -> "Ran 9 tests ... OK" - 8b01d7e
Files changed:  M work/plans/2026-11-03-config-loader.md
Old test lines changed: none
Checks: all tests pass: `python3 -m unittest discover -s tests` -> EXIT CODE 0; "Ran 9 tests in 0.004s", "OK"
Review: Verdict: ready. 1 finding fixed (missing None check in load_env)
Open: nothing
Notes: none
Next: clear-coding:finishing-a-development-branch
```
