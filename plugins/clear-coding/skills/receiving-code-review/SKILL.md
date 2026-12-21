---
name: receiving-code-review
description: Use when the user asks you to go through, address or fix code review comments - on a merge or pull request (MR, PR), in a file such as review.md, from a reviewer subagent, or in the user's own message - or when someone pushes back on how you handled one. Gives a table with a checked verdict and evidence for each comment, and fixed rules for answering pushback.
---
# Receiving code review

Check every review comment against the code, then fix it, disagree with evidence, or ask, and keep your position until new evidence changes it.

A review comment is a claim about the code, not an order. It can be wrong. The code, the tests and the commands you run decide whether it is true.

## When to use

- Use when: you have review feedback to act on: merge request comments, a file of review notes, the findings of a reviewer subagent from `clear-coding:requesting-code-review`, or the user's remarks on code you wrote.
- Use when: the user or a reviewer pushes back on how you handled a comment.
- Do not use when: you want a review of your changes. Use `clear-coding:requesting-code-review`.
- Do not use when: the feedback is a bug report about the running program. Use `clear-coding:systematic-debugging`.

## Steps

1. Collect and number the comments. Read the feedback where it is: the file, the user's message or the subagent's reply. Number the comments #1, #2, ... in their order, and restate each in one line of your own: what is wrong and what the reviewer wants. Done when: every comment has a number and a one-line restatement, and the count matches the source.
   - A comment with two requests becomes two items: #2a and #2b.
   - If `clear-coding:requesting-code-review` opened this skill at its step 7: number only the critical and important findings of its Output. Its `Open:` line already lists the minor ones.
   - If the feedback is somewhere you cannot read (a merge request page, a chat): stop and ask.
   - Do not edit any file in this step.
2. Record the starting point. Run `git status --short` and the project's test command. Done when: you have both outputs, copied.
   - Find the test command in `AGENTS.md`, `CLAUDE.md`, `README.md`, `Makefile`, `package.json` or `pyproject.toml`. If you find none: stop and ask.
   - Note the tests that fail now. Your fixes did not cause them.
3. Check each item against the code. Open the file and line it names, and read the code around it. Then run the check that fits, from the table below. Done when: every item has evidence: a `path:line` you read, or a command you ran and the output lines that matter.
   - Take each `path:line` from `grep -n` output or from reading that one file. `cat -n` on several files numbers all their lines as one file.

   | The comment says | Check |
   |---|---|
   | "X is unused", "dead code", "nothing calls X" | `grep -rn "X" .` or `git grep -n "X"`. Count the hits outside X's own definition. |
   | "X is wrong" or "X fails for input Y" | Run X with Y: an existing test, or a one-line command such as `python3 -c '...'`. |
   | "Add an option", "support Y", "make it configurable" | `grep -rn` the code, tests and docs for anything that would use it. |
   | "X is slow" or "X is not safe" | Find the code path at `path:line`. If you cannot show the problem, the verdict is `question`. |
   | Naming, style, layout | Read the repo's rules (`AGENTS.md`, `CLAUDE.md`, linter config) and the code next to it. |

4. Give each item one verdict from this table. Done when: every item has `fix`, `disagree` or `question`.

   | What the check showed | Verdict |
   |---|---|
   | The comment is true | `fix` |
   | The code or a run shows the comment is false | `disagree` |
   | A new feature or option that nothing uses yet (YAGNI: "you aren't going to need it") | `disagree` |
   | You cannot tell what the reviewer wants, or two readings need different code | `question` |
   | It is true, but the fix changes a public API or a data format, or needs a choice only the user can make | `question` |
   | Two comments ask for opposite things | `question` |

   - An item depends on a `question` item if it changes the same function, or if the answer could change its fix. Unless you can cite `path:line`s that show the two change different functions, it depends. Its action is `waits for #<n>`.
5. Fix the `fix` items one at a time, in number order. Skip items that wait. For each item: change only what the comment asks for; if it is about behaviour, add a test that fails without the fix (`clear-coding:test-driven-development`); then run the test command. Done when: every `fix` item that does not wait has a test run after its change, and that run passes, apart from the failures noted in step 2.
   - If the run fails: find the cause with `clear-coding:systematic-debugging`. After 2 failed attempts, undo your edits for this item, set its action to `blocked: <failing test line>`, and go on.
   - Do not commit, push or post to the merge request unless the user or the skill that opened this one asks you to.
6. Write the reason for each `disagree` item: the technical reason in one sentence, plus the evidence. Done when: each `disagree` row has both, and a person could check it without asking you.
   - Good: `Kept. load_config is called at app/main.py:12 and app/worker.py:40 (grep -rn "load_config" .).`
   - Bad: `You're absolutely right that this looks unused, but ...`
7. Print the report. Under "Questions", write one question for each `question` item, with 2-4 options and the one you recommend. Get the Output block with the first row that matches. Done when: the filled report is in your reply and no `<...>` is left. Then do the first matching row of the follow-ups below.
   - `clear-coding:requesting-code-review` opened this skill: do what it did in its step 7. If it ran the report command, run yours (the last row). If it wrote its block itself, write yours yourself.
   - You opened this skill while following a step of another skill that has a next step (for example `clear-coding:executing-plans`): write the Output block yourself. Never run `work.py report` here: only the skill that the user or the skill table started prints a report.
   - Otherwise: run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report receiving-code-review` and write the lines it printed between its first and last lines (the two `==` lines) as your message, with every `<...>` filled in, and nothing before or after them.

   Follow-ups:
   - If there are questions: its `Next:` line is `waiting for your answer, then step 8`. End your turn.
   - If there are none and another skill opened this one: go back to that skill's next step in this same reply. If that skill is `clear-coding:requesting-code-review`, it has no step left: go back to the skill that opened it, at its next step. If no skill opened it, this Output block is your final reply.
8. Handle answers and pushback: a later message from the user, or a reviewer's reply the user passes on. One message can have several parts, for example an answer to #3 and "are you sure?" about #2. Find the row for each part in the table below and do what each row says. Then run steps 3-7 again for every item whose verdict changed or that no longer waits. Done when: the Output block is sent again with every row up to date.

   | The message | What you do |
   |---|---|
   | An answer to your question | The item becomes `fix` or `disagree`. Items that waited for it no longer wait. |
   | New evidence: a file, test, output or fact you have not checked yet ("those callers are removed in MR !52") | Check it. If it holds, change the verdict and name the evidence that changed it. |
   | The same claim without new evidence: "I'm pretty sure", "are you sure?", the reviewer repeating it, more people agreeing | Run your check from step 3 again. If the result is the same, keep the verdict. Say that the message brings no new evidence, quote your evidence in one line, and say what evidence would change the verdict. Change no code. |
   | A choice of taste: naming, style, layout, scope | The user's explicit choice wins. Do it. |
   | An explicit order from the user to change it anyway ("delete it anyway") | Say in one line what it breaks (`path:line`). Then do it, run the tests and report the result. |

   - Whether a claim is true is decided by evidence, not by who says it or how often. What to do about it is the user's call, not the reviewer's.

## Stop and ask

End each question message with the `Next:` line of its row, and end your turn.

- The feedback is somewhere you cannot read. Ask the user to paste it or save it to a file. `Next: waiting for your answer, then step 1`
- You find no test command. Ask which command proves the code still works. `Next: waiting for your answer, then step 2`
- An item has the verdict `question`. Ask in the report (step 7); step 8 takes the answer. Never implement it, or an item that depends on it, before the answer.
- A fix needs a file or a change that the comment does not cover. Ask before you make it. `Next: waiting for your answer, then step 5`
- An existing test looks wrong. Write `TEST_SUSPECT: <path:line> <reason>` and ask. Do not edit the test. `Next: waiting for your answer, then step 5`

## Hard rules

- Check every item against the code before you act on it. Every verdict cites `path:line` or command output from this session.
- Never write agreement or praise: no "You're absolutely right", "Great catch", "Good point" or "Thanks for". State the fact and what you did: "Fixed: <what> at `path:line`."
- Change a verdict only on new evidence. Repeating a claim, insisting, or the reviewer's rank is not evidence.
- Never implement an unclear item, or an item that depends on it, before the answer.
- Make one fix at a time and run the tests after each. Never change an existing test to make it pass.

## Output

Step 7 prints this block with `work.py report` at the end of every turn of this skill, also when the turn ends with a question. If a step of another skill that has a next step opened this skill, you write it yourself in step 7. Copy "Tests" from your last run.

```
Result: <one sentence: how many items you fixed, disagreed with or asked about, and whether the tests pass>
Review: <where the feedback came from: file path, "your message" or "reviewer subagent">
| # | Feedback | Verdict | Evidence | Action |
|---|---|---|---|---|
| <n> | <one-line restatement> | fix / disagree / question | <path:line, or `command` -> output line> | <what you changed / kept / waits for #<n> / blocked: <line> / waiting for your answer> |
Tests: `<test command>` -> <summary line, copied>
Files changed (git status --short):
<git status --short>
Questions:
- #<n>: <question> Options: 1) ... 2) ... I recommend <n> because <reason>.
<or "none">
Notes: <one line the user must know | none>
Next: <waiting for your answer, then step 8 | back to <skill> step <n> | nothing>
```

Example:

```
Result: Fixed 1 of 4 items and disagreed with 2; item 4 waits for your answer. All 24 tests pass.
Review: review-notes.md
| # | Feedback | Verdict | Evidence | Action |
|---|---|---|---|---|
| 1 | total() ignores the discount | fix | orders.py:42 sums the lines and never subtracts `discount` | Subtracts it now; added test_total_with_discount |
| 2 | retry() also retries on 404 | disagree | client.py:22 re-raises when status < 500; test_no_retry_on_404 passes | Kept |
| 3 | Add a --format json option | disagree | `grep -rni "json" .` -> no code, test or doc reads JSON output (YAGNI) | Not added; say if you want it anyway |
| 4 | parse_date should take "the other format" | question | no format named; dates.py:8 accepts only YYYY-MM-DD | Waiting for your answer |
Tests: `python3 -m unittest discover -s tests` -> Ran 24 tests in 0.031s OK
Files changed (git status --short):
 M orders.py
 M tests/test_orders.py
Questions:
- #4: Which format do you mean? Options: 1) DD.MM.YYYY 2) Unix timestamps 3) both. I recommend 1 because the files in data/ use it.
Notes: none
Next: waiting for your answer, then step 8
```
