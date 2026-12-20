# Agent rules for this repo

This repo is the shared knowledge base **and** the home of the Claude Code plugins in `plugins/`,
published through `.claude-plugin/marketplace.json`. Read `README.md` for the layout.

## Editing the KB (`kb/`)

- Follow `plugins/brain/reference/conventions.md`. Use the `brain` skills; they call `plugins/brain/scripts/brain.py`.
- After any change in `kb/`: `python3 plugins/brain/scripts/brain.py index && python3 plugins/brain/scripts/brain.py lint`. Fix every ERROR.
- Never edit `kb/products/`: it is copied from product repos.

## Editing skills (`plugins/*/skills/`)

- Follow `plugins/clear-coding/skills/writing-skills/SKILL.md`. The target model is a small, fast model; every rule there exists because such models fail without it.
- Skills describe *how to work*. Product facts belong in docs, never in skills.
- Anything a script can decide (dates, numbering, validation, exit codes) goes in `brain.py`, not in skill prose.
- `plugins/clear-coding/core.md` is injected into every session: keep it under 6,000 characters.

## Editing `brain.py`

- Standard library only, Python 3.11+. Error messages say what is wrong **and** the exact fix.
- Run `python3 -m unittest discover -s tests -v` before you say a change works.
