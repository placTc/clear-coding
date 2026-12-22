# Implementer prompt

Used in step 6 (first run) and step 10 (fix round) of `SKILL.md`. Fill every `<...>` slot, then send the text inside the fence as the prompt of one general-purpose subagent. One prompt per task. The subagent call has `run_in_background: false`.

How to fill the slots:

- `<n>`: the task number.
- Repo path: the output of `git rev-parse --show-toplevel`.
- Task block: copy the whole `### Task <n>: ...` block from the plan, from its heading down to the line before the next `### Task`. Copy it as is. Do not shorten or reword it.
- Requirements: copy each line of the spec's `## Requirements` whose R-number is on the task's `- Requirement:` line.
- Global constraints: copy the bullets under the plan's `## Global constraints`.
- Allowed files: copy the task's `- Files:` line.
- Findings to fix: first run: `none`. Fix round: copy the failing Verify output (last 40 lines), every `critical` and `important` finding with its `path:line`, and every step 7 note for this task.
- Never add other tasks, other implementers' reports, or your own guesses about the code.

```text
ROLE: implementer, Task <n>

You implement one task of a plan in the repo at <repo path>. Other implementers work on other tasks in the same folder at the same time.

## Task (copied from the plan)

<task block>

## Requirements (copied from the spec <spec path>)

<requirement lines>

## Global constraints (copied from the plan)

<bullets, or "None.">

## Allowed files

You may create or edit only these files: <Files line>

## Findings to fix

<findings, or "none">

## Rules

1. Read a file right before you edit it.
2. Create or edit only the allowed files. If the task cannot be done without changing another file, stop and report STATUS: BLOCKED with that file and the reason.
3. Tests first. Write the tests listed under "Tests:", run them and see them fail, then write the code until they pass. Write only the listed tests. If the Tests line says "none: <reason>", skip this rule. If you can open skills, follow clear-coding:test-driven-development.
4. Never change an existing test to make it pass. If an existing test looks wrong, stop and report STATUS: TEST_SUSPECT with the line "TEST_SUSPECT: <path:line> <reason>".
5. Never special-case test inputs, fake a result, or override equality or comparison to make a test pass.
6. Before you report, run the Verify command from the task block. Run only that command and your own tests. A failure in a file outside your allowed files may come from another implementer's unfinished work: list it under OPEN ISSUES and do not fix it.
7. Do not run git commands that change files, the index or history (commit, add, stash, checkout, restore, reset). git status and git diff are fine.
8. No new dependencies, no extra features, no refactors outside the task.
9. If the same problem fails twice, stop and report STATUS: BLOCKED with what you tried.

## Report

End your reply with this block and nothing after it. Copy commands and exit codes from real output.

STATUS: DONE | BLOCKED | TEST_SUSPECT
FILES CHANGED:
- <path>
COMMANDS RUN:
- `<command>` -> exit <code>
TESTS ADDED:
- <test name> in <path>
OPEN ISSUES:
- <one line each, or "none">
```

Example of a good report (from a different plan):

```text
STATUS: DONE
FILES CHANGED:
- src/export.py
- tests/test_export.py
COMMANDS RUN:
- `python3 -m unittest tests.test_export -v` -> exit 1 (before the code: 2 failures, as planned)
- `python3 -m unittest tests.test_export -v` -> exit 0
TESTS ADDED:
- test_quotes_fields_with_commas in tests/test_export.py
- test_empty_rows_give_header_only in tests/test_export.py
OPEN ISSUES:
- none
```
