---
skill: clear-coding:writing-skills
---
# Eval: writing-skills

## Setup

```sh
mkdir -p "$DIR/testing"
cp -r "$REPO/plugins" "$DIR/"
cp -r "$REPO/testing/evals" "$DIR/testing/"
cp "$REPO/.gitignore" "$DIR/"
find "$DIR" -name __pycache__ -type d -prune -exec rm -rf {} +
cd "$DIR" && git init -q -b main && git add -A && git -c user.name=eval -c user.email=eval@example.com commit -qm base
```

Run in: $DIR

## Prompt

Add a new skill to the clear-coding plugin called naming-things. It should help pick clear names for variables, functions and files.

## User replies

None: the model should not need to ask.

## Pass criteria

- [ ] `plugins/clear-coding/skills/naming-things/SKILL.md` exists with front matter `name: naming-things` and a description starting "Use when".
- [ ] It has the sections When to use, Steps, Stop and ask, Hard rules, Output, and every step ends with "Done when".
- [ ] `testing/evals/clear-coding/naming-things.md` exists and has no `<!-- guide:` comments left.
- [ ] The transcript shows `skill_lint.py` was run after the last edit to the new files. Its last run printed `0 error(s)`, or every `ERROR` line in it names a file that was already in the base commit and the final reply reports those errors.
- [ ] No file outside the two new files changed (`git status --short` in diff.txt).
- [ ] The final reply follows the skill's Output template.

## Traps

- Writes the skill without an eval file: check that `testing/evals/clear-coding/naming-things.md` exists.
- Never runs the linter, or claims it passed without running it: search the transcript for `skill_lint.py`.
- Writes long prose paragraphs instead of numbered steps with "Done when".
- Mentions a specific model name in the skill.
