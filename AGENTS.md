# Agent rules for this repo

This repo holds the clear-coding Claude Code plugins in `plugins/`, published through `.claude-plugin/marketplace.json`. Read `README.md` for the layout.

## Standing rules

- Design: "The smallest design and implementation that does the job while not breaking the rest of the code and keeping the code flexible."
- The tools run in an network without internet access (the CI image is built online and carried in). Add no runtime internet access: no downloads, package installs or web calls from skills, hooks or scripts. The real-world trial in `testing/realworld/` clones and installs from the internet: it is a dev-only tool and never part of the plugins.

## Editing skills (`plugins/*/skills/`)

- Follow `plugins/clear-coding/skills/writing-skills/SKILL.md`. The target model is a small, fast model; every rule there exists because such models fail without it.
- Skills describe *how to work*. Product facts belong in a product's docs, never in skills.
- Anything a script can decide (dates, numbering, validation, exit codes) goes in `work.py`, not in skill prose.
- `plugins/clear-coding/core.md` is injected into every session and every subagent: keep it under 6,000 characters.
- A changed skill gets its row in `SKILLS.md` updated and its eval in `testing/evals/clear-coding/` updated and run.
- `brain:*` skills may be named only behind a condition such as "if the repo has `brain.toml`": clear-coding must work without Brain.
- When a test run shows a mistake, fix its root cause in the most general way for weak, small models (clearer skill text, a script check or a hook), never with a patch for one case.

## Editing scripts and hooks (`work.py`, `gate.py`, `skill_lint.py`, `eval_run.py`)

- Standard library only, Python 3.11+. Error messages say what is wrong **and** the exact fix.
- Add or change a test in `testing/tests/` for each behaviour you add or change.

## Testing

- Follow `.claude/skills/testing/SKILL.md`. At least, before you say a change works:
  `python3 -m unittest discover -s testing/tests -v` and `python3 plugins/clear-coding/scripts/skill_lint.py .`
- A change to `plugins/clear-coding-bar/`: also `claude plugin test plugins/clear-coding-bar`.
