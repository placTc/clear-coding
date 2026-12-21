---
name: using-git-worktrees
description: Use when work needs its own folder and branch - the user asks for an isolated workspace or a worktree, a plan should run without touching the current checkout, or two branches must be open side by side. You get a ready worktree, set up from the project's lock files, with a record of which tests already fail there.
---
# Using git worktrees

Create a separate folder for a new branch, set it up, and record which tests already fail there, so later work starts from a known state.

A worktree is a second working folder of the same git repo, with its own branch checked out. Edits in it do not change the main folder.

## When to use

- Use when: the user asks for an isolated workspace, a worktree, or a separate folder for a branch.
- Use when: the user or another skill wants a plan run away from the current checkout.
- Do not use when: the branch is finished and its worktree should be merged or removed. Use `clear-coding:finishing-a-development-branch`.
- Do not use when: the user only wants to switch branches in the current folder. Run `git switch <branch>` instead.

## Steps

Run steps 1-4 in the repo's top folder: first run `cd "$(git rev-parse --show-toplevel)"`.

1. Look at where you are. Run these four commands:
   ```sh
   git rev-parse --path-format=absolute --git-dir --git-common-dir
   git branch --show-current
   git worktree list
   git status --short
   ```
   Done when: you have the output of all four.
   - If the two lines of the first command differ: you are already inside a linked worktree (a worktree other than the main folder). If `git branch --show-current` prints the requested branch, or the user named no branch: use this folder, its path is `git rev-parse --show-toplevel`, and go to step 6. Otherwise: stop and ask.
   - If `git status --short` lists files: they stay in this folder and will not be in the new worktree. Step 8 reports them.
2. Choose the branch and the folder. Done when: you have written two lines like these:
   ```
   Branch: feature/csv
   Folder: .worktrees/feature/csv
   ```
   - Branch: the name the user gave. If the user gave none: a short lowercase name for the task, words joined by `-`, for example `csv-export`.
   - Run `git rev-parse --verify --quiet "refs/heads/<branch>"`. If it prints a commit id, the branch exists already: stop and ask.
   - Folder: `.worktrees/<branch>`. If the repo's `AGENTS.md` or `CLAUDE.md` names another folder for worktrees, use that folder followed by `/<branch>`.
   - If the folder exists already (`ls -d <folder>` succeeds): stop and ask. Never delete, empty or reuse it.
3. Check that the folder is git-ignored. Run `git check-ignore -q <folder>; echo "exit $?"`. Done when: it printed `exit 0`, or the user chose option 2 of the ignore question.
   - `exit 0`: the folder is ignored. Go to step 4.
   - `exit 1`: not ignored. A worktree there would show up in `git status` and could be committed by mistake. Stop and ask the ignore question (see "Stop and ask"). Create nothing and change no file before the answer.
   - Answer "1": add the folder's top part with a slash, for example `.worktrees/`, as a new line at the end of `.gitignore` (create the file if it is missing). Run the check again: it must print `exit 0`. Do not commit this change.
   - Answer "2": the folder becomes `../<repo name>-worktrees/<branch>`, where `<repo name>` is the output of `basename "$(git rev-parse --show-toplevel)"`. It is outside the repo, so it needs no ignore check.
4. Create the worktree with git. Run `git worktree add <folder> -b <branch>`. Done when: `git worktree list` shows `<folder>` with `[<branch>]` at the end of its line.
   - The new branch starts at the commit you are on now. If the user named a base branch, add it at the end: `git worktree add <folder> -b <branch> <base>`.
   - Use git even if your harness has a tool that creates worktrees: such a tool may pick its own folder, branch name and start commit, and skip the ignore check.
   - If the command prints `fatal:` or exits non-zero: stop and ask. Do not retry with other options, and do not delete anything it left behind.
5. Move into the worktree. Done when: `pwd` prints the worktree's absolute path and `git branch --show-current` prints `<branch>`.
   - If you have a tool that moves the session into an existing worktree (in Claude Code: `EnterWorktree` with `path` set to the absolute folder path), call it.
   - If you have no such tool, or it fails or is refused: run `cd <absolute folder path>`. If the next command's `pwd` is not that path, start every later command with `cd <absolute folder path> && `.
6. Run the project's setup in the worktree. Use the first row that matches. To find lock files, run this in the worktree's top folder; it prints only the lock files that exist, and nothing if there are none: `git ls-files -- package-lock.json pnpm-lock.yaml yarn.lock bun.lock bun.lockb uv.lock poetry.lock Pipfile.lock Cargo.lock go.sum Gemfile.lock composer.lock`. Run the row of every file it prints. Done when: each command exited 0 and `git status --short` in the worktree lists no file; or you wrote `Setup: none: no lock file`.

   | Found in the worktree | Run |
   |---|---|
   | A setup command named in `AGENTS.md`, `CLAUDE.md`, `README.md` or `Makefile` (for example `make setup`) | that command, and no row below |
   | `package-lock.json` | `npm ci` |
   | `pnpm-lock.yaml` | `pnpm install --frozen-lockfile` |
   | `yarn.lock` | `yarn install --immutable`; if `yarn --version` starts with `1.`: `yarn install --frozen-lockfile` |
   | `bun.lock` or `bun.lockb` | `bun install --frozen-lockfile` |
   | `uv.lock` | `uv sync --locked` |
   | `poetry.lock` | `poetry install` |
   | `Pipfile.lock` | `pipenv sync` |
   | `Cargo.lock` | `cargo fetch --locked` |
   | `go.sum` | `go mod download` |
   | `Gemfile.lock` | `BUNDLE_FROZEN=true bundle install` |
   | `composer.lock` | `composer install` |
   | none of these | nothing. Write `Setup: none: no lock file` |

   - No lock file means no install, even if there is a `pyproject.toml`, `setup.py` or `requirements.txt`. Never create a virtual environment or a lock file, and never add, upgrade or remove a package.
   - If a command fails, or `git status --short` now shows a changed file (often the lock file): stop and ask. Do not try another install command.
7. Run the tests once as a baseline. A baseline is the test result before any change, so later failures can be told apart from old ones. Find the test command in `AGENTS.md`, `CLAUDE.md`, `README.md`, `Makefile` (target `test`), `package.json` (`scripts.test`) or `pyproject.toml`, and run it in the worktree. Done when: you have copied the summary line of its output (for example `FAILED (errors=1)` or `12 passed`) and the name of every failing test, or `none`.
   - If you find no test command: stop and ask.
   - If tests fail: write them down as "failing before any change". Do not fix them and do not change any file.
   - If the tests cannot start (a tool or package is missing): copy the error line as the baseline. Do not install anything to fix it.
8. Report. Run `git -C <main folder> status --short`; the main folder is the first path in `git worktree list`. Fill in the Output block: copy the path and start commit from `git worktree list`, the test line from step 7, and the status lines you just got. Use the first row that matches. Done when: that row is done and every field holds a value from this session's command output.
   - Another skill sent you here: write the Output block yourself, then go back to its next step. Never run `work.py report` here: only the skill that the user or the skill table started prints a report.
   - Otherwise: run `cd "<worktree path>" && python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report using-git-worktrees`. Your reply is the lines it printed between its first and last lines (the two `==` lines), with every `<...>` filled in, and nothing before or after them: no offer or question. Run no command after the report command. Start other work only if the user asked for it.

## Stop and ask

Ask one question, give the options, say which one you recommend, end the message with the `Next:` line of its row, and end your turn.

- The folder is inside the repo and not git-ignored (step 3). Ask the ignore question:
  ```
  `.worktrees/` is not git-ignored, so the new worktree would show up in `git status` and could be committed by mistake.
  1. Add `.worktrees/` to `.gitignore` (recommended). I will not commit that change.
  2. Put the worktree outside the repo, in `../<repo name>-worktrees/<branch>`.
  Which one?
  Next: waiting for your answer, then step 3
  ```
- The branch exists already (step 2). Options: 1. use it: `git worktree add <folder> <branch>` (no `-b`); if `git worktree list` already shows it in a folder, offer that folder instead. 2. Choose a new branch name. `Next: waiting for your answer, then step 2`
- The folder exists already (step 2). Ask for another folder name. Never delete or empty it. `Next: waiting for your answer, then step 2`
- You are inside a linked worktree on another branch (step 1). Options: 1. create the new worktree from the main folder (the first line of `git worktree list`). 2. Keep working here. `Next: waiting for your answer, then step 2`
- `git worktree add`, the setup or an install failed, or changed a tracked file (steps 4 and 6). Quote the `fatal:` or `ERROR` line and ask how to go on. `Next: waiting for your answer, then step <4 or 6: the step that failed>`
- You find no test command (step 7). Ask which command runs the tests, or whether to skip the baseline. `Next: waiting for your answer, then step 7`

## Hard rules

- Never create a worktree inside the repo in a folder that is not git-ignored, unless the user agreed in this conversation.
- Never remove, prune or clean a worktree, branch or folder in this skill. Cleanup belongs to `clear-coding:finishing-a-development-branch`, and a worktree with uncommitted changes is never removed without the user's OK.
- Install only from lock files the project already has. Never add, upgrade or remove a dependency.
- Always run the baseline tests in the new worktree before you report. Record old failures; never fix them here. Never commit in this skill.
- Every value in the report comes from command output in this session. Never end the turn with nothing.

## Output

Step 8 prints this block with `work.py report`: it is your final reply. If another skill sent you here, write it yourself in step 8 and go back to that skill.

```
Result: <one sentence: where you work now, and whether the baseline tests pass>
Worktree: <absolute path, copied from `git worktree list`>
Branch: <git branch --show-current>, started at <short commit id> (<base branch>)
Ignored: yes, already | yes, added `.worktrees/` to .gitignore (not committed) | outside the repo | not checked: already in a worktree
Setup: `<command>` -> <last line of its output> | none: no lock file
Baseline: `<test command>` -> <summary line, copied>
Failing before any change: <test names, or "none">
Left in the main folder: <lines from the step 8 `git status --short`, or "nothing">
Notes: <one line the user must know | none>
Next: work only in <absolute path>. `clear-coding:finishing-a-development-branch` merges or removes it when the branch is done.
```

Example:

```
Result: The worktree is ready at /home/ana/shop/.worktrees/fix/login; 1 of 88 tests already failed before any change.
Worktree: /home/ana/shop/.worktrees/fix/login
Branch: fix/login, started at 3f2a9c1 (main)
Ignored: yes, already
Setup: `npm ci` -> added 412 packages in 9s
Baseline: `npm test` -> Tests: 1 failed, 87 passed, 88 total
Failing before any change: cart.test.js > applies coupon
Left in the main folder: M src/app.js
Notes: none
Next: work only in /home/ana/shop/.worktrees/fix/login. `clear-coding:finishing-a-development-branch` merges or removes it when the branch is done.
```
