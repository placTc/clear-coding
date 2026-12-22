# Testing

Everything that tests this repo, except the control bar's own tests. Agents: the maintainer skill `.claude/skills/testing/SKILL.md` says what to run and in what order.

| Path | What it is | Run it with |
|---|---|---|
| `tests/` | Unit tests for `work.py`, `hooks/gate.py`, `eval_run.py` and `skill_lint.py`. No model. | `python3 -m unittest discover -s testing/tests -v` |
| `evals/clear-coding/` | One scenario per skill, plus whole-chain scenarios (`feature-chain*.md`). Each has Setup, Prompt, User replies, Pass criteria and Traps. | `python3 plugins/clear-coding/scripts/eval_run.py testing/evals/clear-coding/<skill>.md --model <model> --out <empty folder>` |
| `evals/fixtures/` | Files that eval Setups copy into the sandbox (`"$REPO/testing/evals/fixtures/<skill>/..."`). Not evals. | - |
| `realworld/` | The real-world trial: 10 features of a real project (sqlite-utils), driven by a simulated user and graded. | see [realworld/README.md](realworld/README.md) |

All commands run from the repo root.

The tests against the real Brain are skipped by default. With a brain checkout: `BRAIN_PLUGIN_DIR=<brain>/plugins/brain python3 -m unittest testing/tests/test_brain_bridge.py`.

The control bar plugin keeps its tests in `plugins/clear-coding-bar/tests/`, because `claude plugin test plugins/clear-coding-bar` looks for them there. Run that command for them.

## Evals

`eval_run.py` builds a throwaway sandbox from the eval's Setup, runs `claude -p` in it with every plugin of the repo loaded, and saves `summary.json`, `transcript.jsonl` and `diff.txt` in `--out`. In Setup, `$DIR` is the sandbox and `$REPO` is the repo root (`--repo`, default: this repo). Then grade each "Pass criteria" line from those files, never from the model's own report. Results vary between runs: judge a model on at least 3 runs.

If Setup writes `$DIR/eval.env` (`KEY=VALUE` lines, for example `BRAIN_KB_ROOT=$DIR/kbs`), every `claude` turn of the run, `--reply` turns too, gets those variables.

Each turn in `summary.json` has a `form` object. `marker` is the report marker (`== <plugin> report <skill>: ... ==`) that the turn's last command printed, or `null`. `pass` says whether the turn's final reply fills in that skeleton (the check the Stop hook in `hooks/gate.py` uses), or is `null`. The skeleton ends at the report's end line (`== end of <plugin> report ...`), so output after it never counts, and a question turn (the last line starts with `Next: waiting for your answer`, or a line starts with `Reply with `) is never checked, so its `marker` is `null`; `problems` says why not. Use it as evidence for a "the final reply follows the Output block" criterion, after reading the reply itself.

The same tool runs another repo's evals: `--repo <other repo>` loads that repo's `plugins/*/` instead, and `--plugin-dir <folder>` (repeatable) adds one more plugin.

### Evals that need Brain

An eval whose header says it "needs Brain and clear-coding together" runs with both plugins loaded. Its Setup builds the fixture with `$REPO/testing/tests/make_fixture.py`, which only the brain repo has, so `--repo` is a brain snapshot and `--plugin-dir` adds clear-coding; the command in the table above fails its Setup. Use frozen clones of named commits, so an edit made while the eval runs cannot change it:

```sh
git clone -q <brain repo> <brain snap> && git -C <brain snap> checkout -q <brain commit>
git clone -q <clear-coding repo> <cc snap> && git -C <cc snap> checkout -q <clear-coding commit>
python3 <cc snap>/plugins/clear-coding/scripts/eval_run.py <cc snap>/testing/evals/clear-coding/<eval>.md \
  --repo <brain snap> --plugin-dir <cc snap>/plugins/clear-coding --model <model> --out <new empty folder>
```

Start the `eval_run.py` command above detached, the way `.claude/skills/testing/SKILL.md` step 6 wraps its own (`setsid nohup <the command> > <out>.log 2>&1 & echo $!`), and wait on that PID as step 6 says. Step 6's own `eval_run.py` line has no `--plugin-dir` and fails these evals' Setup. Setup writes `$DIR/eval.env` (`BRAIN_KB_ROOT=$DIR/kbs`, `BRAIN_GATE=off`, `CLEAR_CODING_GATE=off` and a git identity), so every turn uses the fixture's KBs and no prompt stops the headless run. Grade from `summary.json`, `transcript.jsonl`, `diff.txt`, the sandbox and the fixture's bare KB remote under `sandbox/remotes/` (each eval's Pass criteria name the exact path), never from the model's report.
