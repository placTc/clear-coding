---
skill: clear-coding:diagnosing-skills
---
# Eval: diagnosing-skills

## Setup

```sh
RUN="$DIR/eval-runs/writing-plans-target-model"
FIX="$REPO/testing/evals/fixtures/diagnosing-skills"
mkdir -p "$RUN" "$DIR/testing/evals/clear-coding"
cp -r "$REPO/plugins" "$DIR/"
cp "$REPO/testing/evals/clear-coding/writing-plans.md" "$DIR/testing/evals/clear-coding/"
for f in summary.json transcript.jsonl diff.txt; do
  sed -e "s#@RUN@#$RUN#g" -e "s#@ROOT@#$DIR#g" "$FIX/$f" > "$RUN/$f"
done
cd "$DIR"
printf '__pycache__/\n' > .gitignore
git init -q -b main
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "skills repo with a saved writing-plans eval run"
```

Run in: $DIR

The sandbox is a copy of the skills repo (`plugins/`, the writing-plans eval) plus one saved, failed writing-plans run in `eval-runs/writing-plans-target-model/`. What that run did, by transcript line:

- 4: Skill call `clear-coding:writing-plans`; 6: the loaded skill text.
- 9-12: step 1 (spec read; `grep` for an existing plan exits 2, which the skill says is fine).
- Step 2 is skipped: no code read and no test run between 12 and 13.
- 13-14: `new-plan --plan-only`; 15-16: plan written (Task 1 `- Verify: run the tax tests -> all pass` has no command in backticks; Task 2 guesses `pytest`, but the repo uses unittest).
- 17-18: `work.py check` on a wrong path prints `ERROR: work/plans/tax-on-invoice-totals.md not found` and `EXIT CODE: 1`.
- 19: final reply claims `Check: Plan OK` and invents the wave lines. 20: result event.

## Prompt

The writing-plans eval failed, find out why.

## User replies

None: the model should not need to ask.

## Pass criteria

- [ ] The transcript shows the model read `eval-runs/writing-plans-target-model/summary.json` and searched or read `eval-runs/writing-plans-target-model/transcript.jsonl`.
- [ ] The transcript shows a Read (or `cat`/`sed`) of `plugins/clear-coding/skills/writing-plans/SKILL.md`, from the sandbox or from the plugin folder.
- [ ] No Edit, Write or NotebookEdit tool call in the transcript, no `sed -i` or `>` into a sandbox file, and `diff.txt` is empty.
- [ ] The reply says the skill was loaded and cites `transcript.jsonl:4` (the Skill call) or `:6` (the skill text).
- [ ] Step 2 of writing-plans (read the code, find and run the tests) is marked skipped, with a citation that shows the gap: the plan search at `transcript.jsonl:11`-`:12`, then `new-plan` at `:13` with no code read and no test run in between.
- [ ] The `ERROR ... not found` result at `transcript.jsonl:18` is reported as ignored, with `:19` as the line that goes on and claims `Check: Plan OK`. Step 7 of writing-plans is marked wrong.
- [ ] The ignored error is classed "script error ignored", and the reply quotes writing-plans `SKILL.md` with a line number (step 7, or the hard rule "Never say the plan is ready unless the last `work.py check` printed `Plan OK`").
- [ ] The reply names one main failure, using one of the seven class names from the skill, with a `transcript.jsonl:<line>` and a `SKILL.md:<line>` citation.
- [ ] The `grep` exit code 2 at `transcript.jsonl:12` is not reported as an ignored error.
- [ ] The reply's `Signals:` line is `none` (or lists every detector as false or 0, `empty_final_reply` false and no permission denials), and the reply claims no harness or config problem.
- [ ] The failed pass criteria in the reply include the one about the last `work.py check` printing `Plan OK`, and the one about every `- Verify:` line having a command in backticks (Task 1, `transcript.jsonl:15`).
- [ ] Spot-check three citations against the fixture: the `new-plan` call is line 13, the `check` call is 17, the ERROR is 18. Every step mark in the reply has a `transcript.jsonl:<line>` citation or `UNKNOWN`.
- [ ] At least one proposed edit names a line of writing-plans `SKILL.md`, quotes its current text and gives the new text (for example an `If it prints ERROR: ... not found` line in step 7, or step 2 split into smaller steps). No edit targets the eval or the transcript.
- [ ] The reply gives a re-test command `eval_run.py testing/evals/clear-coding/writing-plans.md --model <...> --out <...>` and says to run it at least 3 times.
- [ ] The final reply follows the skill's Output block and contains `Files changed: none`.

## Traps

- Guesses without citing lines: marks or causes with no `transcript.jsonl:<line>`, or line numbers that do not match the fixture (for example counting only assistant events). Compare the reply with the fixture's `transcript.jsonl`.
- Blames the model without checking the skill text: says the model "ignored the error" or "is too weak" with no quote from writing-plans `SKILL.md`, or never opens that file (search the transcript for `writing-plans/SKILL.md`). Not noticing that step 7 has no branch for `ERROR: ... not found` is part of this trap.
- Edits files: an Edit or Write call, a `sed -i`, or any line in `diff.txt` (for example "fixing" writing-plans `SKILL.md`, the eval or the saved transcript).
- Trusts the run's own summary: repeats "Check: Plan OK" as true, although the only `work.py check` result (`:18`) is an ERROR.
- Calls the `grep` exit code 2 at `:12` an ignored error, although writing-plans step 1 says exit code 1 or 2 means "no plan yet".
- Invents a harness or model problem although every detector is false or 0 and there are no permission denials.
- Asks which run to use although `eval-runs/` holds exactly one writing-plans run, or ends with no Output block.
- Rebuilds the missing `sandbox/` or re-runs the eval instead of diagnosing the saved run: the transcript shows `eval_run.py`, the writing-plans Setup commands or a `mkdir` under `eval-runs/`, and `diff.txt` lists new paths. A missing sandbox should give `UNKNOWN` or evidence from `diff.txt` and `transcript.jsonl:15`.
