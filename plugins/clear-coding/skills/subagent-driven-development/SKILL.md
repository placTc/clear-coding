---
name: subagent-driven-development
description: Use when a plan in work/plans/ is ready to run and you can start subagents, when clear-coding:writing-plans hands off to execution, or when the user says "execute <plan>". Runs each wave of tasks with parallel implementer subagents, then checks and reviews every task before it counts as done.
---
# Subagent-driven development

Run a plan wave by wave: one implementer subagent per task, the whole wave at once, then check and review every task yourself before you mark it done.

## When to use

- Use when: a plan in `work/plans/` is ready to run and you have a subagent tool (`Task` or `Agent`, subagent type general-purpose). The plan comes from `clear-coding:writing-plans`, or the user says "run the plan" or "execute <plan>".
- Do not use when: you cannot start subagents. Use `clear-coding:executing-plans` instead.
- Do not use when: there is no plan yet. Use `clear-coding:writing-plans` (spec approved) or `clear-coding:brainstorming` (no spec).
- Do not use when: there are several unrelated problems and no plan. Use `clear-coding:dispatching-parallel-agents` instead.

Where this skill sits in the chain: `${CLAUDE_PLUGIN_ROOT}/reference/workflow.md`.

Terms used below:

- `W` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py"`. Type the full command each time. Do not store it in a shell variable: `$W` then fails in zsh. `<plan>` is the plan path, for example `work/plans/2026-12-20-csv-export.md`.
- A wave is the list of tasks that `W next` prints under `Start now`. Tasks in one wave never share a file; `W` makes sure of that.
- Changed files are the lines of `git status --short --untracked-files=all`. New files show as `??`. Plain `git diff` does not show new files.
- Allowed files are everything under `work/`, the files on the `- Files:` line of every task whose status is `doing`, `done` or `blocked`, and the files you noted in step 2.

## Steps

1. Check the plan. Run `W check <plan>`. Done when: it printed `Plan OK`.
   - If it printed problems: stop and ask.
2. Note what was changed before you start. Run `git status --short --untracked-files=all`. Done when: your reply has the line `Changed before start: <paths outside work/, or none>`. The first `W set <plan> <n> doing` writes the commit you start from to the plan header, as `start_commit`.
   - If a listed file is on the `- Files:` line of a `todo` task, and of no `doing`, `done` or `blocked` task: stop and ask. It may hold the user's unsaved work.
   - Any other listed file is not yours: never undo, stage, commit or delete it.
   - Run `git branch --show-current`. If it prints `main` or `master`: run `git switch -c <plan file name without the date and .md>`, so the task commits and the finishing menu get a branch of their own. Uncommitted changes move with you. If the command fails, go on: step 11 then leaves the work uncommitted.
3. Get the next wave. Run `W next <plan>` and act on what it prints. Done when: you know the tasks of the wave, or you went where the table says.

   | `W next` prints | Do |
   |---|---|
   | `Start now` | The listed tasks are the wave. Go to step 4. |
   | `auto_execute is false` | If the user asked in this conversation to run or execute this plan, run `W next <plan> --force` instead, now and in every later loop. Otherwise stop and ask. |
   | `Finish or reset these first` | An earlier run stopped in the middle of a wave. The listed tasks are the wave. A task with no changed file on its `- Files:` line starts at step 6; the others go to step 7. |
   | `All tasks are done` | Go to step 12. |
   | `BLOCKED:` lines and no `Start now` | Go to step 12. |

4. Decide how to run the wave. Read the `- Verify:` and `- Steps:` lines of each task in it. Pick `parallel`, `single task` or `one at a time, because <reason>`. Done when: you picked one.
   - Parallel is the default. Unit tests, linters and reading files do not collide.
   - Use one at a time only if two tasks would use the same fixed port, the same database, the same file outside their `- Files:` lines, or the same build output folder. Then do steps 5-11 for one task before you start the next. For a large wave, `clear-coding:using-git-worktrees` can give each task its own folder instead.
5. Mark the wave started. Start the message that runs the commands below with your pick from step 4, as a line of its own. Example for a parallel wave:
   ```
   Wave: parallel
   ```
   Then run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" set <plan> <n> doing` for every task in the wave, written out in full each time. Done when: that message starts with the `Wave:` line and each run printed `Task <n>: status = doing`.
6. Start the implementers. Open `${CLAUDE_SKILL_DIR}/implementer-prompt.md` and fill one prompt per task. Send all implementer calls in a single message: one reply that holds one subagent call per task, each with `run_in_background: false` when the tool has that option. Do not wait for one implementer before you start the next. Done when: every task of the wave has a report, or its files are changed.
   - If calls did not go out: send all the missing ones in your next message, until every task was started. If a report is missing: run `git status --short`. If the task's files changed, go on to step 7, which checks them. If not, start that implementer again, once, then treat it as `STATUS: BLOCKED`.
7. Check the changed files yourself. Do not trust the reports. Run `git status --short --untracked-files=all`. Done when: every changed file is an allowed file. Cache folders that a test run creates, such as `__pycache__/`, do not count.
   - If a changed file is not allowed: undo it with `git checkout -- <path>` (tracked file) or `rm <path>` (`??` file). A `??` file that was not in your step 2 list was created by this run, so deleting it is allowed. Note `edited <path> outside its Files` for the task whose report lists that path.
8. Run each task's Verify command yourself, one task after another, as `<command>; echo "EXIT CODE: $?"`. Done when: you wrote `Task <n> Verify: pass` or `Task <n> Verify: fail` for each task. Pass means `EXIT CODE: 0` and output that matches the text after `->` on the `- Verify:` line. For a test run the `OK` line is enough: a test count there is a minimum, so more tests pass too and fewer do not.
9. Start the reviewers. For each task whose Verify passed, open `${CLAUDE_SKILL_DIR}/reviewer-prompt.md` and fill one prompt. Send all reviewer calls in a single message, also with `run_in_background: false`. Done when: every reviewer returned a line starting with `VERDICT:`.
   - If a reply has no `VERDICT:` line: send the same prompt to a new reviewer, once. If that reply has none either, treat it as `VERDICT: CHANGES NEEDED`.
10. Fix what failed. A task needs a fix if its Verify failed or its review has a `critical` or `important` finding. Fill `${CLAUDE_SKILL_DIR}/implementer-prompt.md` again with the "Findings to fix" part. Start one new implementer per such task, all in a single message, also with `run_in_background: false`. Then repeat steps 7-9 for those tasks. Done when: every task in the wave passed steps 8 and 9, or is blocked.
    - A task is blocked when it still fails after 2 fix rounds, or when its implementer reported `STATUS: BLOCKED` or `STATUS: TEST_SUSPECT`. Start no fix for a blocked task.
    - `minor` findings and the notes from step 7 need no fix. List them under `Open:` in the Output.
11. Close the wave. Run `W set <plan> <n> done` for each task that passed, and `W set <plan> <n> blocked` for each blocked task. Then commit the passed tasks by the rule below, and go to step 3. Done when: each `W set` printed the new status and you followed the commit rule.
    - Run `git branch --show-current`. If it prints `main`, `master` or nothing: do not commit, unless the user told you in this conversation to commit there. Note `not committed: on <branch>` for the Output.
    - Otherwise, for each passed task, one task at a time: run `git add -- <the task's changed files>`, then `git commit -m "Task <n>: <task title>" -- <the same files>`, then `git show --stat HEAD`. It must list only that task's files. If it lists any other file: stop and ask. The user's `approve` or "run the plan" is their request for these task commits: make them without asking.
    - Never commit a blocked task. Leave its changes in place.
12. Print the report. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report subagent-driven-development --plan <plan>`. Write the lines it printed between its first and last lines (the two `==` lines) as your message, with every `<...>` filled in from steps 4-11, and nothing before or after them. Print it before you open any other skill: it reports the runs you made in steps 8 and 9, so it needs no new check first. If no task is blocked, it is the first text of the same message that opens `clear-coding:verification-before-completion` (step 13). Done when: the filled report is in your reply and no `<...>` is left.
    - If any task is blocked: its `Open:` line holds the question from "Stop and ask", its `Next:` line is `waiting for your answer, then step 3`, and it is your final reply. End your turn.
13. Hand off. Open these skills one after another, in this order. When one ends, come back to this list and open the next one, even if its Output ends with `Next: nothing`. Ask the user something only when the open skill's own "Stop and ask" matches. Never ask "shall I continue?". Done when: the menu of `clear-coding:finishing-a-development-branch` is in your reply.
    1. `clear-coding:verification-before-completion`.
    2. `clear-coding:requesting-code-review` for all changes since `start_commit` in the plan header (`grep -m1 "^start_commit:" <plan>`; the diff is `git diff <start_commit>` plus the new `??` files). Its step 7 opens `clear-coding:receiving-code-review` for the `critical` and `important` findings: finish that skill before item 3, and do not open it a second time.
    3. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain`. If it starts with `docs:`: read `${CLAUDE_PLUGIN_ROOT}/reference/docs-step.md` and follow it to update the docs, then go on to item 4. If its first line is `brain: on`: open `brain:update-docs`, unless its Output is already in this session after the last code change. If it starts with `brain: unavailable`: show the user that whole line unless you showed it earlier in this session, skip this item and go on.
    4. `clear-coding:finishing-a-development-branch`. Its menu is the first question you ask the user in this run.

## Stop and ask

End each question message with the `Next:` line of its row, and end your turn.

- `W check` printed problems. Show them. Ask: fix the plan with `clear-coding:writing-plans` (recommended), or stop here. `Next: waiting for your answer, then step 1`
- At step 2, a changed file is on the `- Files:` line of a `todo` task only. Show it. Ask: "`<path>` already has changes, and Task <n> will edit it. Options: 1) commit or stash it yourself, then say continue (recommended), 2) continue and let Task <n> build on it, 3) stop here." `Next: waiting for your answer, then step 3`
- `W next` printed `auto_execute is false` and the user did not ask to run or execute this plan. Say that auto_execute is false (plan only, or auto-run is off in the settings), and that replying "run the plan" starts it. `Next: waiting for your answer, then step 3`
- A task is blocked when you reach step 12. In the report, show each blocked task with its reason: the failing Verify output, the open findings, or the implementer's `BLOCKED` or `TEST_SUSPECT` line. Ask: fix it yourself and say "continue" (then run `W set <plan> <n> todo` and go to step 3), change the plan with `clear-coding:writing-plans`, or stop here. `Next: waiting for your answer, then step 3`

## Hard rules

- Start all implementers of a wave in a single message. Run tasks one at a time only for a collision named in step 4.
- Never trust a subagent's report. Run every Verify command and `git status` yourself, and undo every change to a file that is not an allowed file.
- A task is `done` only after its Verify passed and its review has no `critical` or `important` finding. Never skip the review.
- In the waves (steps 3-11), never edit code or tests yourself. A new implementer subagent makes every fix, at most 2 fix rounds per task.
- After the last wave, print the Output block first, then follow step 13 to the end. Never write a finishing menu of your own: it comes from `clear-coding:finishing-a-development-branch`.

## Output

Step 12 prints this block with `work.py report`, after the last wave and before you open any other skill. Copy numbers from command output.

```
Result: <one sentence: <done> of <total> tasks done; blocked tasks first>
Plan: <plan>  (<plan progress>)
Waves:
- Wave <k> (parallel | one at a time: <reason> | single task): Task <n>, Task <n>
Tasks:
- Task <n>: done | blocked. Verify: `<command>` -> EXIT CODE <code>. Review: <c> critical, <i> important, <m> minor. Fix rounds: <0-2>. Commit: <hash | not committed: on <branch>>.
Start commit: <start commit>
Changed files:
<changed since start commit>
Old test lines changed:
<old test lines changed>
Open: <minor findings, notes from step 7, reasons for blocked tasks and the question from "Stop and ask", or "nothing">
Notes: <one line the user must know | none>
Next: <clear-coding:verification-before-completion, then the rest of step 13 | waiting for your answer, then step 3>
```
