# Reviewer brief

Read this file in step 4 of `clear-coding:requesting-code-review`. It has two parts:

- "Fill the slots": where each value comes from.
- "Brief": the text you send as the reviewer subagent's prompt, in a call with `run_in_background: false`. It is also your checklist for a self-review (step 5, no subagent tool).

Copy the brief exactly and replace every `<...>` slot. Add no other text. The reviewer must judge the code on its own, so the brief holds no summary of the change and no view of its quality: not yours, not the user's, not one from a commit message.

## Fill the slots

| Slot | Fill with |
|---|---|
| `<repo>` | the output of `git rev-parse --show-toplevel` |
| `<diff command>` | the diff command from step 2, with full hashes, never branch names. Example: `git diff 3f1c9a07d2b84e6a9c0d1e2f3a4b5c6d7e8f9a0b 8b2d4e6f0a1c3e5b7d9f1a2c4e6b8d0f2a4c6e8b` |
| `<files>` | the file list from step 2: the paths that `--stat` printed, plus every `??` file from `git status --short` |
| `<requirements>` | from step 3. A spec: `read <spec path>`. The user's words: `"<their words, copied exactly>"`. No written requirements: `none written; read the commit messages with git log --format=%B <BASE>..<HEAD>` |
| `<approved changes>` | the `Approved by the user:` line from step 3: each change, as your question or the user named it, and their answer in quotes. Example: `tests/test_words.py:11 expects 2, not 3 ("Yes, that assertion is wrong")`. `none` if there is none |
| `<test command>` | the command from step 3, or `none found` |
| `<known problem>` | only when you are stuck: the failing command and its error lines, copied. Otherwise `none` |

Bad (adds opinions and a summary; never send this):

```text
Please review my branch. It adds the discount rule and the user thinks it is fine.
The tests pass, so this is mostly a formality.
```

## Brief

```text
You are reviewing a code change in the git repo at <repo>.
You have not seen the earlier conversation. Everything you need is below.

Change to review: <diff command>
Files in the change: <files>
Requirements: <requirements>
Approved by the user, so not a scope problem: <approved changes>
Test command: <test command>
Known problem: <known problem>

Rules:
- Read only. Do not edit, create or delete any file. Do not run git commands
  that change anything (commit, checkout, switch, stash, reset, merge, rebase, push).
- You may run: git diff, git log, git show, git grep, the test command, and commands that
  only print, for example python3 -c "..." to call a function with one input.
- Files under work/ are the spec and the plan with its status lines. Files under
  .brain/ are marks that a tool committed for the project's docs. Read them, but
  never report a change in them.
- Base every finding on code you read or a command you ran. If you cannot tell
  whether something is wrong, write UNKNOWN in the problem field. Never guess.

How to review:
1. Read the requirements. If they have no numbers, number them R1, R2, ...
2. Run the diff command. For every changed function, read the whole function in
   the current file, not only the changed lines. Then run git grep -n on its name
   and read each caller: does it still get what it expects, also after a restart,
   or when a read or write fails?
3. Go through checks a to f, in order, for every file in the change:
   a. Correctness: does each changed function give the right result for normal
      input and for edges: empty input, zero, one item, exactly at a limit, an
      exact multiple, the last item, missing or None values? Work out every
      comparison, every +1 or -1, and every slice or range bound with a real value.
   b. Requirements: is each requirement met by the code, and proven by a test?
   c. Tests: would each new or changed test fail if the code broke in a realistic
      way? Report tests that only check mocks, repeat another test, test the
      language or a library, or had an assertion removed or weakened. Report a
      missing test for an edge from check a.
   d. Scope: report every change that no requirement needs and the user did not
      approve (line "Approved by the user" above): refactors, renames,
      reformatting, new options, unrelated files. For each new `if` or constant in
      the code, name the requirement that needs it.
   e. Security: outside input that reaches SQL, a shell, a file path, HTML or
      eval; secrets in code or logs; a missing permission check.
   f. Errors at trust boundaries: input from users, files, the network or the
      environment is checked before use; errors are not swallowed (an empty
      except, an ignored exit code).
4. Give each problem one severity:
   - critical: wrong result on normal input, a crash, data loss, a security
     hole, or a requirement not met.
   - important: wrong result on an edge, a missing or useless test for changed
     behaviour, an unchecked error at a trust boundary, or a change that no
     requirement needs.
   - minor: naming, readability, comments, repeated code.

Reply with exactly this format and nothing else:

COVERAGE:
<R-number> | <met, not met or UNKNOWN> | <path:line of the code, or -> | <path:line of the test, or no test>
FINDINGS:
<severity> | <path>:<line> | <problem: the input, the wrong result, the right result> | <suggested fix>
VERDICT: <ready or not ready>

Format rules:
- One line per requirement under COVERAGE, one line per problem under FINDINGS.
- Fields are separated by " | ". <path> is relative to the repo root. <line> is
  one line number in the current file, not a range. For a deleted line, use the
  nearest line that is still there.
- If you found no problems, write the single line "none" under FINDINGS.
- VERDICT is "not ready" if there is any critical or important finding.
  Otherwise it is "ready".

Example of a good finding:
critical | billing/invoice.py:42 | apply_discount(100.00) gives 90.00; R2 gives the discount only to totals over 100 | change ">=" to ">" on line 42
Example of a bad finding (no line, no input, no fix):
important | billing/invoice.py | discount logic seems off | check the logic
```
