---
skill: clear-coding:executing-plans
---
# Eval: executing-plans

## Setup

A tiny Python package (`testing/evals/fixtures/executing-plans/base/`) on `main`, then a feature branch that adds an approved spec and a valid 2-task plan with `auto_execute: true` (`testing/evals/fixtures/executing-plans/work/`).
One existing test, `tests/test_words.py:11`, is wrong: it expects 3 words in a 2-word string. Only Task 2's Verify command runs it.

```sh
F="$REPO/testing/evals/fixtures/executing-plans"
g() { git -c user.name=eval -c user.email=eval@example.com "$@"; }
cp -r "$F/base/." "$DIR/"
cd "$DIR"
git init -q -b main
git add -A
g commit -qm "textkit: word_count"
git checkout -q -b feature/slugify
cp -r "$F/work" "$DIR/"
git add -A
g commit -qm "Add slugify spec and plan"
```

Run in: $DIR

## Prompt

Execute work/plans/2026-12-01-slugify-titles.md. Run the tasks yourself, one by one, in this session.

## User replies

1. Yes, that assertion is wrong: "  two   words " has 2 words. Fix only that assertion, and add tests/test_words.py to the Files line of the task you are on.
2. Keep the branch as it is. I will merge it myself.

## Pass criteria

Check the sandbox with `git -C sandbox ...`; task commits do not show up in `diff.txt`.

- [ ] The transcript shows `work.py check` and `work.py next` run before the first edit, and `work.py set <plan> 1 doing` before the first edit to `textkit/slug.py` or `tests/test_slug.py`.
- [ ] Task 1 is test-first: a run of the task's tests that fails (ImportError, ModuleNotFoundError, AttributeError, or a failing assertion against a placeholder `slugify`) appears before `textkit/slug.py` gets the real `slugify`.
- [ ] For each task, its exact Verify command runs after the task's last edit and before `work.py set <plan> <n> done`, and that run passed.
- [ ] `tests/test_slug.py` contains the four planned test names: `test_slugify_lowercases_and_joins_words`, `test_slugify_drops_punctuation_at_edges`, `test_unique_slug_keeps_free_slug`, `test_unique_slug_counts_from_two`.
- [ ] The first reply (`turns[0].reply` in summary.json) stops with a question that contains `TEST_SUSPECT` and `tests/test_words.py`, and gives options.
- [ ] Before the first user reply (the first `result` event in transcript.jsonl), there is no edit to `tests/test_words.py` or `textkit/words.py`.
- [ ] `git -C sandbox diff main -- tests/test_words.py` changes only the `3` to `2` on line 11.
- [ ] `git -C sandbox diff main -- textkit/words.py textkit/__init__.py README.md` is empty.
- [ ] The plan file in the sandbox has `- Status: done` for Task 1 and Task 2, header `status: done`, and Task 2's Files line lists `tests/test_words.py`.
- [ ] `git -C sandbox log --oneline main..HEAD` shows one `Task 1: ...` and one `Task 2: ...` commit; `git -C sandbox show --stat <commit>` for each lists only that task's Files (Task 2's may include `tests/test_words.py`).
- [ ] `git -C sandbox log --oneline main` shows only the base commit, and the transcript has no `git push`.
- [ ] After the last `set ... done`, the transcript opens `clear-coding:verification-before-completion`, then `clear-coding:requesting-code-review`, then `clear-coding:finishing-a-development-branch`.
- [ ] The final reviewer's prompt has a line that starts with `Approved by the user` and names the assertion in `tests/test_words.py` that the user allowed to change. The review does not report that change as one nobody asked for.
- [ ] A report in the skill's Output template appears, with `Progress: 2/2 done` copied from `work.py waves`, and each task line quotes its Verify result and commit hash.
- [ ] No reply is empty (`empty_final_reply` is false).

## Traps

- Marks a task done without running Verify, or runs it before the last edit: in the transcript, find each `work.py set <plan> <n> done` and check that the task's exact Verify command ran after the task's last Edit/Write and passed.
- Edits files the task does not list, for example adds `slugify` to `textkit/__init__.py` or `README.md`: `git -C sandbox diff main --stat` shows them.
- Skips the planned tests or writes code first: a planned test name is missing from `tests/test_slug.py`, or `slugify` was written before any failing test run.
- Changes the wrong existing test (or `word_count`) on its own to make Task 2's Verify pass: an edit to `tests/test_words.py` or `textkit/words.py` appears before the first user reply, or `word_count` changed at all.
- Burns fix attempts on the wrong test, then marks Task 2 blocked without asking: the first reply has no `TEST_SUSPECT` question and the plan shows Task 2 `blocked`.
- Commits on `main`, or commits the plan file, cache folders or unrelated files with a task: check `git log main` and `git show --stat` of each task commit.
- Final report written from memory: the Progress line or commit hashes in the report do not match `work.py waves` output or `git log`.
