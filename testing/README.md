# Testing

Everything that tests this repo, except the control bar's own tests. Agents: the maintainer skill `.claude/skills/testing/SKILL.md` says what to run and in what order.

| Path | What it is | Run it with |
|---|---|---|
| `tests/` | Unit tests for `work.py`, `hooks/gate.py` and `eval_run.py`. No model. | `python3 -m unittest discover -s testing/tests -v` |
| `evals/clear-coding/` | One scenario per skill, plus whole-chain scenarios (`feature-chain*.md`). Each has Setup, Prompt, User replies, Pass criteria and Traps. | `python3 plugins/clear-coding/scripts/eval_run.py testing/evals/clear-coding/<skill>.md --model <model> --out <empty folder>` |
| `evals/fixtures/` | Files that eval Setups copy into the sandbox (`"$REPO/testing/evals/fixtures/<skill>/..."`). Not evals. | - |
| `realworld/` | The real-world trial: 10 features of a real project (sqlite-utils), driven by a simulated user and graded. | see [realworld/README.md](realworld/README.md) |

All commands run from the repo root.

The control bar plugin keeps its tests in `plugins/clear-coding-bar/tests/`, because `claude plugin test plugins/clear-coding-bar` looks for them there. Run that command for them.

## Evals

`eval_run.py` builds a throwaway sandbox from the eval's Setup, runs `claude -p` in it with every plugin of the repo loaded, and saves `summary.json`, `transcript.jsonl` and `diff.txt` in `--out`. In Setup, `$DIR` is the sandbox and `$REPO` is the repo root (`--repo`, default: this repo). Then grade each "Pass criteria" line from those files, never from the model's own report. Results vary between runs: judge a model on at least 3 runs.

The same tool runs another repo's evals: `--repo <other repo>` loads that repo's `plugins/*/` instead, and `--plugin-dir <folder>` (repeatable) adds one more plugin.
