# Skills

A skill is a markdown file of numbered steps that the agent follows for one kind of task. You don't need to call them yourself. `plugins/clear-coding/core.md` is loaded into every session and points the agent to the right skill. You can also ask for one by name: "use `clear-coding:brainstorming`".

Every skill has the same parts:

| Part | What it does |
|---|---|
| When to use | Situations where the skill applies, and where it doesn't. |
| Steps | Numbered actions, each ending in a "Done when" check. |
| Stop and ask | Situations where the agent must stop and ask you. |
| Hard rules | What it must never do in this skill. |
| Output | The exact shape of its final reply. `work.py report <skill>` prints it with what a script knows already filled in. |

## Building a feature

```
you ask for a feature
  → brainstorming        asks you a few questions, one at a time, each with a recommendation
  → writing-specs        writes work/specs/<date>-<name>.md right away, without asking first;
                         reviewer agents check it for consistency and clarity (see Settings);
                         then it asks you to approve it
  → you reply            "approve"                 → plan, then build (only the plan if auto-run is off)
                         "approve, plan only"      → plan, then stop
                         a change                  → the spec is changed, reviewed once more and shown again
  → writing-plans        small tasks, each with files, a test list and a verify command
  → subagent-driven-development   on main, first moves to a new branch named after the plan;
                                  runs independent tasks in parallel, checks and reviews each one,
                                  commits each task
  → verification-before-completion → requesting-code-review → finishing-a-development-branch
```

You are asked three things: the brainstorming questions, the spec approval and the finishing menu (merge, push and open a merge request, keep, discard). Everything else hands off automatically. Small changes (one source file plus its tests, a request that names what triggers the change and what it does, no API or data change) skip straight to `clear-coding:test-driven-development`. The full rules are in `plugins/clear-coding/reference/workflow.md`.

### Settings

Each repo keeps them in `work/settings.json`. A missing file or key means the default.

| Setting (key) | Values | Default | What it does |
|---|---|---|---|
| spec review (`spec_review`) | `parallel`, `sequential`, `off` | `parallel` | Two reviewers at once, one after the other, or no review of the spec draft. |
| review rounds (`spec_review_rounds`) | `1`, `2`, `3` | `2` | The most review rounds. A round that applies no fix ends the review. |
| auto-run (`auto_execute`) | `true`, `false` | `true` | Whether "approve" builds the plan once it is written. |

Change them in the control bar above the prompt (CLI and desktop app, plugin `clear-coding-bar`), with `/clear-coding-settings` (with no argument it shows the same buttons on every surface, VS Code included; or `spec-review parallel|sequential|off`, `rounds 1|2|3`, `auto-run on|off`), or with `work.py settings set <key> <value>` from the clear-coding plugin's `scripts/` folder.

## Coding skills (`clear-coding`)

| Skill | Use it when | You get |
|---|---|---|
| **Plan the work** | | |
| `clear-coding:brainstorming` | you want a new feature or a behaviour change, or an idea is still vague | clear goal, numbered requirements and recorded decisions; then a spec is written |
| `clear-coding:making-decisions` | there is a choice to make (design, library, whether to build it at all) | a three-line decision, or an options table with one recommendation when the choice is hard to undo |
| `clear-coding:writing-specs` | requirements are agreed | a short, testable spec file, checked by reviewer agents, and one approval question; it says so when the spec is not in Brain or was not published |
| `clear-coding:explaining-clearly` | something needs explaining, or text is written for people | the answer first, plain words, one example |
| `clear-coding:writing-plans` | a spec is approved | a plan of small tasks with test lists, grouped into parallel waves and checked by `work.py` |
| **Build** | | |
| `clear-coding:subagent-driven-development` | a plan is ready and subagents are available | each wave run in parallel; every task verified and reviewed before it counts as done |
| `clear-coding:executing-plans` | a plan must run without subagents | the same tasks done one by one in this session |
| `clear-coding:dispatching-parallel-agents` | there are two or more failing tests, bugs or unrelated problems | one subagent per problem, every result re-checked |
| `clear-coding:test-driven-development` | code with behaviour is written or changed | the test list planned first, each test seen failing, no bloat tests |
| `clear-coding:systematic-debugging` | something fails or behaves wrongly | the root cause with evidence, one fix where it starts, a test proving it |
| `clear-coding:using-git-worktrees` | work needs its own folder and branch | a ready worktree and a record of tests that already fail there |
| **Finish** | | |
| `clear-coding:verification-before-completion` | the agent is about to say "done", "fixed" or "passes" | a report built from fresh command output and `git status`, failures first, with one line on what the change does |
| `clear-coding:requesting-code-review` | a branch or task is finished | an independent review against the spec and what you approved since: `severity \| path:line \| problem \| fix` |
| `clear-coding:receiving-code-review` | review comments come in | a verdict with evidence per comment; no agreeing just to be polite |
| `clear-coding:finishing-a-development-branch` | the branch is ready, or its work is no longer wanted | proof that the tests pass, then four choices: merge, push and open a merge request, keep, discard |
| **Skills themselves** | | |
| `clear-coding:using-skills` | starting any task | which skill to open, in what order, and which rule wins on a conflict |
| `clear-coding:writing-skills` | writing or changing a skill or any text a model follows | the style rules, plus an eval written first |
| `clear-coding:diagnosing-skills` | a model didn't follow a skill, or before switching models | a step-by-step verdict from the transcript and the smallest fix |

## What the scripts decide

Small models get dates, numbering and checks wrong, so scripts do that work and the skills call them.

| Script | Decides |
|---|---|
| `plugins/clear-coding/scripts/work.py` | spec and plan files, the workflow settings, whether Brain is on, off or unavailable (`work.py brain`), whether a spec can be approved and the approval message the user then sees (`check-spec`), the finishing menu with what each option does here (`menu`), whether a plan is complete, which tasks run in parallel, the report skeleton that ends a skill (`report <skill>`) |
| `plugins/clear-coding/hooks/gate.py` | when spec approval needs a person's confirmation, that `cat -n` runs on one file at a time, that finishing keeps every branch until the user types `discard`, what context a subagent gets, whether the final reply fills in the report skeleton, whether the finishing menu is shown as printed, whether a turn or a subagent ended without a real reply, whether a report names a command that never ran, when a finished plan must go on to the finishing menu (never after a question) |
| `plugins/clear-coding/scripts/skill_lint.py` | whether every skill follows the shape above, says how a user's answer resumes the run, and is listed in this file |
| `plugins/clear-coding/scripts/eval_run.py` | runs one skill's test scenario against a model, saves the evidence, records whether each reply fills in its report skeleton, and lists turns with an empty reply |

## Changing a skill

1. Follow `clear-coding:writing-skills`.
2. Update the skill's row in this file.
3. Run `python3 plugins/clear-coding/scripts/skill_lint.py`.
4. Run its eval from `testing/evals/clear-coding/` (see `.claude/skills/testing/SKILL.md`).

Notes about a model go only in `plugins/clear-coding/reference/target-model.md`. Skills stay model-neutral, so the model can be swapped.

## Your own docs, without Brain

The docs steps also work with another docs plugin, a skill in `.claude/skills/`, or a rule in `AGENTS.md` or `CLAUDE.md`, for example:

```
## Docs
When a change alters behaviour, update `docs/behaviour.md` in the same branch.
```

The changed docs are committed and reviewed with the code, and the finishing report's `Docs:` line names them. See [README.md](README.md#your-own-docs).

## With Brain (optional)

Skip this if you do not use Brain.

Some steps use Brain, a separate plugin that keeps a team's docs: `brain:*` skills and Brain's commands. Before each one the skill runs `work.py brain`. On `brain: on` (the Brain plugin is loaded and the repo is a Brain product) the step runs; on a `docs:` line (Brain is off) it follows your own docs instructions, or is skipped without a word; on `brain: unavailable` the skill shows Brain's reason and fix once, skips the step and goes on. With Brain on, `writing-specs` writes the spec as a Brain feature in `.brain/kb` instead of `work/specs/`, and Brain's `accept` approves it. See [README.md](README.md#brain-optional).
