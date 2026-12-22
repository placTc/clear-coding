---
name: test-driven-development
description: Use when writing or changing code that has behaviour - a new function, a behaviour change, a bug fix once the cause is known, or a plan task with a Tests list - before the first edit to code or tests. Gives a short planned test list, every test seen failing before the code that makes it pass, and a suite with no bloat.
---
# Test-driven development

Plan the tests before any code, then make them pass one at a time: write one test, see it fail, write the least code that passes, tidy up.

Words used here:
- RED: a new test that fails because the behaviour it checks does not exist yet.
- GREEN: the least code that makes that test pass, with every other test still passing.
- Refactor: make the code cleaner without changing what it does, while all tests pass.

In the feature chain (`${CLAUDE_PLUGIN_ROOT}/reference/workflow.md`), plan tasks are built with this skill, and small changes come straight here (rule 6).

## When to use

- Use when: you are about to write or change code that has behaviour: a calculation, a branch, a parser, an API response, an error case.
- Use when: a plan task has a `- Tests:` list, or `clear-coding:systematic-debugging` found a root cause and the fix needs a test that shows the bug.
- Do not use when: the change has no behaviour (docs, comments, a config value). Run the existing tests once after the change instead.
- Do not use when: a bug's cause is not known yet. Use `clear-coding:systematic-debugging` first.
- Do not use when: you cannot write the test list without guessing what the user wants. Use `clear-coding:brainstorming`. A boundary word (`over 100`) is not a guess: take its literal meaning (`> 100`) and give it a boundary test.

## Steps

1. Find the test command and run the tests once, before you change anything. Done when: you know the exact command for one test file and for the whole suite, and you have seen its real output.
   - Look in the plan task's `- Verify:` line, `AGENTS.md`, `CLAUDE.md`, `README.md`, `Makefile`, `pyproject.toml` or `package.json`.
   - If you already changed code for this task before opening this skill: remove that change by hand first. You will write it again, test by test.
   - If tests already fail: do not fix them unless that is the task. List them under "Open".
   - If there is no way to run tests: stop and ask (see "Stop and ask").
2. Write the test list before any code. First read the code you will change and its existing tests. Done when: the list is the first text of the message that makes your next tool call (never a message of its own: a message with no tool call ends your turn), before your first Edit or Write call, one line per test, in this form:
   `<test name> - proves <requirement or behaviour> - fails if <a realistic way the code could break> (<input> must give <exact result>)`
   - Work the result out from the requirement, never from what the code returns.
   - If a plan task has a `- Tests:` list: copy it.
   - Otherwise: one test for the main behaviour first, then one per edge the request names or implies (a limit such as "over 100" needs a test at exactly 100), then one per error case the code must handle.
   - Leave out what an existing test already proves.
   - If an existing test checks behaviour the request changes, or its data now falls under the new rule: note it, and do not edit it. Still put the change in the code the request is about. Never add a parallel function, a flag or a moved limit to keep the old test passing. Step 5 decides what happens to the test.

   Example for "10% off orders over 100":
   ```
   1. test_discount_over_100 - proves orders over 100 get 10% off - fails if the discount is missing or the rate is wrong (200.00 must give 180.00)
   2. test_no_discount_at_100 - proves "over" means more than 100 - fails if >= is used instead of > (100.00 must stay 100.00)
   ```
3. Filter the list: should each test exist? Read `${CLAUDE_SKILL_DIR}/testing-anti-patterns.md` first. Done when: every kept line passes all "Keep" checks and no "Drop" check, and each removed line is written as `dropped: <name> - <reason>`.
   Keep a test only if all of these are true:
   - It protects a requirement, or a bug that could realistically happen.
   - It calls the real public function, class, command or endpoint.
   - It fails if that behaviour breaks.

   Drop it if any of these is true:
   - It tests the language or a framework (a dict keeps a key, argparse reads a flag).
   - It checks a trivial getter or setter, a constant, or that a function exists.
   - It only checks that a mock was called.
   - It pins internals: private names, call order, exact log text.
   - Another test already takes the same code path with other values.

   Also in this step:
   - Mocks (fake objects that stand in for real code) only at true outside boundaries: network, the clock, randomness, paid APIs, and the filesystem when a temp folder will not do. Never mock the code under test or other code in this repo.
   - A small change rarely needs more than 5 new tests. If you have more, merge the ones that share a code path.
4. RED: write ONE test from the list, run it, and read why it fails. Done when: the output shows it failing for the right reason, and you copied the failure line into your reply.

   | It fails with | Do |
   |---|---|
   | An assertion about the missing behaviour, such as `Decimal('200.00') != Decimal('180.00')` | Right reason. Go to step 5. |
   | A compile or import error, `NameError`, `AttributeError`, `SyntaxError`, or a `TypeError` about arguments | Not proof yet. Fix the typo in the test, or, for a new function, add only its signature with a placeholder body (`return None`). Run again. |
   | Nothing: it passes | Break the code on purpose the way its "fails if" says (for example `>` to `>=`), run it and see it fail, undo the break, run it and see it pass. Break and undo by editing the file in place; never copy it outside the repo. If no realistic break makes it fail, drop it. |

   - A plan task that says "add the tests" means this loop, one test at a time.
   - At most 2 tries to get a right-reason failure. Then stop and report the output.
5. GREEN: write the least code that makes this test pass, then run the relevant suite. Done when: the output shows the new test passing and every test that passed in step 1 still passing.
   - Relevant suite: the test files for the code you changed. Run the whole suite if the step 1 run took under a minute.
   - Least code: the simplest general rule from the requirement that makes this test pass, never a value or branch that fits only this test's input. No options, parameters, classes or cases that no test asks for.
   - Never special-case the test's inputs, override equality or comparison, catch and hide an error, skip a test, or weaken an assertion.
   - If an older test now fails, decide with this table:

   | The failing test checks | Do |
   |---|---|
   | Behaviour the request did not ask to change | Your code broke it. Fix the code, never the test. |
   | Behaviour the request changes on purpose, or its data now falls under the new rule by accident | Stop. Do not edit the test. Ask the TEST_SUSPECT question (see "Stop and ask"). |
   | You cannot tell | Treat it as TEST_SUSPECT. |

   - At most 2 fixes for the same failure. Then stop and report it.
6. Refactor: with all tests passing, tidy only the code you wrote for this test: clear names, no duplication, a repeated number becomes one named constant. Run the same suite again. Done when: the suite passes after your last edit, or you wrote `refactor: none`.
7. Repeat steps 4 to 6 for the next test in the list. Keep a status on every line: `todo`, `red`, `green` or `dropped: <reason>`. Done when: no line is `todo` or `red`.
8. Prune. Check every test you added in this task against the step 3 lists again. Merge tests that take the same code path, delete ones that fail a check, and remove debug prints, temp files and commented-out code you added. Run the whole suite. Done when: it passes, and `git status --short` lists only files the task needs.
   - Touch only tests you added in this task. Never delete or change an older test here.
9. Hand back or verify. Use the first row that matches. Done when: that row is done, and every result line you wrote is copied from real output.
   - A plan task started this skill: run `git status --short`, write the Output block yourself, then return to the skill that runs the plan (`clear-coding:subagent-driven-development` or `clear-coding:executing-plans`). Skip step 10. Never run `work.py report` here: only the skill that the user or the skill table started prints a report.
   - A step of another skill sent you here (not `clear-coding:brainstorming`: it hands over for good): run `git status --short`, write the Output block yourself, then go back to that skill's next step. Skip step 10. Never run `work.py report` here: only the skill that the user or the skill table started prints a report.
   - None of the above: open `clear-coding:verification-before-completion` and follow it; its `Next:` line is `back to clear-coding:test-driven-development step 9`. Then go to step 10.
10. Print the report and reply with it. Only after the third row of step 9: run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report test-driven-development`. Your reply is the lines it printed between its first and last lines (the two `==` lines), with every `<...>` filled in, and nothing before or after them. Done when: your reply starts with `Result:`, no `<...>` is left, `Next:` is `nothing`, and the report command was the last command you ran.

## Stop and ask

- TEST_SUSPECT: an older test fails because of the change the user asked for, or its data now falls under the new rule. Run `grep -n '<test name>' <path>` for its line number. Then write the TEST_SUSPECT line on its own, with no label, bullet or bold text before it, like this:
  `TEST_SUSPECT: tests/test_cart.py:12 test_adds_items - its cart (120.00) now gets the discount: expects 120.00, code gives 108.00`
  Then ask which to do:
  1. Change the test's data so it still checks what its name says. Recommend this when its name or comment shows it is about something else.
  2. Change its expected value to the new rule.
  3. Keep the old behaviour: the request is wrong.

  End the message with the line `Next: waiting for your answer, then step 5` and end your turn. Edit that test only after the user picks 1 or 2. Then, in that same turn, run the whole suite, finish every test line still `todo` (steps 4 to 7), and do steps 8 to 10. If you are a subagent, put the TEST_SUSPECT line in your reply and stop.
- There is no way to run tests, and adding one needs a new dependency: ask which test tool to use. `Next: waiting for your answer, then step 1`
- A test needs a fact that neither the request nor the code gives, and a wrong guess means rework (units, a rounding rule the code does not apply yet, what an error looks like): ask one question with 2-4 options and your recommendation. A boundary word such as `over 100` is not such a fact (step 2). `Next: waiting for your answer, then step 2`
- Step 4 or step 5 still fails after 2 tries: show the command and its output, and ask how to go on. `Next: waiting for your answer, then step 4`

## Hard rules

- Write each test and see it fail for the right reason before you write the code that makes it pass. Code written before its test is removed and written again after RED.
- Never change an existing test, fixture or CI config to make it pass. Report `TEST_SUSPECT: <path:line> <reason>` and ask.
- Never special-case test inputs, override equality or comparison, mock the code under test, weaken an assertion, or add a parallel function or flag so an old test keeps passing.
- Keep only tests that protect a requirement or a realistic bug through the real public code. No tests of the framework, of mocks, or of trivial getters.
- Every "fails", "passes" and file list you report is copied from a command you ran in this session.

## Output

The report that ends the skill. Step 10 prints it with `work.py report`: it is your final reply. A plan task, or a step of another skill, writes it yourself in step 9 and goes back; leave out the `Old test lines changed` lines then: the plan's report has them. A Stop-and-ask question is its own message and does not end with this block.

```
Result: <one sentence: what works now and whether the whole suite passes; a failure or an open TEST_SUSPECT comes first>
Tests:
1. <name> - proves <...> - green | dropped: <reason> | TEST_SUSPECT
   RED: `<failure line copied from the run>` | passed at once: broke <how>, saw it fail, undid it
2. ...
Dropped while planning: <name - reason>, or none
Commands:
- `<command>` (before any change) -> <summary line copied>
- `<command>` (after the last edit) -> <summary line copied>
Files changed (git status --short):
<git status --short>
Old test lines changed:
<old test lines changed>
Open: <tests that failed before you started, questions, or "nothing">
TEST_SUSPECT: <path:line> <test name> <reason> | none
Notes: <one line the user must know | none>
Next: <back to the plan runner | back to <skill> step <n> | nothing>
```
