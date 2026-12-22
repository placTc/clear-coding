---
name: dispatching-parallel-agents
description: Use when there are two or more separate problems to fix at the same time - several failing tests, several bugs, several small unrelated fixes - and subagents could work on them in parallel. You get each independent problem fixed by its own subagent, and every result checked by a test run you did yourself.
---
# Dispatching parallel agents

Split two or more independent problems across subagents that run at the same time, then check every result yourself before you report.

A subagent is a helper model you start with a tool call. It sees only the brief you write, not this conversation.

## When to use

- Use when: there are 2 or more problems (failing tests, bugs, small fixes) and some of them might be fixed without knowing about the others.
- Do not use when: there is only one problem. Use `clear-coding:systematic-debugging`.
- Do not use when: you are running the tasks of a plan file. Use `clear-coding:subagent-driven-development`; it decides from the plan what runs in parallel.

## Steps

1. Record the starting point. Run `git status --short`, then the project's full test command. Keep both outputs. Done when: you have the list of changed files and the list of failing tests, both copied from real output.
   - Find the test command in `AGENTS.md`, `CLAUDE.md`, `README.md`, `Makefile`, `package.json` or `pyproject.toml`. If the user named a command, use that one.
   - If you find no test command: stop and ask (see "Stop and ask").
2. List the problems. Give each an id: P1, P2, and so on. For each, write the symptom (test name and error line, copied), the functions it calls (read the test, then follow its calls into the source), and the source files involved. Do not edit anything yet. Done when: the list is in your reply and every problem has all three, taken from files you read.
   - If there is only one problem: stop using this skill and use `clear-coding:systematic-debugging`.

   Example:
   ```
   P1 test_invoice_total: AssertionError: 10.0 != 10.5
      calls: invoice_total() -> parse_price()
      files: shop/invoice.py, shop/money.py
   ```
3. Check every pair of problems with a table, written in your reply in exactly this shape. A sentence that names the groups is not the table. The table is a required record, not the filler that `core.md` forbids. Done when: the table is in your reply and every pair has a row with a verdict.

   | Pair | Same files? | Shared state? | Fixing one may change the other? | Same root cause suspected? | Verdict |
   |---|---|---|---|---|---|
   | P1-P2 | yes: money.py | no | yes | yes: both call parse_price | same group |
   | P1-P3 | no | no | no | no | independent |
   | P2-P3 | no | no | no | no | independent |

   - Shared state means the same database, global variable, config value, environment variable, cache, temp file or port.
   - Same root cause suspected means: the "calls" lines share a function, or the tracebacks end in the same function, or the wrong values look alike.
   - Any "yes" in a row makes the verdict "same group".
   - Write "no" only when the step 2 list or a `grep -n` you ran shows it. Otherwise write "yes".
4. Form groups. Problems with the verdict "same group" share a group, and groups join: P1 with P2 and P2 with P3 make one group of three. Every other problem is a group of its own. Done when: each problem is in exactly one group, and no source file belongs to two groups.
   - If there is only one group: do not dispatch. Fix it yourself with `clear-coding:systematic-debugging`, then do steps 8 and 10.
5. Write one brief per group from the template below. Allowed files are that group's source files from step 2. Done when: every field is filled, no `<...>` placeholder is left (write the real absolute path, not `<repo>`), and no file is in the Allowed files of two briefs.
6. Send all briefs in one message: one subagent tool call per brief, side by side in the same reply, each with `run_in_background` set to false when the tool has that option. In Claude Code the subagent tool is named `Agent` or `Task`. Done when: every brief has a reply, or is marked `rejected: no reply`.
   - Before you send: the step 2 list and the step 3 table must already be in your reply text. If they are not, write them first.
   - Never send one brief, wait for its result, and then send the next.
   - If only some calls went out: send all the missing ones in your next message, and repeat until every brief was sent. This is the only case where briefs go out in more than one message. If a reply came back empty: send that brief again, once.
   - If you have no subagent tool: work through the briefs yourself, one at a time, exactly as written. Then go on with step 7.
7. Check every result against the files. Read each reply, then run `git status --short` and `git diff --stat`. Done when: each brief is marked "accepted" or "rejected: <reason>".
   Reject a result when:
   - the reply does not follow the brief's reply format,
   - its FILES CHANGED line does not match what `git status --short` shows for its Allowed files,
   - it changed a file outside its Allowed files (compare with the step 1 list),
   - it changed a test file, a fixture (test data) or CI config.

   If a result is rejected for a file outside its Allowed files or a test, fixture or CI file: show `git diff -- <file>`, then undo it with `git checkout -- <file>`. Do this only if the file was not in the step 1 list. If it was, stop and ask.
8. Run the proof yourself: every brief's Verify command, then the full test command. Do this even if every reply says the tests pass. Done when: you have the real output of each run and know which tests fail now.
9. Fix what is left. Look at every rejected result, every problem that still fails, and every test that fails now but passed in step 1. Use the traceback or the rejected change to find which group's Allowed files it points to. Done when: the full test command passes, or each remaining failure is marked blocked or TEST_SUSPECT.
   - If a reply says TEST_SUSPECT: do not retry that group. Go to "Stop and ask".
   - If the failure is inside one group's Allowed files: send a new subagent with the same brief, and put the failure output in "Previous attempt". Send all retries of a round in one message, also with `run_in_background` set to false.
   - If the failure touches the files of two groups: those groups were not independent. Fix it yourself with `clear-coding:systematic-debugging`.
   - If a reply says NEEDS_FILE: if no other brief has that file, add it to this brief and retry. If another brief has it, fix it yourself after that group is accepted.
   - A group gets at most 2 attempts in total. After that, mark it blocked with its last error.
   - After each round, do step 8 again.
10. Print the report and reply with it. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report dispatching-parallel-agents`. Your reply is the lines it printed between its first and last lines (the two `==` lines), with every `<...>` filled in, and nothing before or after them. Copy the test result from your last run in step 8. Done when: your reply starts with `Result:`, the step 3 table is under `Independence:`, every problem from step 2 has one line under `Results:`, no `<...>` is left, and the report command was the last command you ran.

### Brief template

Copy this for each group. Replace every `<...>`. The subagent knows nothing else, so the brief must stand alone.

```text
You are fixing <n> problem(s) in the git repo at <absolute repo path>.
You have not seen the earlier conversation. Everything you need is below.

Problems:
- <P-id> <test name or bug>: <error line, copied from the output>
Goal: <what is true when you are done, e.g. "`<verify command>` passes">
Allowed files: <the only files you may edit, comma-separated>
Do not touch: test files, fixtures, CI config, any file not in Allowed files,
  git state (no commit, stash, checkout or reset).
Other agents are editing other files in this repo at the same time.

How to work:
- Find the root cause before you edit. Fix it once, where it starts.
- If you think a test is wrong, do not edit it. Stop and reply with STATUS: TEST_SUSPECT.
- If the fix needs a file that is not in Allowed files, stop and reply with STATUS: NEEDS_FILE.
Verify: run `<command that runs only this group's test files>`.
  Do not run the whole suite: other agents' unfinished edits can break it.
Previous attempt: <on a retry: the failure output, copied. Otherwise: none>

Reply with exactly these five lines and nothing else:
STATUS: fixed | blocked | TEST_SUSPECT | NEEDS_FILE
ROOT CAUSE: <one sentence with path:line>
FILES CHANGED: <comma-separated paths, or none>
VERIFY: `<command>` -> <its last summary line, copied>
NOTES: <for TEST_SUSPECT or NEEDS_FILE: path:line and the reason; otherwise none>
```

## Stop and ask

End each question message with the `Next:` line of its row, and end your turn.

- A reply says TEST_SUSPECT, or you think a test is wrong: finish the other groups first. Then show the user the test line and the reason, and ask whether the test or the code is right. Do not edit the test. `Next: waiting for your answer, then step 9`
- A file you would undo in step 7 already had uncommitted changes in step 1: ask before you undo anything in it. `Next: waiting for your answer, then step 7`
- You cannot find the test command: ask which command proves the problems are fixed. `Next: waiting for your answer, then step 1`
- A fix needs a change the user did not ask for (a public API, a data format, an expected value): ask before you make it. `Next: waiting for your answer, then step 9`

## Hard rules

- Write the step 3 table in your reply before the first subagent call. Never treat two problems as independent unless that table says so. A cell with no evidence for "no" is "yes".
- Send all briefs of a round in one message. Never dispatch them one by one.
- Never believe a subagent's "fixed" or "tests pass". Run the check yourself and quote its output.
- Never change an existing test, fixture or CI config to make it pass. Report `TEST_SUSPECT: <path:line> <reason>`.
- The final reply is the Output block below, every line filled. It copies files from `git status --short` and results from commands you ran.

## Output

Step 10 prints this block with `work.py report`: it is your final reply. Keep the labels and their order.

```
Result: <one sentence: how many problems are fixed; blocked and TEST_SUSPECT ones first>
Problems: <n> in <n> groups; <n> subagents sent in one message | worked in sequence: no subagent tool
Independence:
<the table from step 3>
Results:
- P1 <test name or bug>: fixed | blocked | TEST_SUSPECT - <root cause, path:line> - group <n>
- P2 ...
Checks:
- `<full test command>` -> <summary line copied from your own run>
Files changed (git status --short):
<git status --short>
Open: <what the user must decide, or "nothing">
Notes: <one line the user must know | none>
```
