---
name: testing
description: Use when you changed this repo's skills, scripts, hooks or plugins and must prove the change works, or when asked to run the tests, a skill eval or the real-world trial. You get each check's result from fresh command output.
---
# Testing this repo

Run the checks that prove a change to clear-coding works, from the cheapest to the most expensive. This skill is for people and agents who develop this repo, not for plugin users. Run every command from the repo root.

## When to use

- Use when: you changed anything under `plugins/`, `testing/` or `.claude-plugin/` and are about to say it works.
- Use when: the user asks to run the tests, an eval or the real-world trial.
- Do not use when: you are using the clear-coding plugins in another repo. Use `clear-coding:verification-before-completion` there.

## Steps

1. Run the unit tests: `python3 -m unittest discover -s testing/tests -v`. Done when: the last line is `OK`.
   - If you changed a shell script, also run `bash -n <script>` (for example `bash -n testing/realworld/setup.sh`). It must print nothing.
2. Lint the skills: `python3 plugins/clear-coding/scripts/skill_lint.py .`. Done when: it prints `0 error(s)`.
   - It also checks that `plugins/clear-coding/core.md` is under 6000 characters, that every skill has an eval in `testing/evals/<plugin>/<skill>.md` and that `SKILLS.md` lists every skill.
3. Validate the marketplace and both plugins: `claude plugin validate .`, `claude plugin validate plugins/clear-coding` and `claude plugin validate plugins/clear-coding-bar`. Done when: each prints `Validation passed` (warnings are fine).
4. Run the control bar's tests: `claude plugin test plugins/clear-coding-bar`. They live in `plugins/clear-coding-bar/tests/`. Done when: it prints `0 fail`.
5. If you will edit the plugins while evals run, make a frozen snapshot of the whole repo first: `SNAP=<scratch folder>/snap && rm -rf "$SNAP" && mkdir -p "$SNAP" && cp -a . "$SNAP"`. Otherwise use `SNAP=.`. Done when: `ls "$SNAP/plugins"` lists `clear-coding` and `clear-coding-bar`.
6. Run the eval of each skill you changed, on a small model, into a new folder that does not exist yet. `<model>` is the model the user named, else the `ANTHROPIC_MODEL` value in `plugins/clear-coding/reference/target-model.md`. Start it detached and note the PID it echoes:
   `setsid nohup python3 plugins/clear-coding/scripts/eval_run.py testing/evals/clear-coding/<skill>.md --model "<model>" --repo "$SNAP" --out <out> > <out>.log 2>&1 & echo $!`
   Then repeat `timeout 590 tail --pid=<PID> -f /dev/null; kill -0 <PID> 2>/dev/null && echo RUNNING || echo DONE` until it prints `DONE`. Done when: `<out>.log` ends with `Saved: <out>/summary.json, transcript.jsonl, diff.txt, sandbox/`.
   - An eval whose header says it needs Brain and clear-coding together runs with the command in `testing/README.md`, section "Evals that need Brain" (`--repo <brain snap> --plugin-dir <cc snap>/plugins/clear-coding`), not with the line above.
   - If the log says `ERROR: setup failed`: stop and ask (see Stop and ask).
   - If the model's turns need environment variables (for example `BRAIN_KB_ROOT` for a Brain eval), the eval's Setup writes them to `$DIR/eval.env` as `KEY=VALUE` lines; `eval_run.py` passes them to every turn, `--reply` turns too.
   - If the eval has no "User replies" and the model asks a question, answer it as the user would: `eval_run.py --out <out> --reply "<message>"`, started and waited on the same way.
7. Grade the eval. For each "Pass criteria" line, read the file that proves it (`summary.json`, `transcript.jsonl`, `diff.txt` or a file under `<out>/sandbox/`) and write `pass` or `fail` with the text you read. For a criterion about the final reply's form, also quote that turn's `form` object in `summary.json` (`marker`, `pass`, `problems`). Done when: every criterion has a mark and a quote.
   - To judge a model rather than a change, repeat steps 6 and 7 until there are 3 runs.
   - `clear-coding:diagnosing-skills` finds why a criterion failed.
8. Run the real-world trial only if the user asked for it, or you changed a skill, hook or script of the feature chain and the user agreed to the cost. Follow "Run a round" in `testing/realworld/README.md`. Done when: the round returned one row per feature, and you checked at least one failed row against its transcript.
9. For each failure in step 7 or 8, find the root cause in the transcript, then fix it in your checkout (never in the snapshot), and run the failed eval or feature again plus 2 that passed as regression checks. Done when: the re-runs pass, or you have tried 2 fixes for that failure.
10. Write the report in the Output format. Done when: every line comes from command output of this session.

## Stop and ask

- `claude` cannot reach the model (an auth error, or the model does not exist): report the error and ask which model to use.
- An eval's Setup fails: report the `ERROR` line and ask whether to fix the eval with `clear-coding:writing-skills`.
- A full real-world round is about to start and the user did not ask for one: say how many features it runs and ask first.
- A failure needs a change you cannot make in the general way the last hard rule asks for: describe the root cause and ask.

## Hard rules

- Run evals and trials from a frozen snapshot copy (`--repo <snapshot>`) whenever you will edit the plugins while they run.
- Exactly one driver per `--out` folder. Never send a reply to a run folder that another driver started.
- Wait only on the PID you started. Never use `pgrep` or `pkill` with a pattern: it matches your own shell too.
- Write helper files (reply texts, scripts) only inside the run folder, for example `<out>/driver/`, created after `eval_run.py` has created `<out>`.
- Before you resume an interrupted run, kill its leftover `eval_run.py` processes: list them with `ps -eo pid,args | grep '[e]val_run.py'` and `kill` the exact PIDs whose `--out` is that run.
- Grade only from transcript and sandbox evidence, never from the model's own report.
- When a run shows a mistake, fix its root cause in the most general way for weak, small models (clearer skill text, a script check or a hook), never with a patch for one feature, one eval or one tool.

## Output

```
Unit tests: <"Ran <n> tests ... OK" | the FAILED line>
Skill lint: <n> skill(s) checked, <k> error(s)
Plugin validate: marketplace <passed | failed>, clear-coding <passed | failed>, clear-coding-bar <passed | failed>
Bar tests: <p> pass, <f> fail
Evals: <skill> on <model>: <k> of <n> criteria passed (<out>) | not run: <reason>
Real-world: <round>: <k>/<n> strict passes (<runs folder>) | not run: <reason>
Open: <each failure: root cause and fix, or "nothing">
```
