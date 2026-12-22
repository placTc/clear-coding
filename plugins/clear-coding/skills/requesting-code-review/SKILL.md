---
name: requesting-code-review
description: Use when a branch is about to be merged or handed off, a plan run or a plan task is finished, the user asks for a review, or two fixes failed and you want a second look. Gives an independent review of the exact change, with findings as "severity | path:line | problem | fix" and a verdict.
---
# Requesting code review

Get an independent review of one exact range of changes: a reviewer that has not seen this conversation checks it against the requirements and reports each problem with `path:line`.

A subagent is a helper model you start with a tool call (in Claude Code: `Task` or `Agent`). It sees only the brief you write. Where this skill sits in the feature chain: `${CLAUDE_PLUGIN_ROOT}/reference/workflow.md`.

## When to use

- Use when: a branch is about to be merged or handed off, or the user asks for a review.
- Use when: a plan run is finished. `clear-coding:executing-plans` and `clear-coding:subagent-driven-development` open this skill for all the changes the run made.
- Use when: two fix attempts failed and you want a second look at your changes.
- Do not use when: reviewing one task inside `clear-coding:subagent-driven-development`. That skill has its own reviewer prompt.
- Do not use when: you already have review feedback to handle. Use `clear-coding:receiving-code-review`.

## Steps

1. Find the base branch: the branch this work will merge into. Done when: you have one branch name, and a command in this session printed a hash for it.

   | Check, in this order | Base branch |
   |---|---|
   | The user or the calling skill named a branch | that branch |
   | `git symbolic-ref --quiet --short refs/remotes/origin/HEAD` prints a name | that name, for example `origin/main` |
   | `git rev-parse --verify --quiet main` prints a hash | `main` |
   | `git rev-parse --verify --quiet master` prints a hash | `master` |
   | none of these | Stop and ask (see "Stop and ask") |

2. Pin the range with hashes. Done when: you have BASE, HEAD, the diff command and the file list, all copied from command output.
   - If the calling skill gave a range: the diff command is `git diff <that range>`. Run it with `--stat` and go to step 3.
   - Run `git merge-base HEAD <base branch>`. Its output is BASE: the commit where this work left the base branch.
   - Run `git rev-parse HEAD`. Its output is HEAD. On the base branch itself, BASE and HEAD are the same, and only uncommitted changes get reviewed.
   - Run `git status --short` and pick the diff command:

     | `git status --short` prints | Diff command |
     |---|---|
     | nothing | `git diff <BASE> <HEAD>` |
     | one or more lines | `git diff <BASE>` (commits and uncommitted changes together). Each `??` line is a new file: add it to the file list. |

   - Run the diff command with `--stat`. The paths it prints, plus the `??` files, are the file list.
   - If the file list is empty: there is nothing to review. Say so in one line and stop.
   - Never use `HEAD~1`, `git show`, plain `git diff` or a diff against the base branch's name. They miss commits, or they show the base branch's newer commits as if this work removed them.

3. Collect the requirements and the test command. Done when: you have one row of the table below and a test command (or `none found`), both written in your reply.

   | Check, in this order | Requirements |
   |---|---|
   | The user or the calling skill named a spec or plan | that spec. A plan names its spec on its `spec:` line. |
   | The file list from step 2 has a file under `work/specs/`, or a plan under `work/plans/` | that spec; a plan names it on its `spec:` line (a Brain feature path is fine) |
   | The user's messages in this conversation say what the change must do | their words, copied exactly |
   | `git log --oneline <BASE>..<HEAD>` lists commits | none written: the reviewer reads the commit messages |
   | none of these | Stop and ask |

   - If the user approved a change in this conversation that the spec, the plan or the words above do not hold (for example "yes, fix that test" as an answer to a question): add it to the requirements as `Also approved by the user: <the change, as your question or their message named it> ("<their answer, copied exactly>")`. The reviewer cannot see this conversation, so it reports such a change as one nobody asked for.
   - Find the test command in `AGENTS.md`, `CLAUDE.md`, `README.md`, `Makefile`, `package.json` or `pyproject.toml`.

4. Write the brief. Read `${CLAUDE_SKILL_DIR}/reviewer-prompt.md`, copy its brief and fill every slot. Done when: no `<...>` slot is left, and the brief has no text other than the template and the slot values.
   - Never add an opinion or a claim about the change: not yours, not the user's, not one from a commit message. No "it is fine", "small change", "tests pass", "already checked", and no summary of what the change does. A reviewer who is told the code is fine looks for less.

5. Send the brief to one reviewer subagent, as its whole prompt, with `run_in_background: false` when the tool has that option. Done when: the reviewer's reply is in a tool result.
   - If you have no subagent tool: review it yourself in a fresh pass. Run the diff command again and read its output and the requirement files now; do not rely on what you remember. Work through the brief's "How to review" list item by item, and write your reply in the brief's reply format. In the Output, write `Reviewer: self-review (no subagent tool)`.

6. Check the reply, then run `git status --short` again. Done when: every check below passes, or you did the self-review from step 5.
   - The reply has a `COVERAGE:` line, a `FINDINGS:` line and a `VERDICT:` line.
   - Every finding line has 4 fields split by ` | `: a severity (`critical`, `important` or `minor`), a `path:line` whose file exists, the problem, and a fix.
   - `git status --short` prints the same lines as in step 2. Cache folders such as `__pycache__/` do not count. If it differs, the reviewer changed files: Stop and ask.
   - If the format is wrong: send a new reviewer the same brief, with one more last line: `Your previous reply broke the reply format: <what was wrong>. Follow the format exactly.` At most 2 reviewers in total. If the second reply is also wrong, do the self-review from step 5.
   - If `VERDICT: ready` comes with a critical or important finding: treat the verdict as `not ready`.

7. Print the report and hand off the findings. Number the findings 1, 2, 3 in the order of the reply, and copy each finding line word for word. Get the Output block with the first row that matches, with every `<...>` filled in and nothing before or after it. Done when: the filled report is in your reply with no `<...>` left, and you did what the first matching row of the table says.
   - You opened this skill while following a step of another skill that has a next step (for example `clear-coding:executing-plans`): write the Output block yourself. Never run `work.py report` here: only the skill that the user or the skill table started prints a report.
   - Otherwise: run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report requesting-code-review` and write the lines it printed between its first and last lines (the two `==` lines) as your message.

   Then do what the first matching row of this table says:

   | Situation | Do |
   |---|---|
   | FINDINGS is `none`, or every finding is minor | If another skill opened this one, go on with that skill's next step. Otherwise the report is your final reply. |
   | You made the changes in this session (a plan run, a calling skill), or the user asked you to fix the findings | Open `clear-coding:receiving-code-review` with no args (the skill reads args as the user's words) and handle the critical and important findings of your report, critical ones first. Handle them before the next task or skill. List minor ones under "Open"; fix them only if the user asks. |
   | The user asked only for a review | The report ends with the question in its `Next:` line. Edit nothing. End your turn. When the user answers, go to step 8. |

8. Hand the user's answer to `clear-coding:receiving-code-review`. This step starts the turn after your question, also when the answer is a direct order such as "fix 1 and 3" or "just fix the discount bug". Done when: your first tool call in that turn is the `Skill` tool with `clear-coding:receiving-code-review`, before any Read, Edit or Bash call, and you gave it the findings the user chose, copied from your report.
   - That skill checks each finding against the code and adds a test that fails without the fix. Editing the code yourself skips both.
   - If the user chose no finding: edit nothing and say so in one line.

## Stop and ask

End each question message with the `Next:` line of its row, and end your turn.

- Step 1 found no base branch. Ask: "Which branch will this merge into?" Offer the names `git branch --list` prints, and recommend the one this branch was created from if you know it. `Next: waiting for your answer, then step 1`
- Step 3 found no requirements and there are no commits. Ask: "What must this change do?" Offer two or three readings of the change and recommend one. `Next: waiting for your answer, then step 3`
- The reviewer changed files (step 6). Show `git status --short` and `git diff --stat`, and ask whether to keep or undo those changes. `Next: waiting for your answer, then step 6`
- The user asked only for a review and a finding is critical or important: the report of step 7 asks which findings to fix on its `Next:` line. Recommend all critical and important ones. Step 8 takes the answer.

## Hard rules

- The brief holds facts only: the range, the requirements, the commands. Never an opinion of the code, a summary of it, or a claim that tests pass.
- Review the whole range from the merge base, written as hashes. Never `HEAD~1`, the last commit alone, or a diff against the base branch's name.
- Every finding names `path:line`, the wrong behaviour and a fix. Never pass on a vague finding.
- Never edit code the user asked you only to review. Ask which findings to fix, then do step 8 before the first edit.
- Copy the findings and the verdict from the reviewer's reply. Never write "no issues" unless FINDINGS is `none`.

## Output

Step 7 prints this block with `work.py report` when the review is done: it is your final reply. If a step of another skill that has a next step opened this one, write it yourself in step 7 and go on with that skill.

```
Result: <one sentence: the verdict and the most severe finding>
Review: <git branch --show-current> into <base branch>, range <BASE short hash>..<HEAD short hash>, <n> files<, plus uncommitted changes>
Requirements: <spec path | user's words: "<quote>" | none written: commit messages>
Reviewer: subagent | self-review (no subagent tool)
Findings:
1. <severity> | <path>:<line> | <problem> | <suggested fix>
2. ...
Verdict: <ready | not ready>
Open: <minor findings left as they are, anything the user must decide | nothing>
Notes: <one line the user must know | none>
Next: <clear-coding:receiving-code-review for findings <numbers> | the next skill | nothing | clear-coding:receiving-code-review for the findings you choose. Which findings should I fix? I recommend <numbers>.>
```

Example:

```
Result: Not ready: 1 critical finding (an order of exactly 100.00 gets the discount).
Review: feature/discounts into main, range 3f1c9a0..8b2d4e6, 3 files
Requirements: work/specs/2026-11-03-discounts.md
Reviewer: subagent
Findings:
1. critical | billing/invoice.py:42 | apply_discount(100.00) gives 90.00; R2 gives the discount only to totals over 100 | change ">=" to ">" on line 42
2. minor | billing/invoice.py:51 | the name "amt" is unclear | rename it to "amount"
Verdict: not ready
Open: finding 2 (minor)
Notes: none
Next: clear-coding:receiving-code-review for the findings you choose. Which findings should I fix? I recommend 1.
```
