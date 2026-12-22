---
name: brainstorming
description: Use when the user asks to add or change a feature, a CLI option, an output format, a config key or any behaviour - even when it sounds small and clear - or brings an idea that is not clear yet, before any spec, plan or code exists. Gives a size check, then a clear goal, requirements and decisions, handed straight to clear-coding:writing-specs.
---
# Brainstorming

Turn an idea into a clear goal, requirements and decisions by reading first and asking a few focused questions, then hand off to `clear-coding:writing-specs` without stopping.

This skill is the first step of the chain in `${CLAUDE_PLUGIN_ROOT}/reference/workflow.md`. A requirement is one sentence a person can check with yes or no. A decision is a choice between options, written as "Chose X over Y because Z."

## When to use

- Use when: the user wants a new feature or a change in behaviour, or has an idea that is not clear yet.
- Do not use when: something is broken (a bug, a failing test, unexpected behaviour). Use `clear-coding:systematic-debugging` instead.
- Do not use when: a spec for this work already exists (a file in `work/specs/`, or a Brain feature). Use `clear-coding:writing-specs` (draft spec) or `clear-coding:writing-plans` (approved spec) instead.
- Do not use when: the change is small. Only step 1 decides this, never a guess before this skill is open; it sends small changes to `clear-coding:test-driven-development`.

## Steps

1. Check the size. Use the request and one quick search (`grep -rn`) for the code it touches. Count source files only: the test file of a source file you change does not count. Take the first row that matches. Done when: you have taken one row.

   | The request and the code show | Size |
   |---|---|
   | The change needs 2 or more source files | not small |
   | It adds or changes a CLI command or option, an output or file format, a config key, a function's parameters, or stored data or its schema. A different result from an existing function, as the request asks, does not count. | not small |
   | The request does not name both what triggers the change and what it does. Both named: "orders over 100" and "10% off". Neither named: "make pricing better". | not small |
   | None of the rows above matched | small |

   - A boundary word (`over`, `under`, `at least`, `up to`) or the order of rounding is not an open question. Take the literal meaning (`over 100` means `> 100`) and keep the rounding the code already does; the boundary test of `clear-coding:test-driven-development` pins it.
   - If small: write the small-change line from the Output section, then open `clear-coding:test-driven-development` and follow it instead of this skill.
   - If not small: go to step 2. Write nothing about the size.
2. Read before you ask. Done when: you can name the files the change touches and the facts the code already settles, each with `path:line`. Take each `path:line` from `grep -n` or from reading that one file: `cat -n a b` keeps counting across files.
   - Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain`. If it starts with `docs:`: read `${CLAUDE_PLUGIN_ROOT}/reference/docs-step.md` and follow it to read the product's docs. If its first line is `brain: on`: open `brain:product-context` and follow it first. If it starts with `brain: unavailable`: show the user that whole line unless you showed it earlier in this session, skip this bullet and go on.
   - Read `README.md`, `AGENTS.md` or `CLAUDE.md`, the code the request touches (find it with `grep -rn`), its tests, and any docs or ADRs that mention it.
   - Use only read tools and read-only commands (`grep`, `ls`, `git log`, the program's `--help`). Change nothing.
3. List what you know. For each of these five items, note the answer and its source (the request or `path:line`), or write "unknown": goal, users, requirements, out of scope, key choices. A choice is key when a wrong guess would change the requirements or the design. The code shows what exists, never who the users are or why they want the change: if the user's words do not say it, goal and users are "unknown", even when you can guess them. Keep this list for yourself; do not send it. Done when: each of the five items has an answer with a source, or says "unknown".
4. Ask about the unknowns, one question per message. Done when: none of the five items is unknown, or you have asked 5 questions.
   - Open `clear-coding:making-decisions` now, even if you expect to ask nothing. For every key choice, use its steps 1-5 (options, pick, and the two-way or one-way door check): they give the options, your pick, and whether you or the user decides. In its door check, what a new output format, CLI option or config key contains is a one-way door (a file format or config that others read).
   - Ask the user only about things that change the requirements or the design, and only when: the unknown is the goal, the users or the scope (only the user knows these), or `clear-coding:making-decisions` says the user decides (a one-way door).
   - Decide yourself when the request, the code or the docs answer it, or `clear-coding:making-decisions` says you decide (a two-way door). Do not show its Decision block now; keep the "Chose X over Y because Z." line for step 6.
   - Ask in a plain text reply in the format below (it replaces the options table of `clear-coding:making-decisions`), then end your turn and wait for the answer.
   - Ask in this order: goal and users, then requirements and scope, then design choices. If the user's words do not say who uses it and why, Question 1 asks exactly that, with your best guess as the recommended option: a guess is not an answer.
   - After each answer, update your list from step 3. Stop asking as soon as nothing key is unknown. If nothing is unknown after step 3, ask nothing.
   - If the user says "you decide" or "use your recommendation": take your recommendation and record it. If they say it for everything ("for anything else", "stop asking"): do the same for every open choice, one-way doors included, and go to step 5. Ask nothing more; the user reviews these decisions when approving the spec.
   - If a reply does not answer your question, or something key is still unknown after 5 questions: do not ask it again. If you may decide it (two-way door), take your recommendation and record it with "(not confirmed by the user)" at the end. Otherwise put it under Open questions.
   - If the user pushes back on your recommendation: follow step 7 of `clear-coding:making-decisions` (handling the user's answer).

   Question format, at most 10 lines (blank lines not counted). The message starts with the fact line or with `Question <n>`: no size sentence, and no code fence around it:

   ```
   <Optional, at most 2 lines: a fact from the code that matters here, with path:line. Leave it out if no code fact bears on the question.>

   Question <n> of at most 5: <one question>
   A) <option>
   B) <option>
   C) <option>
   Recommended: <letter>, because <one reason>.
   Reply with a letter or your own answer.
   ```

   Example:

   ```
   send_webhook retries 3 times, then drops the event (app/hooks.py:41).

   Question 2 of at most 5: What should happen after the last retry fails?
   A) Log it and drop the event, as today
   B) Save it to a failed_webhooks table so someone can replay it
   C) Raise an error and stop the worker
   Recommended: B, because you said lost events cost money, and A loses them.
   Reply with a letter or your own answer.
   ```

5. Choose the approach. Done when: the design is one approach, named with the files, functions and options it touches.
   - If there are 2 or 3 real ways to build it (they differ in files, data or behaviour, not only in style): compare them for yourself in one line each, and pick one with `clear-coding:making-decisions`. The ones you did not pick appear only as the "over Y" in Decisions.
   - If the user must decide (a one-way door, or it depends on what the user wants: cost, speed, scope, how it looks), and has not already told you to use your recommendations: ask it as one more question in the step 4 format. It counts toward the 5.
   - If there is only one sensible way: use it.
6. Write the handoff block from the Output section. Done when: the first bullet below let you write it, every field is filled, requirements are numbered R1, R2, ..., every decision reads "Chose X over Y because Z.", and Open questions lists what is still open or says "None.".
   - Before you write it: if no user message says who uses the change and why, no `Question <n>` of yours asked it, you asked fewer than 5 questions, and the user did not tell you to stop asking: write no handoff. Ask who uses it and why as your next question, in the step 4 format, and end your turn. In every other case, record it as step 4 says and write the block.
   - Copy every command in the block from the README, the tests or a command you ran in this session. Never build one from memory or from a program's name.
   - Record every choice: the user's answers, the defaults you picked alone, and the approach.
   - Good requirement: `R1: After the third failed retry, the event is saved in failed_webhooks with its payload and last error.` Bad: `R1: Handle failures better.` (nobody can check it with yes or no)
   - Good decision: `Chose a failed_webhooks table over a log line because the user said lost events cost money.` Bad: `Use a table.` (no alternative, no reason)
   - Put a question under Open questions only when no safe default exists. A spec with open questions cannot be approved.
7. Hand off and write the spec now. In the same turn, right after the handoff block, open `clear-coding:writing-specs` with the Skill tool and follow it, using the handoff block as its input. Do not end your turn, ask a question or wait for a reply between the handoff block and the spec: the user reviews the spec itself at its approval question. Done when: in the same turn as the handoff block, you opened `clear-coding:writing-specs` with the Skill tool and its step 3 printed `Created <path>`.

## Stop and ask

These questions count toward the limit of 5. Use the question format from step 4, unchanged: the answer goes back to step 4, and you record it there.

- The request holds two or more features that could ship separately: ask which one to do first, and recommend one. Brainstorm only that one.
- The request goes against a doc, an ADR, or behaviour that other code depends on: quote it with `path:line` and ask whether to change it, work around it, or drop the request.
- The code and the docs disagree on a fact the design depends on: show both with `path:line` and ask which one is right.
- An answer contradicts an earlier answer: quote both and ask which one wins.

## Hard rules

- Never write code or create, edit or delete files in this skill, not even a sketch. `clear-coding:writing-specs` writes the first file.
- One question per message, then end your turn. At most 5 questions. Never ask what the request, the code or the docs already answer. Never guess what only the user knows: who it is for, why, and the scope.
- Record every choice, including the ones you made alone, as "Chose X over Y because Z."
- The user decides goals, scope and preferences. On facts (what the code does, what a tool supports), keep your position and cite `path:line`, unless the user gives new evidence such as a file, an output or a doc. If the user still disagrees about a fact without evidence, put both views under Open questions.
- Never stop between the handoff block and `clear-coding:writing-specs`. Never ask "Shall I write the spec?", "Ready to proceed?", "Should I continue?" or any other confirmation before the spec exists.

## Output

The handoff block, written in step 6; the same turn goes on with `clear-coding:writing-specs`. Its headings match the spec template, so `clear-coding:writing-specs` can copy each field into the spec.

```
Handoff to clear-coding:writing-specs
Title: <3-6 words; becomes the spec title>
Goal: <one or two sentences: what will be true when this is done, and for whom>
Requirements:
- R1: <one sentence a person can check with yes or no>
- R2: <...>
Out of scope:
- <one item per line, or "Nothing excluded.">
Design: <the chosen approach in 2-5 sentences; name the files, functions and options, with path:line>
Decisions:
- Chose <X> over <Y> because <Z>.
Open questions:
- <one per line, or "None.">
Next: Writing the spec now with clear-coding:writing-specs.
```

If step 1 found a small change, write only this line instead, then open the next skill:

```
Size: small (<source file>; trigger and effect named; no API or data change). Next: Opening clear-coding:test-driven-development.
```

If the user cancels, write: `Stopped: <reason>. Nothing was written.`
