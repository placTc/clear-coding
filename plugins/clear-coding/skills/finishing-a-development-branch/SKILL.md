---
name: finishing-a-development-branch
description: Use when the user wants to finish, merge, push, keep or throw away a feature branch or open a merge request, no longer wants the work on it, or when a plan run hands off at its end. Not when the user asks for a review, even one that comes before a merge: that is clear-coding:requesting-code-review. The user gets proof that the tests pass, four fixed choices, and only the chosen one is done.
---
# Finishing a development branch

Prove the branch works, show four fixed choices, and do only the one the user picks.

This is the last skill of the chain in `${CLAUDE_PLUGIN_ROOT}/reference/workflow.md`.

## When to use

- Use when: `clear-coding:executing-plans` or `clear-coding:subagent-driven-development` hands off at the end of a plan.
- Use when: the user says a branch is ready, or asks to merge, push, open a merge request for, keep or discard it.
- Use when: the user no longer wants the work on a branch, for example "I changed my mind about the export". Throwing it away is option 4 of the menu.
- Do not use when: tests fail (use `clear-coding:systematic-debugging`) or plan tasks are still open (use `clear-coding:subagent-driven-development` or `clear-coding:executing-plans`).
- Do not use when: the user only wants a review. Use `clear-coding:requesting-code-review` instead.

## Steps

A worktree is a second checkout of the same repo in its own folder, with its own branch (`clear-coding:using-git-worktrees` makes them).

1. Collect the facts. Run each command below and write down what it gives. Done when: you have `<branch>`, `<base>`, `<n>` commits, `<top>`, `<main path>`, and "worktree: yes" or "worktree: no".
   - First: if the user's message asks for a review, even one that comes before a merge, run none of these commands. Open `clear-coding:requesting-code-review` now, follow it, and stop this skill.
   - If the user no longer wants the work on this branch: undo nothing. No `git revert`, no `git reset`, no edit: the user may want to keep the branch or a part of it. Collect the facts and go on to the menu, where the user picks option 4 or another one.
   - `git branch --show-current` gives `<branch>`. If it prints `main`, `master` or nothing: stop and ask.
   - `git branch --list main master` gives `<base>`: the one name it lists (ignore a `*` or `+` in front). If the user named a base branch, use that one. If it lists both or neither: stop and ask.
   - `git log --oneline <base>..<branch>` gives the commits only this branch has. `<n>` is the number of lines. If it prints nothing and `git status --short` prints nothing too: stop and report that `<branch>` has nothing `<base>` does not have.
   - `git rev-parse --show-toplevel` gives `<top>`, the folder you work in.
   - `git rev-parse --path-format=absolute --git-dir --git-common-dir` prints two lines. If they differ: worktree: yes. If they are the same: worktree: no.
   - `git worktree list`: the path on its first line is `<main path>`, the main checkout. With worktree: no, it is the same as `<top>`.
2. Run the full test suite through `clear-coding:verification-before-completion`. First open it with the Skill tool, even if you already know the test command. Then follow it to run every test of the project, not only the tests of the last task. Run them even if the user says they passed earlier. Done when: you opened that skill with the Skill tool in this turn, and you have the exact command, its exit code and its summary line (for example `Ran 12 tests in 0.03s` and `OK`).
   - That skill says where to find the test command, and to ask if no file names one.
   - That skill hands back at its step 7 and prints no report. Its result goes after `Tests:` in the menu; the menu message holds no other block.
   - If any test fails, or the command cannot run: show no menu. Go to step 12 with `Option: none: tests failed`, the failing test names on the `Tests:` line, and `clear-coding:systematic-debugging` offered on the `Open:` line.
3. Make sure the docs are updated. Done when: the docs step of a `docs:` line is done or skipped, or `brain:update-docs` showed its Output block in this session after the last code change, or the line was `brain: unavailable`.
   - Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain`. If it starts with `docs:`: read `${CLAUDE_PLUGIN_ROOT}/reference/docs-step.md` and follow it to update the docs, then go on to step 4. If it starts with `brain: unavailable`: show the user that whole line unless you showed it earlier in this session, skip this step and go on. If it is `brain: on`: do the next two bullets.
   - `clear-coding:verification-before-completion` usually ran `brain:update-docs` in step 2. If it did not, or code changed after it: open `brain:update-docs` now and follow it. It updates each doc it lists under "Docs to check".
   - KB edits that were in the worktree before this session are no reason to stop or to ask, whoever made them: the menu names them, and step 7 or 8 publishes them.
   - If its Output ends with the ADR question: ask it, wait for the answer, finish `brain:update-docs`, then come back to step 4.
4. Check for uncommitted work. Run `git status --short`. Done when: it prints nothing, or each path it still prints is not yours.
   - Paths you changed in this session (with Edit or Write, a command you ran, or a docs skill): run `git add` with exactly those paths, never `git add -A` or `git add .`. Then `git commit -m "<what changed, under 72 characters>"`, and `git status --short` again.
   - Every other path is not yours. Never stage, commit, stash or delete it. The menu lists it.
5. Print the menu, reply with it and end your turn. Run `cd "<top>" && python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" menu` (add `--base <base>` if the user named the base branch). Your reply is what it printed, with `<test command>` and `<summary line>` filled in from step 2. Done when: your reply holds every one of those lines, it ends with the line `Reply with 1, 2, 3 or 4.`, and the menu command was the last command you ran.
   - Never write the menu from memory and leave no line out: the lines tell the user what each option also does, such as removing a folder or publishing docs.
   - If it prints `ERROR:`: show no menu and do what the error says.
   - Do not push, merge, delete or remove anything in this turn. The menu asks for every OK that steps 7 to 11 need, so ask nothing else.

6. Read the user's reply and pick exactly one row. Done when: you did what that row says.

   - Before step 7, 8 or 10: run the step 1 commands and `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain` again and take every name from that output, never from memory. If `<branch>`, `<base>` or `<n>` differs from the menu the user answered: change nothing, do step 5 again and end your turn. One more commit named `Docs for this change (Brain)` is no difference: the publish in step 7 or 8 made it. A command that pushes, merges, deletes or needs the user's OK is alone in its own Bash call, sent after you read the output of the checks before it. A denied call that holds such a command counts as the attempt.

   | The user's reply | Do this |
   |---|---|
   | `1`, or words that name only option 1 ("merge it locally") | Step 7. |
   | `2`, or words that name only option 2 ("push it", "open a merge request") | Step 8. |
   | `3`, or words that name only option 3 ("keep the branch as it is") | Step 9. |
   | Contains the word `discard` and names no other option | Step 10. |
   | `4` without the word `discard` | Ask: "This deletes `<branch>` and these commits for good: <the lines from `git log --oneline <base>..<branch>`>. Type discard to confirm." End your turn. Read the next reply with this table. |
   | `go on`, after you asked about a failed KB publish | Do the step that asked (7 or 8) from the bullet after the publish. Do not publish again. |
   | Anything else: a question, `ok`, two options at once | Change nothing. Answer a question in 1-2 sentences. Then do step 5 again and end your turn. |

7. Option 1: merge on this machine. Run every git command with `git -C "<main path>"`. Done when: the merge exit code is 0 and the full test suite passed on `<base>` after it. Then go to step 11.
   - Run `git -C "<main path>" status --short`. If it prints anything: stop and ask. Never merge into a checkout with uncommitted work.
   - Only if the last `work.py brain` call of this session printed `brain: on`: publish the KB edits now, while `<branch>` is still checked out. Docs that are published after the merge may never reach the KB. Run `cd "<top>" && python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain publish`, alone in its own Bash call. The user's reply `1` is the OK for this publish, for every KB edit there, whoever made it: the menu said so. Do not ask again and do not leave it out. If it printed an `ERROR:`, `EXIT CODE:`, `brain:` or `docs:` line: do not merge. Stop and ask (see "Stop and ask"). Otherwise go on.
   - Run `git -C "<main path>" checkout <base>`, then `git -C "<main path>" merge <branch>`. Do not run `git pull` or `git fetch`: they use the network.
   - If the merge reports conflicts: run `git -C "<main path>" diff --name-only --diff-filter=U` and copy the list. Run `git -C "<main path>" merge --abort`. Stop and ask. Never resolve conflicts on your own.
   - Run the test command from step 2 in `<main path>`: `cd "<main path>" && <test command>`. If it fails: stop and report. Do not undo the merge yourself.
8. Option 2: push and prepare a merge request. Done when: the push failed and you reported it, or you have the merge request link or command and the description. Then go to step 11.
   - Only if the last `work.py brain` call of this session printed `brain: on`: publish the KB edits now, before the push. Docs that are published after the push may never reach the KB. Run `cd "<top>" && python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain publish`, alone in its own Bash call. The user's reply `2` is the OK for this publish, for every KB edit there, whoever made it: the menu said so. Do not ask again and do not leave it out. If it printed an `ERROR:`, `EXIT CODE:`, `brain:` or `docs:` line: do not push. Stop and ask (see "Stop and ask"). Otherwise go on.
   - Run `git push -u origin <branch>` once. The user's reply `2` is the OK for this one push.
   - If the push fails (exit code not 0, a `fatal:` or `error:` line, or the tool call is denied): do not try again, do not add or change a remote, and do not push in any other way. Copy the error exactly: the `fatal:` or `error:` line, or the denial message if the tool call was denied. Write `No merge request was created.` Skip the rest of this step and step 11. Go to step 12.
   - Link: if the push output has a `remote:` line with a URL (GitLab prints one after "To create a merge request"), copy that URL exactly. Never build a URL yourself.
   - If there is no such line: give the user this command to run, and do not run it yourself: `glab mr create --source-branch <branch> --target-branch <base> --title "<title>"`.
   - Write the title and description. Open `clear-coding:explaining-clearly`. Sources: `git log --oneline <base>..<branch>`, `git diff --stat <base>...<branch>`, the spec if one exists (the `spec:` line of the plan), and the test output from step 2. Use the template below. If no source says why the change was made, write `Why: UNKNOWN` and ask the user to fill it in.

   ```
   Title: <what changed, under 72 characters>

   What changed: <1-3 sentences, or one short list of the main changes>
   Why: <1-2 sentences: the goal from the spec or the user's words>
   How it was tested: `<test command>` -> <summary line>
   ```

9. Option 3: keep the branch. Run nothing that changes the repo. Done when: you have `<branch>` and `<top>` for the report. Skip step 11. Go to step 12.
10. Option 4: discard. Only after a user message that contains the word `discard`. Done when: `git branch -D` printed `Deleted branch <branch>`, or you kept the worktree and the branch because of the first bullet.
    - Only if the last `work.py brain` call of this session printed `brain: on`: run `cd "<top>" && python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain publish --check`. Never run `brain publish` here. Exit code 1 is an answer here, not a failure. Go on only if it printed `Nothing to publish`. Anything else (`Not published:`, an `ERROR:` line, a `brain:` line): keep the worktree and the branch, delete nothing, and tell the user: "The KB edits of this worktree are not published, and removing it deletes them. Run `brain discard-edits` to throw them away, or `brain publish` to keep the features and decisions in them, then ask me to finish again. From Brain 0.3.0 on, the other docs of a discarded branch never enter the KB." Write `Worktree: kept <top>` (`Worktree: none` if worktree: no), that sentence and any `ERROR:` line under `Open:`. Skip the rest of this step and step 11, and go to step 12.
    - If worktree: yes: do step 11 first. If it did not remove the worktree: stop and report. Git cannot delete a branch that a worktree still uses.
    - If worktree: no: run `git checkout <base>`.
    - Run `git -C "<main path>" branch -D <branch>`.
11. Remove the worktree. Do this only if worktree: yes and the option was 1, 2 with a successful push, or 4. Done when: `git -C "<main path>" worktree list` no longer shows `<top>`, or you skipped this step.
    - If `[ -d "<top>/.brain/kb" ] && echo yes || echo no` prints `yes` and the last `work.py brain` call of this session did not print `brain: on`: do not remove the worktree. Write `Worktree: kept <top>` and under `Open:` `worktree kept: <top>/.brain/kb may hold unpublished edits, and nothing can check them now`, skip the rest of this step and go to step 12.
    - Options 1 and 2, only if the last `work.py brain` call of this session printed `brain: on`: run `cd "<top>" && python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain publish --check`. Exit code 1 is an answer here, not a failure. Go on only if it printed `Nothing to publish`. Otherwise do not remove the worktree and do not run `brain publish` now: write `Worktree: kept <top>` and under `Open:` `worktree kept: unpublished KB edits (<the ERROR or WARNING line of the publish in step 7 or 8>)`, skip the rest of this step and go to step 12.
    - Run `git -C "<top>" status --short`. If it prints anything: do not remove the worktree. List those paths under `Open:` in the report.
    - Run `git -C "<main path>" worktree remove "<top>"`. Never add `--force`, even when git's error message suggests it. Options 1 and 2 keep `<branch>`: run no `git branch -d` or `-D` for them.
    - The folder you were in is gone now. Run every later command with `git -C "<main path>"` or after `cd "<main path>"`.
12. Print the report and reply with it. Run `cd "<top>" && python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report finishing-a-development-branch` (`cd "<main path>"` instead if step 11 removed `<top>`). Do this after a failed push too. Your reply is the lines it printed between its first and last lines (the two `==` lines), with every `<...>` filled in, and nothing before or after them. Done when: your reply starts with `Result:`, no `<...>` is left, every command line in it is a command you ran in this session with its real result, and the report command was the last command you ran.

## Stop and ask

Ask one question, give the options, say which one you recommend, end the message with the `Next:` line of its row, and end your turn.

- The current branch is `main`, `master` or none (detached HEAD): ask which branch to finish. `Next: waiting for your answer, then step 1`
- `<base>` is unclear (`git branch --list main master` lists both or neither): ask which branch to merge into. Recommend the one the branch was created from if `git log` shows it. `Next: waiting for your answer, then step 1`
- No file names the full test command: ask for it. Never pick a test command by guessing. `Next: waiting for your answer, then step 2`
- Option 1: the main checkout has uncommitted work, the merge has conflicts (give the file list and say the merge was aborted), or the tests fail after the merge (quote the failing lines). `Next: waiting for your answer, then step 6`
- Step 7 or 8: `brain publish` failed. Say first that nothing was merged (option 1) or pushed (option 2), and copy Brain's `ERROR:` line with its `Fix:`. Then give two choices as `-` bullets, never with numbers (`1` and `2` are menu options): "Fix the error, then reply `1` (`2` for option 2) and I try again (recommended)" and "Reply `go on` and I merge (push) without these docs. They stay in `<top>/.brain/kb`; from Brain 0.3.0 on, a person must enter them later with `brain land <id>`". `Next: waiting for your answer, then step 6`
- The user's reply is not one of the menu options: do step 5 again. Step 6 reads the next reply.

## Hard rules

- Never push, merge, revert or reset commits, delete a branch or remove a worktree before the user picked an option in a reply to the menu, and then do only what that option says. Push the branch only for option 2, and only once. The `work.py brain publish` of steps 7 and 8 (the KB, not the branch) is not this push: the reply `1` or `2` is its OK too. It runs before the merge or the push, never after it.
- Delete a branch only after a user message that contains the word `discard`. A reply of `4` alone is not enough.
- Never use a force option (`--force`, `-f`, `--force-with-lease`), `git reset --hard`, `git clean` or `git stash`, even when git's error message suggests one, and never add or change a remote. The only exception is `git branch -D` in step 10.
- Report what happened from command output. A failed command is reported as failed, with its error line. Say a merge request exists only if the push succeeded and you copied its link from the push output.
- Never stage, commit or delete uncommitted work you did not make in this session. Stage paths by name only.
- If `<top>/.brain/kb` exists: never remove the worktree while its KB edits are not published, because removing it deletes them. When `work.py brain` did not print `brain: on`, nothing can check them: keep the worktree and say why.

## Output

The report, written when the skill ends: after the chosen option, or when tests failed in step 2. Step 12 prints it with `work.py report`: it is your final reply. The block and the example show a run with no docs step. A printed report may also have a `Docs:` line after `Tests:`: fill it, or delete it when the line itself says to.

```
Result: <one sentence: what happened; a failure comes first>
Option: <1 merge | 2 push and merge request | 3 keep | 4 discard | none: tests failed>
Branch: <branch> -> <base>
Tests: `<test command>` -> <summary line>; after merge: <summary line, option 1 only>
Commands:
- `<command>` -> <ok | failed: exit <code>, "<error line>" | failed: denied, "<the denial message, copied>">
Merge request: <link | `glab mr create ...` for you to run | not created: <reason> | not asked>
Merge request text:
<the filled title and description template from step 8 | none>
Worktree: <removed <path> | kept <path> | none>
Not committed: <git status --short>
Open: <what the user can do next | nothing>
Notes: <one line the user must know | none>
```

Example, after a failed push:

```
Result: The push failed, so no merge request was created.
Option: 2 push and merge request
Branch: feature/csv-export -> main
Tests: `python3 -m unittest discover -s tests` -> Ran 12 tests ... OK
Commands:
- `git push -u origin feature/csv-export` -> failed: exit 128, "fatal: 'origin' does not appear to be a git repository"
Merge request: not created: the push failed
Merge request text:
none
Worktree: none
Not committed: clean
Open: add a remote named origin (`git remote add origin <url>`), then choose option 2 again
Notes: none
```
