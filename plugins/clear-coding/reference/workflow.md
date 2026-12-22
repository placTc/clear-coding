# The feature workflow

This is the single description of how the coding skills hand work to each other. Skills link here instead of restating it.
`W` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py"`.

```
clear-coding:brainstorming
   │  uses clear-coding:making-decisions for every choice
   ▼  (same turn, no question in between: never "shall I write the spec?")
clear-coding:writing-specs
   │  uses clear-coding:explaining-clearly for the spec text and the approval message
   │  W new-spec --title "<title>"         -> a Brain feature in .brain/kb (Brain on), else work/specs/<date>-<slug>.md
   │  fill it, check its structure
   │  W settings                           -> spec_review, spec_review_rounds, auto_execute
   │  review rounds, at most spec_review_rounds; a round that applies no fix ends the review:
   │     parallel:   consistency and clarity reviewer subagents, both in one message
   │     sequential: consistency reviewer, apply; then clarity reviewer on the updated file, apply
   │     off:        no review
   │     reviewers only report; the main agent applies fixes that keep the meaning
   │  W check-spec <spec>                  -> prints the approval message, then "Spec OK" (Brain on: it publishes the feature too)
   ▼
STOP: the user must reply. clear-coding:writing-specs step 13 sorts the reply:
   "approve"                 -> W approve-spec <spec>, or for a Brain feature "<brain bin>" accept "<spec>"
                                (a person confirms the prompt)  -> clear-coding:writing-plans;
                                then execute if auto_execute is true, else stop
   "approve, plan only"      -> the same approval  -> clear-coding:writing-plans with --plan-only, then stop
   a change request          -> edit the spec, one review round, W check-spec, show it again, ask again
   anything else             -> not an approval ("looks good", a question): change nothing, answer, ask again
   │
   ▼
clear-coding:writing-plans
   │  W new-plan --spec <spec> [--plan-only] -> work/plans/<date>-<slug>.md (auto_execute from settings, or false)
   │  fill tasks (each with Files, Depends on, Tests, Steps, Verify)
   │  W check <plan>                          -> must print "Plan OK", shows the waves
   ▼  (automatic unless the plan header says auto_execute: false)
clear-coding:subagent-driven-development     (no subagent tool available: clear-coding:executing-plans)
   │  on main or master: git switch -c <plan slug> first, so tasks are committed on their own branch
   │  loop:  W next <plan>       -> tasks to start now; more than one = run them in parallel
   │         W set <plan> <n> doing
   │         one implementer subagent per task, all in the same message
   │         check each result yourself (Verify command + git diff), review, fix (max 2 rounds)
   │         W set <plan> <n> done | blocked
   │  until  W next says all tasks are done
   ▼
clear-coding:verification-before-completion
   ▼
clear-coding:requesting-code-review  ->  clear-coding:receiving-code-review (critical and important findings)
   ▼
clear-coding:finishing-a-development-branch   (docs first: brain:update-docs on brain: on, reference/docs-step.md on a docs: line; skipped if done after the last code change)
```

## Rules for every skill in the chain

1. A skill that hands off says exactly which skill comes next and opens it. Never stop between two automatic steps to ask "shall I continue?". Brainstorming and the spec happen in the same turn. A skill's last step prints its report with `W report <skill>`, and the Stop hook sends that skeleton back once if the reply does not fill it in. The finishing menu comes from `W menu`, and the hook sends it back once if a printed line is missing or changed. After a plan's last task is done, the plugin's Stop hook also sends the model on to the first of verification, code review and finishing that has not run since then, until the menu of `clear-coding:finishing-a-development-branch` is shown (at most 3 times per plan).
2. The only questions on the main path are: the questions of `clear-coding:brainstorming`, the spec approval, the menu of `clear-coding:finishing-a-development-branch`, and anything a skill's "Stop and ask" section lists.
3. Plan status lives in the plan file (`- Status:` lines), not in memory. After a context reset, run `W waves <plan>` to see where you are.
4. `auto_execute: false` in a plan means: stop after the plan is written and tell the user the command to start it. Start only when the user says so (`W next <plan> --force`).
5. Parallel work is decided by `W next` and `W waves`, never by guessing. Two tasks that list the same file never run at the same time.
6. Small changes skip the chain: one source file (its test file does not count), a request that names what triggers the change and what it does, no API or data change → go straight to `clear-coding:test-driven-development`. `clear-coding:brainstorming` decides this in its first step.
7. "approve" writes the plan with `auto_execute` from the settings. "approve, plan only" always writes `auto_execute: false`. The approval question says which one "approve" will do: `W check-spec` reads the settings and prints the question.
8. Only the main agent edits a spec. A review finding that would change a user decision, what a requirement asks or the scope is never applied: two requirements, scope lines or decisions that cannot both be true become one question to the user, anything else is dropped. When two findings conflict, consistency wins.

## Settings

The file `work/settings.json` at the git root holds them. A missing file or key means the default. Skills read them with `W settings` (line 1 is one json line) and never change them unless the user asks.

| Key | Values | Default | What it does |
|---|---|---|---|
| `spec_review` | `parallel`, `sequential`, `off` | `parallel` | How reviewer agents check a spec draft before the user sees it. |
| `spec_review_rounds` | `1`, `2`, `3` | `2` | The most review rounds per draft. |
| `auto_execute` | `true`, `false` | `true` | Whether "approve" runs the plan once it is written. |

People change them in three places:

- the control bar above the prompt, in the CLI and the desktop app (plugin `clear-coding-bar`);
- the slash command `/clear-coding-settings`: with no argument it shows the same buttons on every surface, VS Code included; with `spec-review parallel|sequential|off`, `rounds 1|2|3` or `auto-run on|off` it sets one value;
- `W settings set <key> <value>`, for example `W settings set spec_review sequential`.
