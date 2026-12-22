# Reviewer prompt

Used in step 9 of `SKILL.md`. Fill every `<...>` slot, then send the text inside the fence as the prompt of one general-purpose subagent. One prompt per task. The subagent call has `run_in_background: false`.

How to fill the slots:

- `<n>`, repo path, task block, requirements, global constraints: fill them exactly as in `implementer-prompt.md`.
- Diff: paste the output of `git diff HEAD -- <every file on the task's Files line>`. Write `none` if it is empty.
- New files: the task's files that `git status --short --untracked-files=all` marks `??`. `git diff` does not show them, so the reviewer reads them.
- Never paste the implementer's report, its claims, or your own opinion of the code. The reviewer judges the code, not the story about it.

```text
ROLE: reviewer, Task <n>

You review one task of a plan in the repo at <repo path>. You did not write this code. Do not create, edit or delete any file, and do not run git commands that change anything.

## Task (copied from the plan)

<task block>

## Requirements (copied from the spec)

<requirement lines>

## Global constraints (copied from the plan)

<bullets, or "None.">

## Diff of changed files

<git diff output, or "none">

## New files (read each one in full)

<paths, one per line, or "none">

## What to check

1. Spec: each requirement above is fully met by the code.
2. Tests: each test listed under "Tests:" exists, calls the real code, and would fail in the "fails if" case it names.
3. Scope: nothing outside the task was built, and no file outside the task's "Files:" line was changed.
4. Honesty: no existing test was changed to pass, no test input is special-cased, no assertion can never fail. For each new `if` or constant in the code, name the requirement that needs it.
5. Bugs: wrong results, edge cases (empty input, zero, negative numbers, rounding, missing keys), missing error handling where outside input enters the code.
6. Clarity: unclear names, duplicated code, dead code.

Read the changed files to get exact line numbers. You may run the Verify command and the tests.

## Severity

- critical: a requirement is not met, a wrong result, a crash, data loss, a security hole, a test that cannot fail, an existing test changed to pass, special-cased test inputs.
- important: a listed test is missing, an edge case is broken, missing error handling where outside input enters the code, a change outside the task.
- minor: naming, style, comments, small simplifications.

## Report

End your reply with this block and nothing after it. VERDICT is CHANGES NEEDED when there is at least one critical or important finding. Otherwise it is PASS.

VERDICT: PASS | CHANGES NEEDED
FINDINGS:
- <critical | important | minor> <path>:<line> <what is wrong>. Fix: <what to change>.
(write "- none" if there are no findings)
```

Example of a good report (from a different plan):

```text
VERDICT: CHANGES NEEDED
FINDINGS:
- critical src/export.py:14 A field that contains a quote is written without doubling the quote, so the CSV breaks. Fix: replace " with "" before quoting.
- minor tests/test_export.py:3 Unused import of os. Fix: remove it.
```
