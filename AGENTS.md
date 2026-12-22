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
- A skill names a `brain:*` skill or runs a Brain command only behind the three-state check, worded as the skills already word it: run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain`; if its first line is `brain: on`, do the Brain step; if it starts with `docs:` (Brain is off; put this row first), follow `plugins/clear-coding/reference/docs-step.md`, which does the step by the project's own docs instructions or else skips it, and do not mention Brain in the reply; if it starts with `brain: unavailable`, show the user that whole line unless it was shown earlier in this session, skip the step and go on; a step that cannot be done without Brain, such as approving a spec that is already a Brain feature, stops to ask instead, as writing-specs step 15 does (on a `docs:` line it says the spec was written with the Brain plugin, which is not loaded here). When Brain is off or unavailable, finishing keeps a worktree that has a `.brain/kb` folder, because nothing can check it for unpublished edits. Never test for Brain's settings files or for a `brain` command on `PATH`. clear-coding must work without Brain.
- When a test run shows a mistake, fix its root cause in the most general way for weak, small models (clearer skill text, a script check or a hook), never with a patch for one case.

## Editing scripts and hooks (`work.py`, `gate.py`, `skill_lint.py`, `eval_run.py`)

- Standard library only, Python 3.11+. Error messages say what is wrong **and** the exact fix.
- Add or change a test in `testing/tests/` for each behaviour you add or change.
- clear-coding may run Brain's `bin/brain`, and only the one `work.py brain` found: a folder on `PATH` (symlinks resolved) that is the `bin/` of a plugin whose `.claude-plugin/plugin.json` names `brain`, never the first `brain` on `PATH`. Beyond that `name`, it never reads Brain's files.

## Testing

- Follow `.claude/skills/testing/SKILL.md`. At least, before you say a change works:
  `python3 -m unittest discover -s testing/tests -v` and `python3 plugins/clear-coding/scripts/skill_lint.py .`
- A change to `plugins/clear-coding-bar/`: also `claude plugin test plugins/clear-coding-bar`.
