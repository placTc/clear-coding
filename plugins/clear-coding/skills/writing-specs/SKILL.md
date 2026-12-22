---
name: writing-specs
description: Use when clear-coding:brainstorming has finished, when the user brings agreed requirements and asks for a spec, or when the user replies about a draft spec (the path new-spec printed). The user gets a short, testable spec file, reviewed by agents for consistency and clarity, and one clear approval question.
---
# Writing specs

Turn agreed requirements into a spec file, let reviewers check it, then get the user's explicit approval before any plan or code exists.

This skill sits between `clear-coding:brainstorming` and `clear-coding:writing-plans`. The whole chain is in `${CLAUDE_PLUGIN_ROOT}/reference/workflow.md`. A reviewer is a subagent that reads the spec and reports problems; it never edits the file.

## When to use

- Use when: `clear-coding:brainstorming` hands over its result. This happens automatically, in the same turn.
- Use when: the user pastes agreed requirements and asks for a spec.
- Use when: the user replies about a draft spec: a file in `work/specs/`, or a Brain feature (a path with `.brain/kb/` in it). Use that file as `<spec>` and start at step 13.
- Do not use when: the goal or the requirements are still unclear. Use `clear-coding:brainstorming` instead.
- Do not use when: the spec is already approved (a file in `work/specs/` says `status: approved`; for a Brain feature, `"<brain bin>" status "<spec>"` printed `waiting` or `accepted`, where `<brain bin>` is line 2 of `work.py brain`). Use `clear-coding:writing-plans` instead.

## Steps

1. Collect the handoff from `clear-coding:brainstorming` or from the user's message: goal, requirements, decisions, out of scope, open questions. Done when: you have a goal and at least one requirement.
   - If there is no goal or no requirement: open `clear-coding:brainstorming` and stop this skill.
   - Do not ask again about anything the handoff already settled.
2. Read the code the work touches. Run `git ls-files`, then read each file the handoff names or the change will edit. Done when: you know the exact path of every existing file, function and command the spec will name, and you have the user-docs requirement below or know it is not needed.
   - User docs: if the change adds or alters a command, option or function, run `git grep -n -F "<its name, or for a new one its nearest existing sibling>" -- <the README and docs folder from git ls-files>`. Pick the one section that explains how to use it (not a changelog). Note one requirement for step 5: `- R<n>: <file> describes <the change>.` If grep finds no such section, none is needed. Never put it under Out of scope unless the user said so.
3. Create the spec file: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" new-spec --title "<3-6 words, for example: Export orders as CSV>"`. Done when: it printed `Created <path>`. Copy that path exactly. It is `<spec>` from now on. Never build the path yourself. With Brain on, the path is a feature file in `.brain/kb`; use it as it is.
   - If it printed a line that starts with `brain: unavailable`, show the user that whole line unless you showed it earlier in this session, always show the `When Brain works again:` line after it, and go on.
   - If it prints `ERROR: ... already exists`: read that file. If it is a spec for this same work, use it as `<spec>`. Otherwise run `new-spec` again with a more specific title.
4. Open `clear-coding:explaining-clearly` with the Skill tool before you write any spec text. The short list here does not replace it. Write the spec and the approval message by its rules: plain words, exact names, one fact per sentence. Done when: the Skill tool has shown its text in this session.
5. Fill every section of `<spec>`. Replace each `<!-- guide: ... -->` comment with real text, as this table says. Done when: every section has content.

| Section | What to write |
|---|---|
| Goal | 1-2 sentences: what is true when this is done, and for whom. |
| Requirements | One line each: `- R1: ...`, `- R2: ...`. Each is one sentence a person can answer with yes or no. Use exact names and values: command, file, function, field, column, message, limit. One behaviour per requirement. When one agreed item becomes two requirements, both carry its condition. |
| Out of scope | One bullet per thing this work will not do. `Nothing excluded.` if there is none. |
| Design | The approach in plain words. Name every file to change by its exact path. Mark a file that does not exist yet with `(new)`. |
| Decisions | One bullet per choice: `Chose X over Y because Z.` |
| Open questions | `None.` if nothing is open. Otherwise one bullet per question. |
| Acceptance checks | One line per requirement, same number: `- R1: <command, test or manual step> -> <what you see when it passes>`. |

   Example:
   - Bad requirement: `- R1: The dry run works and is safe.` Nobody can answer yes or no, and nothing is named.
   - Good requirement: `- R1: python tools/cleanup.py --dry-run deletes no files.`
   - Good check: `- R1: python -m unittest tests.test_cleanup -> test_dry_run_keeps_files passes.`

6. Resolve every open question. Ask the user one question at a time, with 2-4 options and the one you recommend (`clear-coding:making-decisions`). Wait for the answer. Write it into Requirements or Decisions and remove the question. Done when: the Open questions section is exactly `None.`
   - A requirement you cannot make testable from what you know (for example "fast" or "large files") is an open question too. Ask for the exact value.
   - If nothing is open: go to step 7 without asking anything.
7. Check `<spec>` before the review. Done when all of these are true:
   - `grep -c "<!-- guide:" <spec>` prints `0`. Here grep exits with code 1; that is expected, not an error.
   - All seven sections have content.
   - Requirement lines start with `- R1:`, `- R2:` and so on (not `1. R1`).
   - Every R-number has its own line under Acceptance checks.
   - Open questions is exactly `None.`, with nothing after it.
   - Every existing path you named is in `git ls-files`. Every other path says `(new)`.
   - If a check fails: fix the spec and check again, at most 2 times. Then stop and report what still fails.
8. Read the settings: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" settings`. Line 1 is json with three keys, for example `{"auto_execute": true, "spec_review": "parallel", "spec_review_rounds": 2}`. Done when: you have the three values from line 1 of a run in this turn. Never guess them or reuse them from an earlier turn.
   - If it prints `ERROR:`: stop and ask (see "Stop and ask").
   - If `spec_review` is `off`: go to step 11. The review line of the approval message is `Review: off`.
   - People change these settings in the control bar (above the prompt in the CLI and desktop app), with `/clear-coding-settings` (shows the same buttons on every surface, VS Code included), or with `work.py settings set`. Never change them yourself unless the user asks.
9. Run one review round. Open `${CLAUDE_SKILL_DIR}/review-consistency.md` and `${CLAUDE_SKILL_DIR}/review-clarity.md` and fill each prompt as that file says. Then act on `spec_review`. Start each reviewer with `run_in_background: false` when the tool has that option. Done when: each reviewer of this round replied, you did step 10 for its findings, and you wrote the line `Round <r>: <a> applied, <d> dropped`.

   | Case | Do |
   |---|---|
   | `parallel` | Send both prompts in one message: two subagent calls (Task or Agent), one per reviewer. Then do step 10 once with all findings: C findings first, then L findings. |
   | `sequential` | Send the consistency prompt. Do step 10 with its findings. Then send the clarity prompt, so it reads the updated file, and do step 10 with its findings. |
   | No subagent tool (any mode) | Do the consistency review yourself as that file says, then step 10. Then the clarity review, then step 10. Read `<spec>` again before each review. |

   - Use only reply lines that start with `C<n> |` or `L<n> |`. If a reply has none and is not exactly `No findings.`: send the same prompt to a new subagent, once. If that reply has none either, count it as `No findings.`
   - When step 10 is done for the last reviewer of the round, write this line as visible text before your next tool call: `Round <r>: <a> applied, <d> dropped`. Count findings, not Edit calls: `<a>` + `<d>` is the number of finding lines you got in this round.
   - After the `Round` line: a round that applies no fix ends the review, so go to step 11 if `<a>` is 0, if this was round `spec_review_rounds`, or if step 14 sent you here (one round only). Otherwise run step 9 again.
10. Apply the findings. Only you edit the spec; reviewers never do. Take the findings one by one and do the first row that matches. Done when: each finding is applied or dropped. Then go on with step 9 where you left it.

    | Finding | Do |
    |---|---|
    | `changes meaning: yes` | If its section is Design or Acceptance checks: those lines follow the requirements, so never ask; go on with the rows below as if it said `changes meaning: no`. Otherwise never apply it: if the handoff or the user's message already says which line is right, correct the spec to match without asking; else stop and ask only if it shows two lines of Requirements, Out of scope or Decisions that cannot both be true, or a requirement that cannot be tested as written, and drop it in every other case. |
    | It adds or deletes a line in the Requirements, Out of scope or Decisions section | Treat it as `changes meaning: yes` (row above). |
    | `parallel` mode only: it changes the same line as a C finding you applied in this round | Drop it. Consistency wins. |
    | Its replacement adds a number, name, path or command that is not already in `<spec>` or the decisions of the reviewer prompts | Drop it. |
    | Anything else | Apply it with one Edit call for this finding: old_string is the quote, new_string is the replacement. `ADD AFTER: <line>` adds that line after the quoted line. `DELETE` removes the quote. If Edit says the quote is not found or not unique, drop the finding. If an Edit fails for any other reason, send it again before you write the `Round` line: a finding counts as applied only when its Edit succeeded. Never rewrite the spec with Write: a rewrite can change lines that no finding named. |

11. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" check-spec <spec>`. It runs the same checks as `approve-spec` and does not change the spec; with Brain on it also publishes the feature to the KB. Done when: it printed `Spec OK: <path>`.
    - If it prints `ERROR:` lines: fix each listed problem and run it again. After 2 fixes that still fail: stop and ask.
12. If `check-spec` has not run in this turn, run step 11 first (with Brain on it publishes the spec you are about to show). Show the approval message from "Output" and end your turn. If you have not run `work.py settings` in this turn, run it now: the user can change `auto_execute` at any time. Pick the question line by its `auto_execute` value. Done when: your message ends with that question, you made no tool call after it, and `check-spec` ran after the last edit of `<spec>`.
    - Do not run `approve-spec`, `accept`, `new-plan` or any code change in this turn.
13. Read the user's reply and pick exactly one row. Done when: you did what that row says.

| The user's reply | Do this |
|---|---|
| Answers a question your last message asked instead of the approval question | Step 6 question: write the answer in and go back to step 6. Settings error: go to step 8. `check-spec` error: go to step 11. Review finding: treat the answer as a change and go to step 14. |
| `approve` (case, a leading `yes` and final punctuation do not matter), with no change attached | Go to step 15. Choice: `approve`. |
| `approve, plan only` (or `approve plan only`), with no change attached | Go to step 15. Choice: `plan only`. |
| Names a change, also `approve, but change X` | Go to step 14. |
| Anything else: `ok?`, `hmm`, `looks good`, `sure`, a question | Not an approval. Change nothing. If it was a question, answer it in 1-3 sentences. Then run `work.py settings`, ask the matching approval question from "Output", and end your turn. |

   "Looks good" is not an approval: it does not say whether to run the plan or only write it.

14. Apply the change. Edit the line the user named, then every other line that states the same fact: Design, Decisions, Acceptance checks. Change each line with its own Edit call, never with Write. If the change replaces a choice, add `Chose <new> over <old> because the user asked.` to Decisions. Change nothing the user did not ask for. The acceptance check of a changed requirement must fail with the old value: if it would still pass, add the new value to it. Done when: for each old phrase, `grep -n -i -F "<old phrase>" <spec>` prints nothing (exit code 1 is expected then), or only that new Decisions bullet.
    - Grep whole old phrases as they were written, not a fragment that also sits inside other words: `30 days`, not `30` (it also matches `300`).
    - If the change is unclear or conflicts with another requirement: ask one question first (see "Stop and ask").
    - Then do step 7, step 8 (a `work.py settings` run anywhere in this turn before the reviewers counts), one review round (step 9, ending with the line `Round 1: <a> applied, <d> dropped`; none if `spec_review` is `off`), step 11 and step 12. Fill the `Changed:` line of the approval message. Its `Review:` line counts only the rounds since the user's last message, for example `Review: 1 round(s), parallel, 9 fix(es)`.
15. Approve the spec. A person confirms a prompt before it runs. Done when: it printed `status = approved` (a spec in `work/specs/`), or `status = waiting` or `status = accepted` (a Brain feature).
    - `<spec>` is in `work/specs/`: run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" approve-spec <spec>`.
    - Otherwise (a Brain feature): run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain`. Line 2 is `brain bin: <brain bin>`. If its first line starts with `docs:`: stop and say that this spec was written with the Brain plugin, which is not loaded here (see "Stop and ask"). If its first line starts with `brain: unavailable`: stop (show that line only if you did not show it earlier in this session): a Brain feature cannot be approved without Brain (see "Stop and ask"). Otherwise run `"<brain bin>" accept "<spec>"` as its own Bash call: no `cd`, no `&&`, no pipe.
    - If it prints `ERROR:`: fix each problem it lists. If a fix edits `<spec>`, run step 11 after it. If the fix changes what a requirement, the scope or the design says, then do step 12 (the user sees the spec again). Otherwise run the same approval command again. After 2 failures, stop and report the errors.
    - If the person declined the confirmation prompt: do not run it again. Say the spec is still a draft, then do step 12 again.
    - After approval, do not edit the spec.
16. Open `clear-coding:writing-plans` in the same turn. Give it `<spec>` and the user's choice. `plan only` means `new-plan --spec <spec> --plan-only`. `approve` means `new-plan` without `--plan-only`: the `auto_execute` setting then decides whether the plan runs. Done when: `clear-coding:writing-plans` is open with both. Never ask "shall I continue?" in between.

## Stop and ask

Ask one question, give 2-4 options, say which one you recommend, end the message with the `Next:` line of its row, and end your turn. Step 13 handles replies to the approval message.

- The handoff names a file, function or command that is not in the repo: ask whether it is new or which existing one is meant. `Next: waiting for your answer, then step 2`
- A requirement cannot be made testable from what you know: ask for the exact value. `Next: waiting for your answer, then step 5`
- A requested change conflicts with another requirement: name both and ask which one wins. `Next: waiting for your answer, then step 14`
- A review finding in step 10 shows two lines of Requirements, Out of scope or Decisions that cannot both be true, or an untestable requirement: quote the spec lines and ask which one is right, or for the exact value. `Next: waiting for your answer, then step 10`
- `work.py settings` printed `ERROR:`: show its `ERROR:` lines and ask the user to run the `Fix:` command in them, or to correct or delete `work/settings.json`. `Next: waiting for your answer, then step 8`
- The user wants to change a spec that is already approved: ask whether to reopen it (the plan is then redone) or to leave it and start new work. `Next: waiting for your answer, then step 14`
- `<spec>` is a Brain feature and `work.py brain` starts with `brain: unavailable` in step 15: ask the user to fix Brain (or to start the spec again with Brain off). `Next: waiting for your answer, then step 15`
- `<spec>` is a Brain feature and `work.py brain` prints a line that starts with `docs:` in step 15: ask the user to install Brain, or to get the text from the author so you make your own spec with `work.py new-spec`. `Next: waiting for your answer, then step 3`
- `check-spec` failed after 2 fixes, or `approve-spec` or `accept` failed twice: show its `ERROR:` lines and ask how to go on. `Next: waiting for your answer, then step 11`

## Hard rules

- Only `work.py approve-spec` may set `status: approved` (for a Brain feature, only `accept`), and only after the user's latest reply is `approve` or `approve, plan only`. Any other reply is not an approval: ask again. Never edit the `status:` line by hand. The confirmation prompt does not replace the user's reply.
- Every requirement is one yes/no sentence with exact names and values, and has its own acceptance check. Name only files, functions and commands you saw in the repo; mark everything else `(new)`.
- Only you edit the spec. After step 5, change it only with Edit calls, one per finding or changed line, never with Write. Never apply a finding that changes a user decision, what a requirement asks, or the scope.
- Read the settings with `work.py settings` in the turn you use them. Never guess them, and never change them unless the user asks.
- This skill writes only the spec file: no code, no tests, no plan. After `approve, plan only`, pass plan only to `clear-coding:writing-plans`.

## Output

The approval message. Fill in every `<...>`. Keep 5-8 bullet lines. Never paste the whole spec.

```
Spec: <spec>
Changed: <what changed since the last version, one line; only after a change request>
Review: <n> round(s), <spec_review value>, <k> fix(es)

- Goal: <one sentence>
- R1: <requirement in a few words>
- R2: <requirement in a few words>
- Decisions: <main choice>; <main choice>
- Out of scope: <item>; <item>

<the approval question>
```

- `Review:` counts the rounds and applied fixes of this turn's `Round` lines. Keep `round(s)` and `fix(es)` exactly as written, also for 1: `Review: 1 round(s), parallel, 3 fix(es)`. Write `Review: off` when `spec_review` is `off`. If no review ran in this turn (for example after a declined prompt), copy the `Review:` line of your last approval message.
- Goal, Decisions and Out of scope take 3 lines, so at most 5 lines are left for requirements. With more than 5 requirements, keep R1 and R2 on their own lines and join the rest on one line: `- R3-R7: <a few words each>`. With one requirement, add a `- Design: <one line>` bullet. Count your bullet lines before you send: 5-8.
- Add choices you made that the handoff did not settle (for example a new test file) to the Decisions line. If you dropped a `changes meaning: yes` finding that you believe is right, add one `- Note: <what and why>` bullet for it. Write nothing before `Spec:`, nothing between the last bullet and the question, and nothing after the question.
- The approval question is one of these two lines, word for word, picked by `auto_execute` from `work.py settings`:
  - `true`: Reply "approve" (I will write the plan and run it), "approve, plan only" (I will write the plan and stop), or tell me what to change.
  - `false`: Reply "approve" (I will write the plan and stop, because auto-run is off), or tell me what to change.
