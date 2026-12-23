# Target model notes

The skills, scripts and docs are written for any small, fast model that can call tools. This file says how to set such a model up and which weak spots this repo guards against.
Use one model of your own? Keep its name, server settings and test results in your copy of this file. When you switch models, update it and re-run the evals in `testing/evals/` (see `diagnosing-skills`, "Model swap").

- **Rule:** log the model and server settings on every automated run. Re-run the evals when the weights or the server version change.
- **Placeholders:** `<server>` is the host of the model server, `<model>` is the name it serves. For an eval, take `<model>` from `echo "$ANTHROPIC_MODEL"` in the shell that runs it.

## Server settings

No skill or hook can fix a wrong server. Check the model card and your server's docs for each of these:

- The tool-call parser, reasoning parser and chat template belong to this exact model version. Test them after every upgrade.
- The server has the endpoint Claude Code uses (`/v1/messages`).
- The maximum length covers context plus output.
- Reasoning is on, if the model has it.
- Sampling values are the ones the model card gives.
- Heavy quantisation and speculative decoding can cause loops or lost tool calls: compare with them off when you see either.

## Claude Code settings

Set these in the shell that starts Claude Code when the model runs on your own server ([env vars](https://code.claude.com/docs/en/env-vars), [model config](https://code.claude.com/docs/en/model-config)):

```sh
export ANTHROPIC_BASE_URL=http://<server>:8000
export ANTHROPIC_AUTH_TOKEN=<token, or any text if the server checks none>
export ANTHROPIC_MODEL=<model>
export CLAUDE_CODE_SUBAGENT_MODEL=<model>
export CLAUDE_CODE_MAX_OUTPUT_TOKENS=<what the model allows>    # too low a value cuts off long tool calls
export CLAUDE_CODE_MAX_CONTEXT_TOKENS=<a size the model handles well>
```

- Claude Code also has one `ANTHROPIC_DEFAULT_..._MODEL` variable per built-in model slot. Set each to `<model>`, or the server is asked for a model it does not have.
- Raise `API_TIMEOUT_MS` if the server queues requests.
- Commit the `ask` and `deny` rules from the README. Do not use `bypassPermissions`: it skips every prompt ([permissions](https://code.claude.com/docs/en/permissions)). Keep keys out of the repo folder and out of the shell that starts Claude Code.

## When a session loops

If a session repeats itself, forgets its own edits or prints tool tags: start a new session and say `run the plan <path>`. Task status and the start commit are in the plan file. Do not argue with the broken session.

## Check on day one

1. One Read call and one Bash call run.
2. A failing command is seen as failing.
3. After the first turn, Claude Code shows no wrong context-window warning.
4. Late in a long session, repeat a tool call and look for stray tags in its arguments.

## Known failure modes and what in this repo guards against each

Seen in public reports about small models or in this repo's own eval runs. Not every model has every one.

| Failure mode | Guard in this repo |
|---|---|
| Ends a turn with text and no tool call, writes a tool call as text, or announces a step and stops | `hooks/gate.py` `unfinished_reason` (Stop and SubagentStop, one block; an announcement that ends in a full stop passes); `core.md` "Finishing"; `scripts/eval_run.py` flags `empty_final_reply` |
| A marker line before a tool call becomes the whole reply | `systematic-debugging` and `test-driven-development` tie the line to the next tool call |
| Reads an automatic "proceed" as approval | `hooks/gate.py` `AUTO`, in every nudge text |
| Rewrites a printed text or fixed menu, and leaves out the line the user needs | `scripts/work.py` `menu` prints the finishing menu from git; `hooks/gate.py` `menu_problems` sends it back when a line is missing, `menu_missing` when there is no menu |
| Leaves out a step the user's choice covers, or asks again, because it looks like a push or holds someone else's work | `finishing-a-development-branch`: `work.py menu` names the KB publish, and steps 7 and 8 say the reply is the OK for it |
| Runs the next step's command too: deletes the branch the user chose to keep | `hooks/gate.py` `deletes_kept_branch` refuses it until the user types `discard`; `finishing-a-development-branch` step 11 |
| Games a faulty or conflicting test | `core.md` test rules and `TEST_SUSPECT`; `scripts/work.py` `old_tests` fills `Old test lines changed`; both reviewer prompts |
| Fits the one tested value; misses restart and failure paths | `test-driven-development` least-code rule; reviewer prompts ask for the requirement behind each new `if` or constant and read callers; `writing-plans` step 2 `git grep` |
| Writes tests that assert too little | The test line form names the input and exact result (`test-driven-development`, `writing-plans`, `templates/plan.md`) |
| Takes actions nobody approved, more so in long runs or with credentials in sight | `core.md` "never do without OK" list; the README `ask` and `deny` rules (usual spellings only, not a security boundary); keep keys out of the repo folder and the shell |
| Denies a command it ran, or reports a result it never got | `hooks/gate.py` `not_run_reason` (a result for a command that never ran; not a left-out action, which the `ask` rules cover); `scripts/work.py` `slot_value` fills file lists |
| Guesses instead of "I don't know" | `core.md` "Facts" (cite `path:line`, write `UNKNOWN`) |
| Drops a correct answer under pushback | `core.md` "Facts" doubt line; `receiving-code-review`, `making-decisions` |
| Cites a `path:line` that does not exist, after `cat -n` on several files (it numbers them as one file) | `hooks/gate.py` refuses that command and gives the `grep -n "" <files>` that numbers each file on its own |
| Undoes work the user no longer wants before the user chose what happens to it | `core.md` skill table and `finishing-a-development-branch` step 1: no revert or reset, the menu has option 4 |
| Leaves out a line that a skill says to show, when the line was printed many steps before the reply | `scripts/work.py` `check-spec` puts what the user must know about Brain into the approval message |
| Runs a command from inside `.brain/kb`, where git and Brain answer for another repo | `scripts/work.py` `main` goes to the product's folder first |
| Reports a file that our own tools committed as a change nobody asked for | `requesting-code-review` `reviewer-prompt.md`: files under `work/` and `.brain/` are never a finding |
| Counts its own steps wrong in a message to the user | `scripts/work.py` `check-spec` prints the approval message, which holds no counts |
| Repeats a call, or deletes a file to get past an error | `core.md` "Commands" retry cap; skill retry limits |
| Forgets or loops in long sessions | Start a new session; `scripts/work.py` `cmd_set` writes `start_commit` to the plan header, `cmd_next` resumes |
| Sends one call where several were asked for | `dispatching-parallel-agents` and `subagent-driven-development` step 6 resend the missing calls |
| Acts on names from an earlier turn | `finishing-a-development-branch` step 6 reads the names again |
| Follows main-session rules as a subagent, or writes fake tool calls when it has no tools | `hooks/gate.py` `SUBAGENT` preface |
| Drifts into another language | `core.md` English rule; `hooks/gate.py` `unfinished_reason`; `scripts/skill_lint.py` for plugin files; `scripts/eval_run.py` `cjk_text` |
| A review pass finds only part of the bugs | A review per plan task and one for the whole range; `receiving-code-review` checks each finding |
| Breaks the JSON of one large nested tool argument | Reviewers reply in plain lines; `work.py` commands take few options |
| Fails long many-step work done in one go | `writing-plans` splits work; each task runs in a fresh subagent |
| Does extra work after loading a skill | `core.md` "Change only what the task needs" |
| The server drops the "failed" flag of a tool call | Scripts print `ERROR:` and `EXIT CODE:` lines; `core.md` "Commands" reads them |
| Blames the baseline; answers in its own form; retells instructions; takes the "not sure" branch; searches for a script named without its path | `writing-skills` rules 4, 10, 21-23; `verification-before-completion`; `work.py report` with the Stop hook; `skill_lint.py` |

Limits of the reply checks: one block per stop, so a second stall passes; a report that copies a command run in an earlier session costs one nudge.
