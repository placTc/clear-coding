# brain

This repo holds two things:

1. **The shared knowledge base (KB)** in `kb/`: the system map, the glossary and global design decisions for all products.
2. **Three Claude Code plugins** that agents use while they work:
   - `brain`: read product context, update docs, write decisions, import old knowledge, check docs against code.
   - `clear-coding`: a coding workflow (idea → spec → plan → tests → code → review) written so a small, fast model can follow it.
   - `clear-coding-bar`: buttons for the `clear-coding` settings: a band above the prompt in the CLI and desktop app, and in the output of `/clear-coding-settings` everywhere (VS Code included).

Each product keeps its own docs in its own repo (`docs/`). This repo keeps only what spans products.

**What each skill does and how they connect: [SKILLS.md](SKILLS.md).**

## Layout

| Path | What it is |
|---|---|
| `kb/` | The shared KB. `kb/README.md` is the index. |
| `kb/products/` | Copies of product docs. Never edit them here; they come from the product repos. |
| `plugins/brain/` | KB plugin: skills, `scripts/brain.py`, templates, `reference/conventions.md` (all KB rules). |
| `plugins/clear-coding/` | Coding plugin: skills, `core.md` (always-on rules), `scripts/work.py`, spec and plan templates. |
| `plugins/clear-coding/reference/workflow.md` | How the coding skills hand work to each other. |
| `plugins/clear-coding/reference/target-model.md` | The only model-specific file: which model we target and its known failure modes. |
| `plugins/clear-coding-bar/` | Control bar plugin for the `clear-coding` settings: `hooks/register.tsx` and its tests. |
| `ci/brain.gitlab-ci.yml` | CI jobs for product repos: doc lint on merge requests, scheduled drift check. |
| `evals/` | One test scenario per skill, run with `eval_run.py`. |
| `tests/` | Unit tests for the scripts. |
| `brain.toml` | KB settings for this repo. |

## Set up a product repo

1. Add the plugins. Commit this as `.claude/settings.json` in the product repo, so everyone gets them:

   ```json
   {
     "extraKnownMarketplaces": {
       "brain": { "source": { "source": "git", "url": "https://gitlab.example.com/your-group/brain.git" } }
     },
     "enabledPlugins": { "brain@brain": true, "clear-coding@brain": true, "clear-coding-bar@brain": true }
   }
   ```

   Or from the command line, inside the product repo:

   ```sh
   claude plugin marketplace add https://gitlab.example.com/your-group/brain.git --scope project
   claude plugin install brain@brain --scope project
   claude plugin install clear-coding@brain --scope project
   claude plugin install clear-coding-bar@brain --scope project
   ```

   The workflow settings (spec review mode and rounds, run the plan after approval) live in `work/settings.json` at the git root; see [SKILLS.md](SKILLS.md#settings).

2. Copy `plugins/brain/templates/brain.toml` to the product repo's root. Set `product` and `kb_dir` (the path to your local checkout of this repo's `kb/` folder). Check it with `python3 <brain>/plugins/brain/scripts/brain.py where`.
3. Add the text of `plugins/brain/templates/product-AGENTS.md` to the product repo's `AGENTS.md` (create it if needed). If the repo uses `CLAUDE.md`, put `@AGENTS.md` in it.
4. Create the first docs: open Claude Code in the product repo and ask it to import what exists ("onboard this repo into the KB"). The `brain:onboard` skill stages everything in `docs/_import/` and asks you before it writes docs.
5. Add the CI jobs (next section).

## CI

Include the KB jobs from the product repo's `.gitlab-ci.yml`:

```yaml
include:
  - project: "your-group/brain"
    ref: main
    file: "/ci/brain.gitlab-ci.yml"
```

- `brain-lint` runs on merge requests that change `docs/` or `brain.toml`. It uses no model.
- `brain-drift-check` runs only in a pipeline schedule that sets `KB_DRIFT_CHECK=true`. It asks a model to compare each changed doc with the code. Green = no drift, orange warning (exit 3) = drift found (see the "KB drift report" artifact), red = the check itself failed.
- Setup details (schedule, API key, job token, other model providers) are in the comments at the top of `ci/brain.gitlab-ci.yml`.

This repo's own `.gitlab-ci.yml` runs the KB lint and the unit tests.

To test the pipelines on a throwaway local GitLab (needs Docker with compose), commit your changes and run:

```sh
python3 ci/local-gitlab/run_test.py up     # GitLab + Docker runner on http://localhost:8929
python3 ci/local-gitlab/run_test.py test   # pushes HEAD and runs every pipeline case
python3 ci/local-gitlab/run_test.py down   # deletes it all
```

The drift cases use `ci/local-gitlab/stub_agent.py` instead of a model, so no API key is needed.

## Use a different model

The skills do not name a model. To run Claude Code with another provider that has an Anthropic-compatible API, set the environment variables listed in `plugins/clear-coding/reference/target-model.md`. When you switch models, run the evals on the new model first (see below) and update that file.

## Work on this repo

- Rules for agents and people: `AGENTS.md`.
- Change a skill: follow `plugins/clear-coding/skills/writing-skills/SKILL.md`.
- Lint all skills: `python3 plugins/clear-coding/scripts/skill_lint.py`
- Unit tests: `python3 -m unittest discover -s tests -v`
- Lint the KB: `python3 plugins/brain/scripts/brain.py index && python3 plugins/brain/scripts/brain.py lint`
- Run one skill's eval against a model:

  ```sh
  python3 plugins/clear-coding/scripts/eval_run.py evals/clear-coding/test-driven-development.md --model <model> --out /tmp/eval-tdd
  ```

  It builds a sandbox, runs the scenario headlessly and saves `summary.json`, `transcript.jsonl` and `diff.txt`. Then check each "Pass criteria" line in the eval against those files. `clear-coding:diagnosing-skills` explains how to find why a skill was not followed. Results vary between runs: judge a model on at least 3 runs.
