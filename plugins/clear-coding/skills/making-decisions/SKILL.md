---
name: making-decisions
description: Use when choosing between two or more ways to do something (a design, a library, a data store, a pattern, a name, or whether to build it at all), when the user asks "should we X?" or "X or Y?", or when another skill reaches a choice. Gives a three-line decision, or a short options table with one recommendation when the user must choose.
---
# Making decisions

Choose between options with a fixed list of checks, then state the result in three lines, or ask the user when the choice is hard to undo.

## When to use

- Use when: there are two or more real ways to do something; the user asks "should we X?" or "X or Y?"; `clear-coding:brainstorming` or another skill reaches a choice.
- Do not use when: only one option makes sense. Do it and say what you did in one line.
- Do not use when: the user already told you which option to use. Do it their way. If you know a fact that makes it fail, say it in one line before you start.
- Do not use when: you are looking for the cause of a bug. Use `clear-coding:systematic-debugging` instead.

## Steps

1. Write the decision as one question about the need, not about one solution. Done when: you have one line that ends with "?".
   - Good: "How do we stop sending duplicate emails?" Bad: "Should we add a message queue?"
   - If the user named a solution, keep it: it becomes one of the options in step 3.

2. Collect the facts. Read the code the decision touches. Search for code that already does the job: `git grep -n "<keyword>"`. Read the dependency file that exists (`requirements.txt`, `pyproject.toml`, `package.json`, `go.mod`) and any notes on how the app runs (README, deploy config). Done when: every fact you will use has a `path:line` or command output, and every fact you could not check is written as UNKNOWN. Take each line number from `git grep -n` or from `cat -n` on one file per call: `cat -n a b` keeps counting across files.

3. List 2 to 4 options. Always include:
   - the smallest option that could work (often code the repo already has, or a few new lines);
   - "do nothing", when that is real: the problem is rare, small, or not measured yet;
   - the option the user named, if they named one.

   Done when: you have 2 to 4 options, each named in a few words.

4. Check the options against these criteria, in this order. An earlier criterion wins over a later one: a correct option beats a smaller one, and a smaller one beats one that only matches the patterns better. Done when: you have one pick and one line on why it beats the next best option.

   | # | Criterion | Ask |
   |---|---|---|
   | 1 | Correct on edge cases | Does it handle missing or empty values, errors, stale data, two callers at once, and the cases the tests check? An option that fails here is out. |
   | 2 | Smallest change that fully works | Go down the ladder below. The first rung that fully works wins. |
   | 3 | Matches existing patterns | Does it use the same helpers, layers and style as the code around it? |
   | 4 | Reversible | Can one small commit undo it? See step 5. |
   | 5 | Risk | What breaks if it is wrong: data, security, users, money? |

   The ladder for criterion 2:
   1. Does it need to exist at all?
   2. Is it already in this codebase? Use it the way the code around it does.
   3. Is it in the standard library or the platform?
   4. Is it in a dependency that is already installed?
   5. Write the minimum new code.
   6. Only if 1 to 5 all fail: a new dependency or a new service.

5. Decide who chooses. A two-way door is a choice that is easy to undo. A one-way door is a choice that is hard or costly to undo. Classify your pick, and the option the user named if there is one. Done when: you wrote "two-way" or "one-way" next to each of them.

   | Door | Examples |
   |---|---|
   | Two-way | names; internal structure; private functions; which existing helper to use; test layout; a small refactor |
   | One-way | anything that can lose or migrate data; a public API or contract (endpoints, events, file formats or config that others read); money; security (auth, secrets, permissions); a new service or datastore someone must run or pay for (database, cache server, queue, hosted API); deleting files, branches or data; a big new dependency |

   - If every classified option is two-way: you decide. Use the Decision block in step 6.
   - If any classified option is one-way: the user decides. Use the options table in step 6.
   - If it matches no example in either row: treat it as one-way.

6. If `clear-coding:brainstorming` or `clear-coding:writing-specs` opened this skill: stop after step 5, record a choice you made alone as `Chose X over Y because Z.` in that skill's Decisions, and use that skill's question format, not the formats of "Output". Otherwise present the result in the format shown in "Output". Done when: you went back to the skill that opened this one, or the reply has the Decision block (you decide), or the options table, one "I recommend X because Y." line and one question (the user decides). The whole reply is under 150 words, with no headings and no background lecture.
   - Inside those two skills: if the spec file exists, add the `Chose ...` line to its `## Decisions` section now. If not, add it to the Decisions list of the brainstorming handoff block.
   - Write only the lines of the template. No lead-in before it, and no notes, offers or extra questions after it.
   - Put the edge case your pick must handle (criterion 1 in step 4) in the Con cell of your pick, with its `path:line`.

7. Handle the user's answer, if you asked. First sort it: a pick, "you decide", a new fact, or a lean. Done when: you have a final decision, or you asked exactly one follow-up question.
   - A pick tells you to use an option, or says the choice is theirs: "go with A", "use B", "B, please", "my call: B".
   - A lean only likes, prefers or asks about an option, with no new fact: "I like B", "I prefer B", "hmm, what about B?", "are you sure?". A lean is not a pick, even when it names an option right after you asked "Which one do you want?".
   - If the user picks an option: that is the decision. Report it with the Decision block; if it is not your pick, with the "against your pick" block.
   - If the user says "you decide": your recommendation is the decision. Report it with the Decision block.
   - If the user gives a new fact (a number, a requirement, a limit, a file you missed): check it, then redo step 4 with it. If your pick changes, write "Decision: X (changed from Y)." and put the new fact in "Why". If it does not change, say in one line why not.
   - If it is a lean and the door is two-way: switch to their choice and say so. No argument.
   - If it is a lean and the door is one-way: re-read the facts behind your pick once. If they still hold, reply with only the "Holding" template in "Output", not a Decision block: keep your recommendation, name the fact that would change it, and ask once.
   - If the user answers the Holding question by choosing B: it is the decision. Report it with the "against your pick" block. Never argue a second time.

8. Record the decision. Done when: the decision is written in the one place that fits, or you checked that no record is needed.
   - Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain`. If its first line starts with `docs:` and the decision is lasting and architectural (a one-way door, or a pattern that future code must follow): read `${CLAUDE_PLUGIN_ROOT}/reference/docs-step.md` and follow it to record the decision. If its first line is `brain: on` and the decision is lasting and architectural: open `brain:write-adr`. An ADR is a short file that records an architecture decision and why it was made. If its first line starts with `brain: unavailable`: show the user that whole line unless you showed it earlier in this session, and go on. When nothing recorded the decision, the next bullet applies.
   - Otherwise: your reply is the record. Do not create a file for it.

9. Return to the work. Done when: you continued the work that needed the decision, or you stopped because the user only asked a question.
   - If another skill or task needed this choice and you decided it (two-way door): continue that work in the same turn. Do not stop to ask "shall I continue?".
   - If the user only asked a question ("should we X?"): stop after the Output. Change code only when the user asks for it.

## Stop and ask

Step 7 handles every answer to these questions.

- Your pick, or the option the user named, is a one-way door (step 5). Ask with the options table and wait for the answer.
- One fact decides between the options and you cannot check it (for example, how many records a day the job must handle). Ask for that one fact, and say what you will assume if the user does not know.
- The pick goes against an accepted ADR, the approved spec, or something the user said earlier. Show the conflict in one line and ask which one wins.

## Hard rules

- Never take a one-way door without the user's explicit pick in this conversation. A lean ("I like B", "what about B?") is not a pick: answer it once with the Holding template.
- Always give exactly one recommendation. Never end with "it depends" or "both are fine".
- Change a recommendation only for a new fact, and name that fact. A repeated preference is not a fact. Once the user confirms their choice, it is the decision: do not argue again.
- Every fact in "Why", "Pro" and "Con" comes from something you read or ran in this session. Cite `path:line`. Write UNKNOWN if you could not check it.
- Keep it short: the Decision block is three lines, the table has at most 4 rows, and each cell has at most 15 words.

## Output

You decide (two-way door), or the final decision after the user chose:

```
Decision: <the pick, in a few words>.
Why: <one line, with the key fact and its path:line>.
Trade-off: <one line: what we give up, or when to revisit>.
```

Example:

```
Decision: Reuse `slugify()` from `app/text.py` for order ids.
Why: It already handles unicode and empty strings (app/text.py:12), and three modules call it.
Trade-off: Ids get its 64-character limit, so long titles are cut.
```

The user chose against your pick. No reason against their choice, and nothing after the third line:

```
Decision: <their option>.
Why: your call<, because their reason, if they gave one>.
Trade-off: <one line>.
```

The user decides (one-way door):

```
<the question from step 1>
I recommend A because <one reason, with its fact>. B is better if <condition>.

| Option | Pro | Con |
|---|---|---|
| A: <option> | <one line> | <the edge case A must handle, with path:line> |
| B: <option> | <one line> | <one line> |

Which one do you want?
```

Holding after a lean (one-way door, ask once):

```
I still recommend A: <the fact, with path:line>. B is better if <condition>.
Do you want B anyway? It is your call.
```
