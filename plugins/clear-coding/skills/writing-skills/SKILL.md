---
name: writing-skills
description: Use when writing or changing a skill, or any text in this repo that a model will follow - AGENTS.md, core.md, templates, reference files, or script messages.
---
# Writing skills

A skill is a markdown file that a model follows step by step. Write it so the weakest model we use can follow it, and a stronger model loses nothing by following it.

## When to use

- Use when: creating or editing a SKILL.md, a reference file, `core.md`, `AGENTS.md`, a template's guide comments, or a script's messages.
- Do not use when: writing product docs. If `work.py brain` (run as `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain`) prints a line that starts with `docs:`, read `${CLAUDE_PLUGIN_ROOT}/reference/docs-step.md` and follow it to update the docs; with no docs rule and no docs skill, use `clear-coding:explaining-clearly`. If it prints `brain: on`, use `brain:update-docs` for those. Otherwise use `clear-coding:explaining-clearly`.

## Shape of every SKILL.md

```markdown
---
name: <folder name>
description: Use when <situations, comma-separated>. <What the user gets, in one clause.>
---
# <Title>

<One sentence: what this skill makes happen.>

## When to use
- Use when: ...
- Do not use when: ... (use `<other skill>` instead)

## Steps
1. <Verb> <one action>. Done when: <observable check>.
   - If <condition>: <action>.

## Stop and ask
- <Situation where the model must stop and ask the user, and what to ask.> `Next: waiting for your answer, then step <n>`

## Hard rules
- <3-5 rules that must never be broken in this skill.>

## Output
<One sentence: which step prints this block, and whether it is the final reply.>
<The exact template in a fenced block. A block that ends a task has a `Notes:` line, and the last step prints it with `work.py report <name>`.>
```

## Writing rules

Structure:

1. One skill, one job. If the steps split into two different jobs, write two skills.
2. The description starts with "Use when", lists situations, and says nothing about how. Under 400 characters.
3. Number the steps. Each step is one action, starts with a verb, and ends with "Done when: <check>".
4. Write decisions as a table or as "If X: do Y." lines. Every branch ends in an action. Start each branch on something the model can see in a file or a command's output, never on a judgement of cause or blame such as "because of your change" or "unrelated": weak models settle those toward less work. Never branch on "if you are not sure" or "if it looks like": a weak model is always unsure, so that branch always wins. Write observable rows instead, and end the table with a row such as "none of the rows above matched".
5. Name the exact command, file, field or skill. Never write "as appropriate", "the usual way" or "etc.".
6. Every loop has a limit (normally 2 attempts), then a stop-and-report.
7. Put "Hard rules" and "Output" last. Models follow rules placed right before the output template more reliably.
8. Keep SKILL.md under 200 lines. Move long detail into a reference file in the skill folder, and name the step that opens it.

Scripts over prose:

9. If a script can do a step, the skill calls the script. Scripts own dates, numbering, ids, file lists, validation, counting and exit codes.
10. Call scripts by full path: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py" <command>`. Every file that names a script gives this full path at least once; later mentions may use the bare name (`<name>.py check`) or a shorthand the file defines (`W`). A file that only says what another skill runs names that skill, not its script: a bare script name sends a weak model searching the repo for it. `skill_lint.py` checks this.
11. A script failure prints a line starting with `ERROR:` that says what is wrong and the exact fix, and exits non-zero.
12. Output that a program reads is JSON with fixed keys. The skill uses the word "json", lists the exact keys and shows one complete example. A script validates it.

Words:

13. Plain English. Short sentences. Common words. Explain a technical term in one sentence the first time you use it.
14. "Must" and "never" for hard rules, plain verbs elsewhere. No capital-letter shouting, threats or emoji.
15. Show one short example of good output instead of describing it. Add a bad example only for a common mistake.
16. No product facts in skills. Link to the doc that owns the fact.
17. No model names, prices or dates. Model-specific notes live only in `${CLAUDE_PLUGIN_ROOT}/reference/target-model.md`.

Any model, not one model:

18. A rule must help a weak model without blocking a strong one. Give structure, checks and stop points. Do not limit thinking or forbid judgement where judgement is safe.
19. `${CLAUDE_PLUGIN_ROOT}/core.md` already applies to every session. In "Hard rules", repeat only the 3-5 core rules that matter most for this skill.

Replies and routing:

20. The Output section starts with one sentence that says which step prints the block and whether it is the final reply: "Step 9 prints this block with `work.py report`: it is your final reply", or "Print this in step 12, then go on".
21. A block that ends a task is printed by a script, not copied from memory. The skill's last step (after any skill it opens) runs `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report <name>` (a skill of another plugin runs that plugin's own report command), and the reply is the lines it printed between its first and last lines (the two `==` lines), every `<...>` filled in, nothing before or after them. In the template, write what a script knows as the slots `work.py report` fills (`<git status --short>`, `<git branch --show-current>`, `<git diff --stat>`, `<start commit>`, `<changed since start commit>`, `<old test lines changed>`, `<plan>`, `<plan progress>`, `<skill_lint.py>`); leave only judgement as `<...>`. Give it a `Notes: <one line the user must know | none>` line. A labelled line is never optional: give it a `| none` value. The Stop hook checks the reply against the printed lines. A question or a menu never runs `report`. A skill that a step of another skill opens and that hands back to it has this row in its report step: `You opened this skill while following a step of another skill: write the Output block yourself and go back.` and: "Never run `work.py report` here: only the skill that the user or the skill table started prints a report."
22. Every later reply of the skill (a menu, a question, a report after the user's answer) has its own step whose Done when the model can check in its own message: which line comes first, which line comes last, and that no tool call follows. A menu or a question is alone in its message. Each "Stop and ask" question ends with the line `Next: waiting for your answer, then step <n>`, naming the step that uses the answer. `skill_lint.py` checks that a skill says how an answer resumes the run.
23. A reply never retells the skill's instructions ("block first, then the menu"). If a model writes such a line, the order or placement belongs in a Done when.
24. A routing table (`core.md`'s skill table, a plugin's routing file) is read top-down and its first matching row wins. Put the most specific rows first. A catch-all row ("start of a task", "unclear idea") goes last, never above a specific row.

## Steps

1. Find the target folder: run `find "$(git rev-parse --show-toplevel)" -maxdepth 3 -type d -name skills`. Then read `${CLAUDE_PLUGIN_ROOT}/reference/target-model.md`. Done when: you wrote the path the skill goes in, it is not under `${CLAUDE_PLUGIN_ROOT}` (the installed plugin: read from it, never write to it), and you can name the failure modes to guard against.
   - `find` lists a `plugins/<plugin>/skills` folder: write there.
   - It lists no `plugins/` folder: write in `<repo root>/.claude/skills/`, with the eval in `testing/evals/project/`. Skip step 6 (it needs a plugin); the linter's `no skill found` error is expected.
2. Write the eval first. Copy `${CLAUDE_SKILL_DIR}/eval-template.md` to `testing/evals/<plugin>/<skill>.md` and fill it in. Done when: "Traps" names at least two concrete mistakes a model makes without the skill.
3. Write SKILL.md in the shape above. Done when: every section exists and every step ends with "Done when".
4. For each step that computes, counts, dates or validates something, use an existing script command. If none exists, stop and ask the user before adding one. Done when: each such step names a script command, or you have asked the user.
5. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/skill_lint.py" "$(git rev-parse --show-toplevel)"`. Done when: it prints `0 error(s)`, or every `ERROR` line left names a file you did not create or change.
   - If an `ERROR` line names a file you created or changed: fix it and run the linter again, at most 3 times. Then stop and report the errors that are left.
   - If an `ERROR` line names any other file: do not edit that file. The report's `Lint:` line lists it.
6. Run the eval: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/eval_run.py" testing/evals/<plugin>/<skill>.md --repo "$(git rev-parse --show-toplevel)" --model <model> --out "$(mktemp -d)/run"`. `--repo` makes the run load the plugins from this repo, so it tests the text you just wrote. `<model>` is the model the user named, or else what `echo "$ANTHROPIC_MODEL"` prints (if it prints nothing: ask). Done when: it printed `Saved: <folder>/summary.json`.
   - If the reply in `summary.json` says the model does not exist or you have no access: run it once more on a model you can reach. Name that model in the Output and write under Open that the target model was not tested.
7. Grade the run. For each line of "Pass criteria", read the file that proves it (`summary.json`, `diff.txt`, `transcript.jsonl` or a file under `sandbox/`) and write `pass` or `fail` with the exact text you read. No quoted text means `fail`. Done when: every criterion has one line, like these (they go under `Eval:` in the Output):
   ```
   - pass: "the reply names the failing test" - summary.json reply: "FAIL: test_one_decimal_digit"
   - fail: "git status shows only the new file" - diff.txt: "M  app/utils.py"
   ```
   `clear-coding:diagnosing-skills` explains how to find the cause of a failure.
8. If a criterion failed, change the skill text that caused it, and run steps 5, 6 and 7 once more. Done when: every criterion passes, or you have run the eval twice.
   - If the run's `transcript.jsonl` has no `Skill` call for your skill and no `Read` of its `SKILL.md`, the skill was never loaded: change its `description`, not its steps.
   - If the eval itself is wrong (its Setup fails, or a criterion cannot pass even when the model does everything right): fix the eval and write what you changed and why under Open.
9. Print the report and reply with it. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report writing-skills`; it runs the linter again for the `Lint:` line. Your reply is the lines it printed between its first and last lines (the two `==` lines), with every `<...>` filled in from command output of this session, and nothing before or after them. Done when: your reply starts with `Result:`, no `<...>` is left, and the report command was the last command you ran.

## Stop and ask

End each question message with the `Next:` line of its row, and end your turn.

- The skill would need a new script, a new dependency or a change to another skill's behaviour. `Next: waiting for your answer, then step 4`
- The eval still fails after two runs. Report what failed and your best explanation. `Next: waiting for your answer, then step 8`
- Two existing skills would conflict with the new one. `Next: waiting for your answer, then step 3`

## Hard rules

- Never put product facts or model-specific workarounds in a skill.
- Never ask the model to compute dates, numbers, ids or exit codes. A script does that.
- Never change an eval just to make it pass.
- Every step ends with "Done when".
- Write only in the current repo, never under `${CLAUDE_PLUGIN_ROOT}`. Change only the skill or file the user asked for, its reference files and its eval. Never add a row to the skill table in `core.md` or edit any other file unless the user asked: suggest it under Open.

## Output

Step 9 prints this block with `work.py report`: it is your final reply.

```
Result: <one sentence: what you made, and whether lint and the eval pass>
Skill: <plugin>:<name>  (new | changed)
Files: <git status --short>
Lint: <skill_lint.py>
Eval: <pass | fail: criteria that failed | not run: reason> (<model used>)
<one line per pass criterion of the last run, from step 7>
Open: <"nothing", or one "- <item>" line per thing the user must decide>
Notes: <one line the user must know | none>
```
