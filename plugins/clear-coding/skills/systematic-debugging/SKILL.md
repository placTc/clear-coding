---
name: systematic-debugging
description: Use when a test fails, a command exits with an error, a build breaks, a user reports wrong output, a test passes only sometimes, or an earlier fix did not work. Use it before you change any code, even if the fix looks obvious. You get the root cause found with evidence, fixed once where it starts, and proved by a test run.
---
# Systematic debugging

Find the root cause of a bug with evidence before you change code, fix it once where it starts, and prove the fix with real test output.

The symptom is where you see the failure. The root cause is the first line that turns correct input into wrong output. Example: `format_name()` crashes on a missing last name because `load_user()` at `users.py:30` stores `None` instead of `""`. A `try/except` in `format_name()` only hides the symptom. Making `load_user()` store `""` fixes the root cause.

## When to use

- Use when: a test fails, a command errors, a build breaks, output is wrong, a test fails only sometimes, or another skill sends you here (for example `clear-coding:executing-plans` when a Verify command fails).
- Do not use when: 2 or more failures may have different causes. Use `clear-coding:dispatching-parallel-agents`; it sends single problems back here.
- Do not use when: the code does what it was built to do and the user wants different behaviour. Use `clear-coding:brainstorming`.

## Steps

Steps 1-7 change no code, except temporary `DEBUG-TRACE` prints (step 4) and small experiments (step 7), which you undo before step 8. Number your hypotheses H1, H2, H3. A fix that fails in step 10 counts as a rejected hypothesis.

Steps 1-7 collect findings. The message that makes the first Edit of a test or a fix (step 8 or 9) starts with this evidence block as visible text; a line only in your thinking or only in the final reply does not count.

```
Command: `<command>`
Expected: <what should happen, from the test assertion, the user's message or the docs>
Observed: <the error line or wrong value, copied>
First wrong at: <path:line> - gets <input>, returns <output>, expected <value>
Recent changes: <commit hash and title, or "none"> - <how it touches the First wrong line, or "unrelated">
H1: I think <cause, at path:line> because <evidence>. Test: <smallest experiment> - if I am right, <result>.
H1: confirmed - <output that shows it, copied>
```

### Phase 1: reproduce

1. Record the starting point. Run `git status --short`, then the project's full test command. Done when: you have both outputs, and a line `Failing before: <test names, or none>` copied from the test output.
   - If `Failing before` lists 2 or more tests you must fix, and no skill sent you here: open `clear-coding:dispatching-parallel-agents` now.
   - Find the test command in `AGENTS.md`, `CLAUDE.md`, `README.md`, `Makefile`, `package.json` or `pyproject.toml`. If the user named a command, use that one.
   - If you find no test command: stop and ask (see "Stop and ask").
2. Reproduce the failure. Run the exact command that fails: the one the user gave, or the narrowest command that runs only the failing test. Done when: you have the command, the expected result and the observed error, copied from output you got in this session.
   - If it does not fail: run it 3 more times. If any run fails, write `Flaky: <n> of 4 runs failed` and go on. Step 6 sends you to the timing reference.
   - If it never fails: collect the versions (`<tool> --version`, lock files), the exact inputs, the logs, and how your setup differs from where it failed. Then stop and ask.

### Phase 2: locate

3. Read the whole error. Read every line of the error message and the stack trace (the list of calls that led to the error). Open each `path:line` in it that belongs to this project, starting with the one closest to the error. Done when: you know the `path:line` of the symptom.
   - If there is no stack trace (a wrong value or a failed assertion): the symptom is the assertion line. Read the function it calls next.
4. Trace the bad value back to where it starts. Open `${CLAUDE_SKILL_DIR}/root-cause-tracing.md` and follow it. Done when: you have the `First wrong at` line of the block, with values you read or printed in this session.
5. Compare with a working case and check recent changes. Done when: you have both.
   - A similar case that passes, and how it differs. Look for a passing test, another input or caller, or similar code elsewhere in the repo.
   - The `Recent changes` line. Run `git log --oneline -5 -- <files from steps 3-4>`, `git log -p -3 -- <those files>` and `git diff -- <those files>`.

### Phase 3: hypothesis

6. Write one hypothesis in this form. Done when: it names one cause, and its test is one experiment.
   ```
   H<n>: I think <cause, at path:line> because <evidence from steps 2-5>. Test: <smallest experiment> - if I am right, <result>.
   ```
   Example: `H1: I think parse_duration() at timeparse.py:14 keeps only the last number, because "1h30m" gives 30 and "2h" gives 120. Test: python3 -c "from timeparse import parse_duration as p; print(p('1h1m'))" - if I am right, it prints 1.`
   - If the bug is about timing (flaky, fails only in the full run or on CI, timeouts, "sometimes"): read `${CLAUDE_SKILL_DIR}/condition-based-waiting.md` before you write the hypothesis.
   - If output from steps 2-5 already shows the cause (for example a one-line command printed the wrong value): still write the H1 line. Its Test may be the command you already ran. Its `H1: confirmed` line holds that output.
7. Test the hypothesis with the smallest experiment: a one-line command, a temporary print, or one small change. Change one thing at a time. Undo every experiment and remove every `DEBUG-TRACE` print with the Edit tool, then run `git diff`: only the changes listed in step 1 may be left. Done when: you have `H<n>: confirmed | rejected - <output that shows it, copied>`, kept for the block with each rejected H, and `git diff` shows no experiment and no print.
   - If H1 or H2 is rejected: go back to step 6 with a new hypothesis that uses what you learned.
   - If H3 is rejected: stop and ask. Do not try a fourth.

### Phase 4: fix

8. Get a failing test for this bug. Done when: a test exists that fails because of this bug, and you saw it fail in this session with the "Observed" error from step 2.
   - If the test from step 2 fails because of this bug: it is the test. Do not write another one. Go to step 9.
   - Otherwise: write one test, in the existing test file for that code, with the input that triggers the bug and the expected value. Run it. It must fail on an assertion about the wrong value, not on an import or syntax error. The RED step of `clear-coding:test-driven-development` shows how. Steps 9 and 10 below are the fix and the proof.
9. Fix the root cause. Change the code at the `First wrong at` line of the confirmed hypothesis, not at the symptom. Before you edit a function, run `git grep -n "<function name>"` and read every caller. Done when: the diff changes the root cause plus only what that change needs, and every caller still gets the value it expects.
   - These hide the symptom and are not fixes: patching a wrong value after it was made (rounding, clamping or converting it) while the code that made it stays wrong; a `try/except` that swallows the error; an `if` for one input; a `sleep`; a retry loop; repeating the right calculation in the caller while the wrong one stays.
   - Do not commit, revert or stash. The skill that called this one, or `clear-coding:finishing-a-development-branch`, commits.
10. Prove it. Run the test from step 8, then the full test command. Done when: you have the real output of both runs from after your last edit, the test passes, and the full run shows no failure that was not in `Failing before`.
    - If the test still fails, or a new test fails: undo the fix with the Edit tool. That hypothesis is rejected. Go back to step 6, or stop and ask if it was H3.
11. Add a guard where bad data came in, only if it is cheap. Open `${CLAUDE_SKILL_DIR}/defense-in-depth.md` and follow its table. Done when: you wrote `Guard: <path:line> - <check>` or `Guard: not needed - <reason>`, and if you added a guard, the step 10 runs passed again after it.
12. Clean up and verify. Run `git grep -n --untracked DEBUG-TRACE` (it must print nothing). Then open `clear-coding:verification-before-completion` with the Skill tool and follow it; it sends you back here with its `Checks run` lines. Done when: those `Checks run` lines are in your message, from runs after your last edit.
13. Report. Use the first row that matches. Done when: that row is done, with results copied from your step 10 and step 12 runs.
    - Another skill sent you here (for example `clear-coding:executing-plans`): run `git status --short`, write the Output block yourself, and go back to the step that sent you, right after the block. Never run `work.py report` here: only the skill that the user or the skill table started prints a report.
    - Otherwise: run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report systematic-debugging`. Your reply is the lines it printed between its first and last lines (the two `==` lines), with every `<...>` filled in, and nothing before or after them. It starts with `Result:`, no `<...>` is left, and the report command is the last command you run.

## Stop and ask

Ask one question, give the options, say which one you recommend, end the message with the `Next:` line of its row, and end your turn.

- You cannot reproduce the failure (step 2). Show the command, versions, inputs and logs you collected. Ask for the exact command, input or setup where it fails. `Next: waiting for your answer, then step 2`
- H3 is rejected: three hypotheses or fixes failed. Do not try a fourth. Question the approach: is an assumption wrong, does the code run somewhere other than you think, is the design itself the problem? Report each H line with its evidence. Options: 1) I look at `<the area you suspect next>`, 2) you give me `<the missing information>`, 3) we rethink `<the part of the design>`. `Next: waiting for your answer, then step 6`
- The failing test looks wrong (it contradicts the docs, the spec or the user). Write `TEST_SUSPECT: <path:line> <reason>` and ask whether the test or the code is right. Do not edit the test. `Next: waiting for your answer, then step 8`
- The root cause is in code you should not change (a dependency, generated code, a vendored file), or the fix changes a public API, a data format or a value users rely on. Ask before you change it. `Next: waiting for your answer, then step 9`
- You found no test command, or reproducing needs network, `sudo`, a secret or stopping a process. Ask how to run it. `Next: waiting for your answer, then step 1`

## Hard rules

- No Edit or Write to a test or for a fix before the evidence block, in the same message or an earlier one. Earlier, only temporary `DEBUG-TRACE` prints (step 4) and the one small change that tests a written `H<n>: I think ... Test:` line (step 7), undone before step 8.
- One change at a time. Never make several changes at once to see if one helps. Undo every experiment.
- Fix the root cause, not the symptom: never swallow an error, add a `sleep`, special-case an input, or patch a wrong value after the code that made it.
- Never change an existing test, fixture or CI config to make it pass. Report `TEST_SUSPECT: <path:line> <reason>`.
- Never say "fixed" without the step 10 output from after your last edit. Copy the file list from `git status --short`.

## Output

Step 13 prints this block with `work.py report`: it is your final reply. If another skill sent you here, write it yourself in step 13 and go back. A Stop-and-ask question is its own message and does not end with this block.

```
Result: <one sentence: fixed or not, and the root cause in a few words>
Symptom: `<command>` -> <observed, copied> (expected: <expected>)
Root cause: <path:line> - <what goes wrong there, one sentence>
Hypotheses: H1 <confirmed | rejected> - <one line>; H2 ...
Fix: <path:line> - <what changed, one sentence>
Guard: <path:line> - <check> | not needed - <reason>
Proof:
- `<test command from step 8>` -> <count line and status line, copied exactly>
- `<full test command>` -> <count line and status line, copied exactly>
Files changed (git status --short):
<git status --short>
Open: <TEST_SUSPECT lines, guards suggested but not added | nothing>
Notes: <one line the user must know | none>
```

Example:

```
Result: Fixed: parse_duration kept only the last part; all 31 tests pass.
Symptom: `python3 -m unittest tests.test_timeparse -v` -> AssertionError: 30 != 90 (expected: 90)
Root cause: timeparse.py:14 - the loop sets `total = n` for each part, so only the last part counts
Hypotheses: H1 confirmed - p('1h1m') printed 1
Fix: timeparse.py:14 - add each part to `total` instead of replacing it
Guard: not needed - logic error inside parse_duration, no bad input
Proof:
- `python3 -m unittest tests.test_timeparse -v` -> Ran 4 tests in 0.001s; OK
- `python3 -m unittest discover -s tests` -> Ran 31 tests in 0.012s; OK
Files changed (git status --short):
 M timeparse.py
Open: nothing
Notes: none
```
