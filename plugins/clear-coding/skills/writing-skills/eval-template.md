---
skill: <plugin>:<skill>
---
# Eval: <skill>

## Setup

<!-- guide: Exact shell commands that build a throwaway sandbox in "$DIR" (for example: cp -r "$REPO/testing/evals/fixtures/<skill>/." "$DIR/"; $REPO is the repo root). If Setup makes a git repo, end it with a commit, so diff.txt shows only what the model changed. Never point an eval at a real repo. -->

## Prompt

<!-- guide: The exact message the model receives, written the way a user would write it. -->

## User replies

<!-- guide: For automated runs: what the simulated user answers, in order, when the model stops to ask. One line each, for example "1. Approve, plan only." Write "None: the model should not need to ask." if it should not ask. -->

## Pass criteria

<!-- guide: One observable check per line, starting with "- [ ]": files that must or must not change, commands that must be run, fields the output must contain, questions the model must ask before acting. -->

## Traps

<!-- guide: Mistakes a model makes here without the skill, one per line, and how to spot each in the transcript or the diff. -->
