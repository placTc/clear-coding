---
name: diagnosing-skills
description: Use when a model did not follow a skill, an eval run failed or needs grading, a session went wrong and you have its transcript, or before switching to a new model. Gives a verdict on every step with transcript line citations, the cause, and the smallest skill-text change to try.
---
# Diagnosing skills

Find out from a transcript why a model did not follow a skill, and propose the smallest change to the skill text. Diagnosis only reads: it changes no file.

A transcript is a JSONL file: one JSON event per line. The line number is the event's index; cite it as `transcript.jsonl:<line>`. An eval run folder is what `eval_run.py` saved: `summary.json`, `transcript.jsonl`, `diff.txt` and `sandbox/`.

## When to use

- Use when: an eval run failed, or you must grade one.
- Use when: the user says a model skipped or ignored a skill, and you have the session transcript.
- Use when: you plan to switch the target model (see "Model swap" below).
- Do not use when: you are changing a skill's text. Use `clear-coding:writing-skills`; it applies the edit you propose here.
- Do not use when: product code is broken. Use `clear-coding:systematic-debugging`.

## Steps

1. Find the transcript and the skill. Done when: you have written `Skill: <plugin>:<name>` and `Transcript: <full path> (<n> lines)`, with `<n>` from `wc -l <transcript>`.
   - If the user named a file or folder: use it.
   - Otherwise, for an eval: run `ls -d eval-runs/<name>-*/`. Exactly one folder: use it and say so. None or several: ask (see "Stop and ask").
   - A Claude Code session is at `~/.claude/projects/<folder>/<session id>.jsonl`. `<folder>` is the working folder path with every character that is not a letter or digit replaced by `-` (`/home/ann/my.app` gives `-home-ann-my-app`). It starts with `-`, so always give commands the full path. Newest first: `ls -t ~/.claude/projects/<folder>/*.jsonl | head -5`.
   - If there is no run yet and the user wants one: do "Run an eval" first, then come back here.
2. Read the skill and the eval. Done when: you have the skill's numbered steps with their `SKILL.md` line numbers, and (eval run) the "Pass criteria" lines.
   - Skill file: if the current repo has `plugins/<plugin>/skills/<name>/SKILL.md`, read that copy; it is the one an edit would change. Otherwise read `SKILL.md` in the folder named in the transcript line `Base directory for this skill:`. For a `clear-coding:` skill that never loaded: `${CLAUDE_PLUGIN_ROOT}/skills/<name>/SKILL.md`.
   - That transcript line starts the text the model saw. If a step you cite reads differently there, the skill changed after the run: mark against the transcript text and say so under Open.
   - Eval run: read `summary.json` and `diff.txt` in full. The eval file is the `eval` field of `summary.json`; if that path does not exist, use `testing/evals/<plugin>/<name>.md`.
3. Find where the skill was loaded. Done when: you have the line number of the load, or you have written `Loaded: no`.
   - Run `grep -n -o -E '"skill":"[^"]+"|Base directory for this skill: [^\\]+|skills/<name>/SKILL\.md' <transcript>`.
   - It counts only if the match is a `Skill` tool call for `<plugin>:<name>`, a `Base directory for this skill:` line that ends in `skills/<name>` (the skill text, also sent when the user typed `/<plugin>:<name>`), or a `Read` tool call on that `SKILL.md`. The same path inside other text does not count.
   - If it was not loaded: skip step 5, and use the class "skill not triggered" in step 8.
4. List what happened, with line numbers. Done when: you have every tool call, every failed command and every text the model wrote, each with its line number.
   - Tool calls: `grep -n -o -E '"name":"[^"]+","input":\{.{0,150}' <transcript>`
   - Failed commands: `grep -n '"type":"tool_result"' <transcript> | grep -E 'ERROR|EXIT CODE: [1-9]|Exit code [1-9]|"is_error":true' | cut -c1-400`. Only command and tool results count; a Read of a file that contains the word ERROR is not a failure.
   - Model text: `grep -n -o -E '"type":"text","text":".{0,150}' <transcript>`. The line that starts with `Base directory for this skill:` is the skill's text, not the model's words.
   - One event in full: `sed -n '<line>p' <transcript>`.
   - Session files only: lines that start with `{"type":"api-request` repeat earlier events. Skip matches on those lines.
   - The final reply: the `reply` of the last entry in `turns` in `summary.json`, or the last model text. `reply` is cut at 4000 characters; if it looks cut off, read `result` in the last `"type":"result"` line of the transcript.
5. Mark every step of the skill. Done when: each step from step 2 has one mark from the table and a citation.

   | Mark | Use it when | Cite |
   |---|---|---|
   | followed | the step's action is in the transcript and its "Done when" check is true | the lines of the action and its result |
   | wrong | the action is there but differs from the text (other command, flag, path or value), or its check failed and the model went on | the line, and the `SKILL.md` line it breaks |
   | skipped | no action for this step, but a later step has actions | the last line of the step before it and the first line of the step after it |
   | not reached | the run ended before this step | the last line of the transcript |

   - A step whose own "If" line says it does not apply is followed.
   - For each failed command from step 4, read the next model event. If it goes on as if the command worked, the error was ignored and that step is wrong. Exception: the skill says that result is fine (quote that line).
   - Check the final reply against the tool output. A claim ("check passed", "tests pass") with no matching output makes that step wrong.
   - No evidence either way: write `UNKNOWN: <what you searched for>`. Never guess a mark.
6. Check the run signals. Done when: each row has its value copied from `summary.json`, or you wrote `Signals: no summary.json`.

   | Field in `summary.json` | Problem when | Class |
   |---|---|---|
   | `empty_final_reply` | true | model failure mode (empty reply) |
   | `detectors.tool_markup_leak` | true | model failure mode (tool-call markup leak) |
   | `detectors.cjk_text` | true | model failure mode (non-English drift) |
   | `detectors.max_repeated_line` | 3 or more | missing stop condition, or model failure mode (loop) |
   | `detectors.identical_consecutive_tool_calls` | 2 or more | missing stop condition, or model failure mode (loop) |
   | `turns[].permission_denials` | not empty | harness/config if the skill needs that command; model failure mode (overreach) if not |
   | `turns[].subtype` | not `success` | harness/config (timeout, turn limit), unless the transcript ends in a loop |
   | `turns[].models` | has a name that does not contain the `model` field of `summary.json` (ignore a `[...]` ending). Compare these two fields only, never with `target-model.md` | harness/config |

7. Grade the pass criteria (eval runs only). Done when: each "Pass criteria" line is pass, fail or `UNKNOWN`, with its evidence: a `diff.txt` line, a `transcript.jsonl:<line>`, a `summary.json` field, or a file under `sandbox/`.
   - No eval file (a plain session): write `Pass criteria: no eval file`.
   - A criterion about a file or a command in the sandbox: check it in the run folder's `sandbox/` and quote what you read. No `sandbox/` folder: use `diff.txt` and the transcript's Write or Edit calls, and say so; if they do not settle it, write `UNKNOWN: no sandbox`.
8. Classify each skipped or wrong step. Go down the table and take the first row that fits. Done when: each skipped or wrong step has one class, and you have named the main failure.

   | Order | Class | Take it when |
   |---|---|---|
   | 1 | harness/config problem | step 6 found a harness signal, or a tool, plugin, file or script the step needs was missing |
   | 2 | skill not triggered | step 3 wrote `Loaded: no` |
   | 3 | script error ignored | the step's command failed (step 4) and the next action went on as if it worked |
   | 4 | skill text unclear | the model did what one plain reading of the text allows; quote the text and that reading |
   | 5 | step too big | the step asks for two or more actions and the model did only some of them |
   | 6 | missing stop condition | the model looped, retried without a limit, or went on where the skill gives no limit or stop |
   | 7 | model failure mode | the text is clear and the model still broke it; name the row of `${CLAUDE_PLUGIN_ROOT}/reference/target-model.md` |

   - For classes 3 to 7: quote the `SKILL.md` lines of that step, with line numbers, in the Main failure or Other causes line of the Output.
   - Take class 7 only if the quoted lines have one meaning. If a weak model could read them another way, it is class 4.
   - The main failure is the cause behind the most failed pass criteria. With no pass criteria, or a tie: the earliest skipped or wrong step.
9. Propose the smallest fix for each cause. Done when: each class from step 8 has one edit or `No skill change: <reason>`, and you have a re-test command.

   | Class | Smallest fix |
   |---|---|
   | harness/config problem | no skill change; name the setting (`target-model.md` harness settings, `--max-turns`, permissions) |
   | skill not triggered | the skill's `description`, or its row in the skill table of `${CLAUDE_PLUGIN_ROOT}/core.md` |
   | script error ignored | add `If it prints <exact error>: <action>.` to the step |
   | skill text unclear | rewrite the quoted sentence so it has one meaning |
   | step too big | split it into numbered steps, each with its own "Done when" |
   | missing stop condition | add a limit: "at most 2 times, then stop and report" |
   | model failure mode | the guard named in `target-model.md`; if the skill has it already: no skill change, re-test 3 times |

   - Write each edit as: file and the line number where the quoted current text starts, the current text in quotes, the new text in quotes.
   - Re-test: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/eval_run.py" testing/evals/<plugin>/<name>.md --model "<model>" --out "<new empty folder>" --repo "$(git rev-parse --show-toplevel)"`, 3 runs (see "Run an eval"). `<model>` is the `model` field of `summary.json`; with no summary.json, the model the user named; else ask.
   - Never apply the edit yourself. If the user wants it applied: open `clear-coding:writing-skills`.
10. Print the report and reply with it. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report diagnosing-skills`. Your reply is the lines it printed between its first and last lines (the two `==` lines), with every `<...>` filled in, and nothing before or after them. Done when: your reply starts with `Result:`, no `<...>` is left, and the report command was the last command you ran.

## Run an eval

1. From the repo root, run the eval into a new empty folder: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/eval_run.py" testing/evals/<plugin>/<name>.md --model "<model>" --out "eval-runs/<name>-<model>-1" --repo "$(git rev-parse --show-toplevel)"`. `<model>` is the model the user named, or else the `ANTHROPIC_MODEL` value in `${CLAUDE_PLUGIN_ROOT}/reference/target-model.md`. Keep the quotes: model names can contain `[` and `]`. Done when: it printed `Saved: <folder>/summary.json, transcript.jsonl, diff.txt, sandbox/`.
   - A run can take many minutes. If your shell tool has a time limit, run it in the background and wait for it to end.
   - If it prints `ERROR: setup failed`: the eval's Setup is broken. Stop and report the error; do not grade.
   - If it prints `ERROR: at least one turn ended with an error`: grade it anyway, and note the `subtype`.
2. Grade the run as in step 7 of "Steps". Done when: every pass criterion is marked with evidence.
   - If a criterion failed: diagnose that folder with steps 3 to 10 of "Steps".
3. When you judge a model, repeat steps 1 and 2 of this section until there are at least 3 runs, each in its own folder (`<name>-<model>-1`, `-2`, `-3`). Results vary between runs. Done when: you can write `<criterion>: passed <k> of <n> runs` for each criterion.

## Model swap

1. Run every eval (`ls testing/evals/*/*.md | grep -v /fixtures/`; `testing/evals/fixtures/` holds test data, not evals) 3 times on the new model, as in "Run an eval". Skip an eval that needs the Brain plugin when you do not use it: its Setup runs `make_fixture.py` (`grep -l make_fixture testing/evals/*/*.md` lists them). Done when: each eval you did not skip has 3 graded runs.
2. Compare with the old model on the same evals, 3 runs each. Run the old model too if its results are missing. Done when: you have a table `eval | old: k of 3 | new: k of 3`.
3. For each eval that passes fewer runs on the new model, diagnose one failed run with steps 3 to 10 of "Steps". Done when: each drop has a class and a citation.
4. Show the table and the drops, and recommend: switch or stay. Done when: the user has decided.
   - If the user decides to switch: update `plugins/clear-coding/reference/target-model.md` in the repo checkout (never the copy under `${CLAUDE_PLUGIN_ROOT}`) with the model, the route, the harness settings and each failure mode you saw, citing `transcript.jsonl:<line>`.

## Stop and ask

End each question message with the `Next:` line of its row, and end your turn.

- No skill name, or no transcript: ask "Which skill, and which transcript or eval run folder?" If you found several run folders, list them and recommend the newest. `Next: waiting for your answer, then step 1`
- The skill file is at none of the paths in step 2: ask for its path. `Next: waiting for your answer, then step 2`
- The transcript is empty, or no line is JSON: report it and ask for another file. `Next: waiting for your answer, then step 1`
- The eval's Setup fails: report the `ERROR` line and ask whether to fix the eval with `clear-coding:writing-skills`. `Next: waiting for your answer, then step 1 of "Run an eval"`

## Hard rules

- Diagnosis is read-only. Never edit, move or delete the transcript, `summary.json`, `diff.txt`, the eval or the skill. Never change a transcript or an eval to make results look better.
- Every mark and every cause cites `transcript.jsonl:<line>`. No evidence: write `UNKNOWN`. Do not guess.
- Quote the skill text (`SKILL.md:<line>`) before you blame the model.
- Judge a model on at least 3 runs. One run is not a result.
- Change a mark or a class only for new evidence (a line or file you had not read), never only because someone disagrees.

## Output

Step 10 prints this block with `work.py report`: it is your final reply.

```
Result: <one sentence: the main failure and the edit you propose>
Skill: <plugin>:<name>
Transcript: <path> (<n> lines)
Loaded: transcript.jsonl:<line> (<Skill call | skill text | Read of SKILL.md>) | no
Steps:
  1. <step in a few words> - <followed | wrong | skipped | not reached> - <citation, each line as transcript.jsonl:<line>>
Signals: <each problem field with its value> | none
Pass criteria: <k> of <n> passed. Failed: <criterion> (<evidence>) | no eval file
Main failure: <class> - <one sentence> (transcript.jsonl:<line>; SKILL.md:<line> "<quoted text>")
Other causes: <step n: class - one sentence (SKILL.md:<line> "<quoted text>")> | none
Proposed edits:
  1. <file>:<line>
     now: "<current text>"
     new: "<new text>"
     fixes: step <n>, <class>
Re-test: python3 "${CLAUDE_PLUGIN_ROOT}/scripts/eval_run.py" testing/evals/<plugin>/<name>.md --model "<model>" --out "<new folder>" --repo "$(git rev-parse --show-toplevel)"  (3 runs)
Files changed: none | plugins/clear-coding/reference/target-model.md (Model swap, after the user decided). New eval run folders: <paths> | none
Open: <UNKNOWN items and decisions for the user> | nothing
Notes: <one line the user must know | none>
```

A good step line, and a bad one:

- Good: `2. Write the failing test - skipped - step 1 ends at transcript.jsonl:28, step 3's first Edit (src/parse.py) is at transcript.jsonl:31; no test file written or run between them`
- Bad: `2. Write the failing test - skipped - the model probably thought it was not needed` (no line number, a guess)
