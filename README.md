# clear-coding

A coding workflow for Claude Code, written so a small, fast model can follow it: idea → spec → plan → tests → code → review → finish. Each skill is a short list of numbered steps with a check after each one, and scripts do the work small models get wrong (dates, file names, validation, which tasks can run in parallel).

Two plugins:

- `clear-coding`: the skills, the always-on rules (`core.md`), the hooks and `work.py`.
- `clear-coding-bar`: buttons for the workflow settings: a band above the prompt in the CLI and desktop app, and in the output of `/clear-coding-settings` everywhere (VS Code included).

**What each skill does and how they connect: [SKILLS.md](SKILLS.md).**

## Layout

| Path | What it is |
|---|---|
| `.claude-plugin/marketplace.json` | The marketplace `clear-coding`: plugins `clear-coding` and `clear-coding-bar`. |
| `plugins/clear-coding/skills/` | One folder per skill. |
| `plugins/clear-coding/core.md` | Always-on rules, injected at session start and into every subagent. |
| `plugins/clear-coding/hooks/` | `gate.py`: a person confirms spec approval, `cat -n` on several files is refused (its line numbers are wrong after the first file), no branch is deleted while a branch is being finished unless the user types `discard`, subagents get `core.md`, a Stop hook checks that a reply fills in the report skeleton `work.py report` printed (up to its `== end of ... report ==` line; a question turn is never checked) and shows the finishing menu `work.py menu` printed, asks again when a turn or a subagent ends without a real reply, or when a report gives a result for a command that never ran, and keeps a finished plan moving to the finishing menu. |
| `plugins/clear-coding/scripts/` | `work.py` (spec and plan files, settings, checks, the approval message, the finishing menu, the Brain state: `work.py brain`), `skill_lint.py` (skill shape), `eval_run.py` (runs an eval against a model). |
| `plugins/clear-coding/templates/` | Spec and plan templates. |
| `plugins/clear-coding/reference/workflow.md` | How the skills hand work to each other. |
| `plugins/clear-coding/reference/docs-step.md` | How a docs step follows the project's own docs instructions when Brain is off. |
| `plugins/clear-coding/reference/target-model.md` | How to set up a small model, and the weak spots of such models this repo guards against. |
| `plugins/clear-coding-bar/` | The control bar: `hooks/register.tsx` and its tests in `tests/`. |
| `testing/` | Unit tests, skill evals and their fixtures, and the real-world trial. See [testing/README.md](testing/README.md). |
| `.claude/skills/testing/` | Maintainer skill: how to test this repo. |

## Install

You need git and Python 3.11 or newer, available as `python3`.

In the repo where you want the workflow, commit this as `.claude/settings.json`. If your team uses its own copy of this repo, put that URL there instead:

```json
{
  "extraKnownMarketplaces": {
    "clear-coding": { "source": { "source": "git", "url": "https://github.com/placTc/clear-coding.git" } }
  },
  "enabledPlugins": { "clear-coding@clear-coding": true, "clear-coding-bar@clear-coding": true },
  "permissions": {
    "ask": ["Bash(git push *)", "Bash(git -C * push *)", "Bash(git reset --hard *)", "Bash(git clean *)", "Bash(git branch -D *)", "Bash(git -C * branch -D *)", "Bash(rm -rf *)", "Bash(sudo *)", "Bash(kill *)", "Bash(pkill *)", "Bash(killall *)", "Bash(systemctl *)"],
    "deny": ["Read(**/.env)", "Read(~/.ssh/**)", "Read(**/*.pem)", "Read(**/*.key)"]
  }
}
```

The `ask` and `deny` rules back up the "never do these without OK" list in `core.md`: a person confirms each `ask`. Headless runs (`claude -p`) deny what is on `ask`, and a repo with test certificates should drop the `*.pem` and `*.key` lines. They match the usual spelling only, so they are not a security boundary.

The committed file registers the marketplace and enables the plugins, but it does not install them (seen on Claude Code 2.1.354). After you open and trust the repo, run the two `claude plugin install` commands below once, each person, and check with `claude plugin list`. Then start a new session and ask for a feature; the skills open on their own.

Or from the command line, inside that repo:

```sh
claude plugin marketplace add https://github.com/placTc/clear-coding.git --scope project
claude plugin install clear-coding@clear-coding --scope project
claude plugin install clear-coding-bar@clear-coding --scope project
```

`clear-coding-bar` is optional.

## Workflow settings

Each repo keeps them in `work/settings.json` at its git root. A missing file or key means the default.

| Key | Values | Default |
|---|---|---|
| `spec_review` | `parallel`, `sequential`, `off` | `parallel` |
| `spec_review_rounds` | `1`, `2`, `3` | `2` |
| `auto_execute` | `true`, `false` | `true` |

What each one does: [SKILLS.md](SKILLS.md#settings). Change them with the control bar, with `/clear-coding-settings`, or with `python3 <plugin>/scripts/work.py settings set <key> <value>`.

**Reply checks.** Hooks send a reply back when it is empty, breaks its report form, or names a command that never ran, and they remind the model to finish a plan. If they send back good replies with your model, switch them off: add `"env": { "CLEAR_CODING_REPLY_CHECKS": "off" }` to `.claude/settings.json` (the team) or `.claude/settings.local.json` (only you) and restart Claude Code. The spec approval question stays on.

## The control bar

`clear-coding-bar` shows the three settings as buttons in a band above the prompt (CLI and desktop app). `/clear-coding-settings` with no argument shows the same buttons in its output on every surface, VS Code included; with an argument it sets one value (`spec-review parallel|sequential|off`, `rounds 1|2|3`, `auto-run on|off`). It reads and writes the same `work/settings.json` as `work.py`, and never rewrites a file it cannot fully read.

## Brain (optional)

clear-coding works alone. Before each Brain step, a skill runs `work.py brain`, which prints one of three states:

- `brain: on`: Brain, a separate plugin that keeps a team's docs, is loaded in this session, and the repo is a Brain product whose KB is on this machine (Brain clones a missing KB first). The Brain steps run: product context first, doc updates before finishing, ADRs for lasting decisions. clear-coding also runs Brain's commands: the spec is a Brain feature in `.brain/kb`, approved with Brain's `accept` (a person confirms it), and finishing publishes the KB edits before it merges (option 1) or pushes (option 2), because from Brain 0.3.0 on, the docs of a branch enter the KB only when its code is merged (features and decisions go in at once; Brain 0.2.0 publishes everything at once). When publish fails, it merges and pushes nothing and asks you; if you reply `go on`, it goes on without these docs and keeps the worktree. On discard it does not publish, and while `.brain/kb` holds unpublished edits it deletes nothing and asks you to run `brain discard-edits` (or `brain publish`) first.
- `docs: follow this project's own docs instructions; ...` (Brain is off): the plugin is not loaded, the repo has no Brain settings, or it is the KB repo. The docs steps follow [your own docs instructions](#your-own-docs), if you have any, and Brain is not mentioned. A `brain` command on `PATH` alone does not turn Brain on. Finishing keeps a worktree that has a `.brain/kb` folder, because nothing can check it for unpublished edits.
- `brain: unavailable. ...`: Brain is on for this repo but cannot be used, for example its KB cannot be cloned. The line gives Brain's reason and fix. It is shown once, the Brain steps are skipped and the rest of the work goes on. A new spec goes to `work/specs/`, and the message that asks for its approval shows the line again, with the `brain new-feature` command that moves the spec into the KB later. Finishing keeps a worktree that has a `.brain/kb` folder, because nothing can check it for unpublished edits.

clear-coding runs only the `bin/brain` that `work.py brain` found: a folder on `PATH` (symlinks resolved) that is the `bin/` of a plugin whose `.claude-plugin/plugin.json` names `brain`. Beyond that `name`, it reads none of Brain's files.

## Your own docs

Without Brain, clear-coding reads, updates and records docs the way your project says: with a docs skill in the session (another plugin's, or one in `.claude/skills/`), or with a rule in `AGENTS.md` or `CLAUDE.md`, for example:

```
## Docs
When a change alters behaviour, update `docs/behaviour.md` in the same branch.
```

The changed docs go in the same commit and review as the code, and the finishing report's `Docs:` line says what was updated. With neither, the docs steps are skipped. The full rule is in [docs-step.md](plugins/clear-coding/reference/docs-step.md).

## Use a different model

The skills do not name a model. To run Claude Code with another provider that has an Anthropic-compatible API, set the environment variables listed in `plugins/clear-coding/reference/target-model.md`. Whoever hosts the model reads [target-model.md](plugins/clear-coding/reference/target-model.md) first: the server settings decide more than any skill. When you switch models, run the evals on the new model first (`clear-coding:diagnosing-skills`, "Model swap") and update that file. If you do not use Brain, skip the evals that need it: `brain-unavailable`, `feature-chain-brain`, `writing-specs-brain`, `finishing-publishes-first`, `finishing-publish-fails` and `finishing-discard-unpublished` (their Setup runs `make_fixture.py`).

## Work on this repo

- Rules for agents and people: [AGENTS.md](AGENTS.md).
- Change a skill: follow `plugins/clear-coding/skills/writing-skills/SKILL.md`.
- Test a change: `.claude/skills/testing/SKILL.md`. The quick checks:

  ```sh
  python3 -m unittest discover -s testing/tests -v
  python3 plugins/clear-coding/scripts/skill_lint.py .
  claude plugin test plugins/clear-coding-bar
  ```

- Run one skill's eval against a model:

  ```sh
  python3 plugins/clear-coding/scripts/eval_run.py testing/evals/clear-coding/test-driven-development.md --model <model> --out "$(mktemp -d)/run"
  ```

  `--out` must be a new or empty folder. It builds a sandbox, runs the scenario headlessly and saves `summary.json`, `transcript.jsonl` and `diff.txt`. Then check each "Pass criteria" line in the eval against those files. `clear-coding:diagnosing-skills` explains how to find why a skill was not followed. Results vary between runs: judge a model on at least 3 runs.

- CI (`.gitlab-ci.yml`) runs the unit tests and the skill lint on merge requests and on the default branch.

## License

[MIT](LICENSE)
