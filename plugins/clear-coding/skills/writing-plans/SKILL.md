---
name: writing-plans
description: Use when an approved spec needs a plan, when clear-coding:writing-specs hands off after approval, or when the user asks to plan approved work. Gives a checked plan of small tasks, each with files, tests and a verify command, grouped into parallel waves.
---
# Writing plans

Turn an approved spec into a plan file of small tasks that `work.py` checks and that run in parallel waves.

This skill is one step of the chain in `${CLAUDE_PLUGIN_ROOT}/reference/workflow.md`. A wave is a group of tasks that can run at the same time because they share no files and do not depend on each other.

## When to use

- Use when: a spec is approved and has no plan yet. `clear-coding:writing-specs` opens this skill right after approval.
- Use when: the user asks you to plan work whose spec is approved.
- Do not use when: there is no spec (use `clear-coding:brainstorming`), or it is not approved (use `clear-coding:writing-specs`).
- Do not use when: the plan exists and the user wants it run. Use `clear-coding:subagent-driven-development` (no subagent tool: `clear-coding:executing-plans`).

## Steps

1. Read the whole spec file. Write down every requirement number (R1, R2, ...) and every file its Design section names. Done when: you can list all R-numbers.
   - Step 3 checks that the spec is approved; if it says the spec is not approved, stop and tell the user the spec needs approval first (`clear-coding:writing-specs`).
   - Run `grep -rl "spec: <spec path>" work/plans`. If it prints a file name, a plan exists: stop and ask (see Stop and ask). No output (exit code 1 or 2) means there is no plan yet; that is not an error.
2. Read the code the spec touches, and find how this repo runs its tests (README, `pyproject.toml`, `package.json`, `Makefile`, the tests folder). Run the existing tests once. Done when: you have seen the test output and know the exact command that runs one test file.
   - For each existing function, format or setting the spec changes: run `git grep -n "<name>"`. A caller, reader or saved state that must change with it goes on a task's `- Files:` line in step 6.
   - If the tests already fail: continue, and list the failures under "Open" in the Output.
3. Create the plan file. Done when: the script printed `Created .../work/plans/<file>.md (auto_execute: <value>)`. With `--plan-only` the value must be `false`; otherwise it comes from the `auto_execute` setting and you keep what it printed.
   - If the user said "approve, plan only", or asked for a plan without asking to run it (for example "plan only", "don't execute", "just write the plan"), run:
     `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" new-plan --spec <spec path> --plan-only`
   - Otherwise (the user said "approve", or asked to plan and run), run the same command without `--plan-only`. Never add `--plan-only` on your own: the script reads `auto_execute` from the settings (`work/settings.json`).
   - If it prints `ERROR: ... already exists`: fill that file. Do not create a second plan.
   - If it prints `ERROR: the spec is not approved`: stop and tell the user. Never approve the spec yourself.
   - If it prints any other `ERROR:` line: show it to the user and stop; do not create a plan file by hand.
4. Write the "Global constraints" section: rules every task must follow, taken from the spec (Design, Out of scope, Decisions) and the repo (test framework, style, "no new dependencies"). Done when: the section has at least one bullet, or "None.".
5. Split the work into tasks. Done when: you can say in one sentence what behaviour each task adds.
   - One task = one behaviour, its tests and the code they test, in a few files (usually one source file and one test file). If the spec asks to document a new command, option or function, that doc edit goes in the task that adds it, never in a task of its own: put the doc file on that task's `- Files:` line, even if two tasks then share a doc file and run in different waves: a repo test or check may compare docs with the code.
   - Split a task that needs more than 4 files or more than 6 steps. Do not split one behaviour across tasks.
   - Independent work must use different files, so it lands in the same wave: give each task its own test file instead of one shared test file, and give a shared edit (README, changelog, `__init__.py`, a registry) to one task only.
   - Write each task so a developer who read only that task, the Global constraints and the spec could do it: exact paths, function names, signatures and example values.
6. Fill every task with all seven fields, as in the example below. Delete every `<!-- guide: ... -->` comment as you go. Done when: every task has Status, Depends on, Files, Requirement, Tests, Steps and Verify.
   - Status: keep `todo`.
   - Depends on: numbers of tasks whose code this task needs (`1, 2`), or `none`. Do not add a dependency only because two tasks touch the same file: `work.py` already keeps those apart.
   - Files: every file the task creates or edits, comma-separated, paths from the repo root. Avoid folder paths ending in `/`: they block every task that touches that folder.
   - Requirement: the R-numbers this task delivers.
   - Tests: plan them before any code, one line each: `<test name> - proves R<n> - fails if <a realistic way the code could break> (<input> must give <exact result>)`. Each spec "Acceptance check" for the task's requirements becomes a test or the Verify command. A case that an existing test already proves gets no test line: add that test file to the Verify command instead. See the test rules below.
   - Steps: one action per step, numbered. Behaviour tasks start with writing the tests and seeing them fail.
   - Verify: `exact command` -> what passing looks like, with no test count (a review fix may add a test). Prefer a command that runs only this task's tests, so tasks running in parallel do not see each other's half-done work.
7. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" check <plan path>`. It also checks that every spec requirement is covered by a task. Done when: it prints `Plan OK: <n> task(s).` and the waves, with no `WARNING:` line (fix each one and run it again).
   - If it prints `Plan has problems`: fix each listed problem in the plan, then run check again. At most 3 runs in total. Then stop and report the problems that are left.
   - If `R<n> is not covered by any task`: add R<n> to the `- Requirement:` line of the task that delivers it, or add a task for it.
   - If two tasks that do not depend on each other are in different waves: they share a file. Move the shared edit into one of them or give each its own test file, then run check again (this counts toward the 3 runs).
8. Print the report. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" report writing-plans --plan <plan path>`. Write the lines it printed between its first and last lines (the two `==` lines) as your message to the user, never in the plan file, with every `<...>` filled in, and nothing before or after them. Copy the wave lines from the last `work.py check` output; do not retype them. Build the Coverage line from the `- Requirement:` lines. With `auto_execute: true` it is the first text of the same message that opens the next skill (step 9). Done when: the filled report is in your reply, no `<...>` is left, and its `Next:` value is the one step 9 picks.
9. Hand off, based on the `auto_execute` line in the plan header. Read it now with `grep -m1 "^auto_execute:" <plan path>`, not from memory or the settings: the header is what counts. Done when: one of these happened.
    - `auto_execute: true`: open `clear-coding:subagent-driven-development` now, without asking. If you have no subagent tool (Task or Agent): open `clear-coding:executing-plans`.
    - `auto_execute: false`: stop. Do not run `work.py next` or `work.py set`, do not start subagents and do not edit code. The Output block tells the user how to start.

### Example task

```markdown
### Task 2: Slugs drop accents
- Status: todo
- Depends on: none
- Files: textutil/slug.py, tests/test_slug.py
- Requirement: R2
- Tests:
  - test_slug_strips_accents - proves R2 - fails if accented letters are dropped ("Crème Brûlée" must give "creme-brulee")
  - test_slug_keeps_digits - proves R2 - fails if the accent filter also removes digits ("Top 10" must give "top-10")
- Steps:
  1. Add the two tests to tests/test_slug.py.
  2. Run `python3 -m unittest tests.test_slug -v` and see both new tests fail.
  3. In textutil/slug.py, make `slugify(text: str) -> str` turn accented letters into plain ASCII letters before it replaces other characters with "-".
  4. Run the same command and see all tests pass.
- Verify: `python3 -m unittest tests.test_slug -v` -> last line is `OK`
```

### Test rules

- Only tests that call the real code. A test that only checks a mock was called proves nothing.
- One test per distinct behaviour or edge case the spec names. Two tests that take the same path through the code with different values are one test. When two tests in a task call the same function, the `fails if` of each names a bug the other test would miss ("is computed wrong" and "does not work" name none). If you cannot, drop one of them, but never one that a spec Acceptance check asks for.
- No tests for framework or library behaviour (argparse parses a flag, the ORM saves a row), trivial getters, constants, or "the function exists".
- `none: <reason>` only for a task that changes no behaviour, such as docs or config. Example: `- Tests: none: README text only`.
- Bad lines, do not write these:
  - `test_slugify_exists - proves R1 - fails if slugify is missing` (every other test already fails then)
  - `test_slugify_calls_normalize - proves R2 - fails if unicodedata.normalize is not called` (tests a mock, not behaviour)

## Stop and ask

End each question message with the `Next:` line of its row, and end your turn.

- The spec is not approved, or still has open questions: say so and suggest `clear-coding:writing-specs`. Never edit or approve the spec yourself. `Next: waiting for your answer, then step 1`
- A plan for this spec already exists: ask "Update the existing plan `<path>`, or replace it?" and recommend updating it. `Next: waiting for your answer, then step 3`
- The spec is unclear, contradicts the code, or a requirement cannot be tested as written: ask one question with 2-4 options and your recommendation. A changed spec needs the user's approval again. `Next: waiting for your answer, then step 1`
- A requirement needs something the spec does not mention: a new dependency, a data migration, or changes to files outside its Design. `Next: waiting for your answer, then step 5`
- The repo has no way to run tests, and adding one needs a new dependency: ask which test tool to use. `Next: waiting for your answer, then step 2`
- `work.py check` still reports problems after 3 runs: report them and stop. `Next: waiting for your answer, then step 7`

## Hard rules

- Never write or change product code or tests in this skill. The only file you write is the plan, and it holds only its header, Global constraints and Tasks.
- When the plan says `auto_execute: false`, never start execution: no `work.py next`, no `work.py set`, no subagents, no code edits.
- Never say the plan is ready unless the last `work.py check` printed `Plan OK`.
- Every test line names a requirement and a realistic failure. No tests of mocks, framework behaviour, trivial getters or near-duplicates.
- Every claim about the code (paths, function names, the test command) comes from a file you read or a command you ran in this session.

## Output

Step 8 prints this block with `work.py report`. It never goes in the plan file. With `auto_execute: false` it is your final reply; otherwise step 9 goes on.

```
Result: <one sentence: the plan has <n> tasks and passed the check; whether it runs now>
Plan: <plan>  (<n> tasks, auto_execute: <true|false>)
Spec: <spec path>
Coverage: <one "R<n> -> Task <n>" per requirement, for example R1 -> Task 1; R2 -> Task 2>
Waves:
<the Wave lines of the last work.py check output, copied>
Check: Plan OK (work.py check, <k> run(s))
Next: <Starting clear-coding:subagent-driven-development now. | Nothing started: auto_execute is false (plan only, or auto-run is off in the settings). Say "run the plan" to start it; I will then run: python3 "${CLAUDE_PLUGIN_ROOT}/scripts/work.py" next <plan> --force>
Open: <tests that already failed in step 2, questions, or "nothing">
Notes: <one line the user must know | none>
```
