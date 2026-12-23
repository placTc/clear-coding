# Agent rules for this repo

This repo holds the clear-coding Claude Code plugins in `plugins/`, published through `.claude-plugin/marketplace.json`. Read `README.md` for the layout and `SKILLS.md` for what each skill does.

## What this is

- Workflow skills for small, fast models: brainstorm -> spec -> plan -> parallel or sequential execution -> verification -> code review -> finishing menu. Small changes skip the spec and plan. `plugins/clear-coding/reference/workflow.md` shows how the skills hand over.
- Users: teams whose model needs explicit steps. The weak spots the repo guards against, and the guard for each, are in `plugins/clear-coding/reference/target-model.md`. Add a row there when you add a guard.
- `clear-coding` works alone. `clear-coding-bar` (settings buttons) is optional. Brain, a separate plugin that keeps a team's docs, is optional too.
- State lives in the user's repo: `work/specs/`, `work/plans/`, `work/settings.json`. Task status and the start commit are in the plan file, so a new session can go on with `run the plan <path>`.

## Standing rules

- Design: "The smallest design and implementation that does the job while not breaking the rest of the code and keeping the code flexible."
- The plugins may use the network, but only for something that is missing on the machine: look there first. When the network is away, keep working, or say what is missing and how to fix it. Today nothing in the hooks and scripts needs it. The real-world trial in `testing/realworld/` clones and installs from the internet: it is a dev-only tool and never part of the plugins.

- This repo is public. Name no specific AI model, team, company, server or private repo in files, commit messages or examples: write `<model>`. Put no session links in commits; an AI credit line is `Co-Authored-By: Claude <noreply@anthropic.com>`. Private notes go in `CLAUDE.local.md`, which is never committed.
- A new behaviour or a changed contract: write a short proposal, let the owner accept it, then build. A bug fix needs no proposal.
- Never force-push. Scan the diff for secrets and personal details before each push.

## Editing skills (`plugins/*/skills/`)

- Follow `plugins/clear-coding/skills/writing-skills/SKILL.md`. The target model is a small, fast model; every rule there exists because such models fail without it.
- Skills describe *how to work*. Product facts belong in a product's docs, never in skills.
- Anything a script can decide (dates, numbering, validation, exit codes) goes in `work.py`, not in skill prose.
- `plugins/clear-coding/core.md` is injected into every session and every subagent: keep it under 6,000 characters.
- A changed skill gets its row in `SKILLS.md` updated and its eval in `testing/evals/clear-coding/` updated and run.
- A skill names a `brain:*` skill or runs a Brain command only behind the three-state check, worded as the skills already word it: run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" brain`; if its first line is `brain: on`, do the Brain step; if it starts with `docs:` (Brain is off; put this row first), follow `plugins/clear-coding/reference/docs-step.md`, which does the step by the project's own docs instructions or else skips it, and do not mention Brain in the reply; if it starts with `brain: unavailable`, show the user that whole line unless it was shown earlier in this session, skip the step and go on; a step that cannot be done without Brain, such as approving a spec that is already a Brain feature, stops to ask instead, as writing-specs step 15 does (on a `docs:` line it says the spec was written with the Brain plugin, which is not loaded here). When Brain is off or unavailable, finishing keeps a worktree that has a `.brain/kb` folder, because nothing can check it for unpublished edits. Never test for Brain's settings files or for a `brain` command on `PATH`. clear-coding must work without Brain.
- Prefer, in this order: a script that does the step, a hook that checks it, a "Done when" with a visible result, more prose. Evals show that small models skip prose rules that stand far from the moment they apply, copy a printed command or template as it is, and forget flags and marker lines.
- Two skills must not give different orders for the same moment. When one skill opens another, say in both who writes the report and where the run goes on.
- When a test run shows a mistake, fix its root cause in the most general way for weak, small models (clearer skill text, a script check or a hook), never with a patch for one case.

## Editing scripts and hooks (`work.py`, `gate.py`, `skill_lint.py`, `eval_run.py`)

- Standard library only, Python 3.11+. Error messages say what is wrong **and** the exact fix.
- Add or change a test in `testing/tests/` for each behaviour you add or change.
- clear-coding may run Brain's `bin/brain`, and only the one `work.py brain` found: a folder on `PATH` (symlinks resolved) that is the `bin/` of a plugin whose `.claude-plugin/plugin.json` names `brain`, never the first `brain` on `PATH`. Beyond that `name`, it never reads Brain's files.

- `work.py` refuses to run from inside the plugin folder: a model that did `cd` there once wrote the user's spec into the plugin.
- Never decide from how a command is spelled when its output shows the same thing: models call `work.py` through variables, with `cd`, or chained.

### Hooks (`hooks/gate.py`)

- `approval` (PreToolUse on Bash): a person confirms `approve-spec`. `CLEAR_CODING_GATE=off` switches this off, for eval runs only. It also refuses `cat -n` on several files and gives the `grep -n ""` command to run instead. And it refuses to delete a branch from the moment finishing-a-development-branch is opened until the user types `discard` or the finishing report is printed. The variable switches neither of these off.
- `work.py check-spec` prints the approval message between two lines that the Stop hook does not know, on purpose: that message is never sent back.
- `subagent` (SubagentStart): gives a subagent `core.md` with a preface that its prompt is its whole task.
- `stop` (Stop, SubagentStop) sends a reply back when it is empty, only announces a step, leaks tool markup, is in another language, breaks the report skeleton that `work.py report` printed, leaves out or changes a line of the menu that `work.py menu` printed (other `:`, `,`, bold and backticks are fine), or gives a result for a command that never ran. It also sends finishing on when it ran its tests in this turn and the turn ends with no menu, report or question. It also moves a finished plan on to the finishing menu, at most 3 times per plan. `CLEAR_CODING_REPLY_CHECKS=off` turns `stop` off; it is an environment value so the model cannot switch it off itself.
- A wrong block is worse than a miss: when in doubt, let the reply pass. A question turn (`is_question`) is never blocked, and the finishing menu only when a printed line is missing or changed: text before it often tells the user something useful. One block gives one instruction, and never tells the model to add nothing or to end its turn: that once gave the user an empty reply.
- Session files also hold entries that are not messages: read only `user` and `assistant` entries. The file can lag behind; `last_assistant_message` in the event is current.
- Before you change `stop`, replay the old and new hook on the turn ends of saved eval runs (`transcript.jsonl`) and explain every difference.

### The contract with Brain

- `work.py check-spec` puts what the user must know about Brain under the `Review:` line of the approval message: the `brain: unavailable` line with the command that moves the spec into the KB later, or a `Not published:` line. `new-spec` does not print it.
- `work.py` run from inside `.brain/kb` goes to the product's folder first: the KB is a git repo of its own.
- `work.py brain` prints one of three first lines: `brain: on`, a line that starts with `docs:` (Brain is off), or a line that starts with `brain: unavailable` and gives the reason and the fix. `testing/tests/test_brain_bridge.py` checks it against a real Brain.
- With Brain on, a spec is a Brain feature in `.brain/kb`: `work.py` creates it, Brain's `accept` approves it, and `approve-spec` refuses it. Finishing publishes KB edits before it merges or pushes: from Brain 0.3.0 on, Brain keeps docs back until the small file that `brain publish` commits to the branch is merged, so a later publish may never reach the KB. Brain 0.2.0 publishes docs at once; the order does no harm there. When it fails, finishing asks before it goes on. It keeps a worktree while its KB edits are not published.
- The skills and `work.py` read these texts of `brain publish`, so they change in both repos together: `Nothing to publish`, the `ERROR:` and `EXIT CODE:` lines, `the feature and decision files of this publish are published` (the spec went out, other docs did not) and the commit name `Docs for this change (Brain)`.
- Both plugins use the same report marker lines (`== <plugin> report <skill>: ... ==`), and each has its own Stop hook. Changing the marker or the three lines breaks Brain: agree on it in both repos first.

## Testing

- Follow `.claude/skills/testing/SKILL.md`. At least, before you say a change works:
  `python3 -m unittest discover -s testing/tests -v` and `python3 plugins/clear-coding/scripts/skill_lint.py .`
- A change to `plugins/clear-coding-bar/`: also `claude plugin test plugins/clear-coding-bar`.
- Judge a change by three questions, in this order: is the real result right, did a hook block a good reply, was the user misled? Form slips come after those.
- After a full check, a repeat check covers only the fix and what it touches. Model evals cost time and money: run them at the end of a development cycle, not for every change.
- Install from the marketplace once per release candidate as well: evals load the plugins from a folder and never test the install.

## Release

1. Set `version` in the `plugin.json` of each plugin that changed. Users stay on their version until that number changes. The two plugins have separate versions.
2. Run every check in `.claude/skills/testing/SKILL.md`, then the evals of the changed skills. Release when every real result is right, no hook blocked a good reply, no reply was empty and no user was misled.
3. Commit, push `main`, then run `claude plugin tag --push` in the plugin's folder. It makes the tag `<plugin>--v<version>`.

## Open work

Seen in evals or tests, not fixed yet. None of them made a real result wrong in an eval:

- The plan report is skipped when the user names the branch choice before the finishing menu. Idea: step 1 of finishing-a-development-branch prints it when a finished plan has none.
- The Stop hook cannot see a report that is due in the middle of a run, nor that a helper skill's report was sent in place of the skill the user's task opened.
- `work.py check` already prints the waves, so models skip `work.py next`. Idea: one command prints both.
- Models fill in the reviewer prompts by hand and forget slots. Idea: `work.py` prints them, and applies review findings.
- After a review, models sometimes fix the findings the user picked without opening receiving-code-review, and once reviewed the branch themselves instead of starting the reviewer, saying there was no subagent tool.
- `work.py brain` shows up in texts to users without Brain. Idea: rename it to `work.py docs`, together with Brain.
- Finishing runs the status check and the worktree removal in one call, so a failed check does not stop the removal. Idea: a `work.py` command that checks and removes.
- `${PIPESTATUS[0]}` is empty in zsh, so a piped test command shows no exit code. Idea: tell models not to pipe the test command.
- The `When Brain works again:` command of `work.py check-spec` ends by deleting the spec file. A plan already made from that spec then fails `work.py check`. Idea: the line says to keep the file while a plan uses it.
- `work.py check` accepts stray text at the end of a plan, such as a `</content>` line.
- A spec that is edited after its approval keeps `status: approved`.
- Finishing runs the docs step (step 3) before the menu, also for work the user does not want.
- A spec's checks may name a program that is not installed, such as `pytest`. The run then stops to ask. Idea: `work.py check-spec` warns.
- The `Open:` line of the finishing report sometimes leaves out "worktree kept: unpublished KB edits". Idea: `work.py report` fills it in.
- The Stop hook moves a finished plan on to finishing only once per turn end, so a second announcement without action passes.

Planned: versions from commit messages (semantic-release or similar). CI is only `.gitlab-ci.yml`: nothing runs on GitHub.
