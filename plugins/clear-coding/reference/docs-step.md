# The docs step on a `docs:` line

`work.py brain` printed a line that starts with `docs:`. The skill that sent you here names one job: read the product's docs, update the docs, or record a decision. Do that job the way this project says.

1. Look for the project's docs instructions in both places:
   - Run `cat AGENTS.md CLAUDE.md` in the repo root and read every line. A docs rule is a line that tells you which file or folder to read, update or write for this job (for example a file in `docs/`, `README.md`, a changelog or a decisions folder). A command that only checks docs is not a docs rule. A file that does not exist is an answer here, not a failure: it holds no docs rule.
   - Read your list of skills. A docs skill is one whose description says it does this job for a code project or repository: reads its docs, updates its docs, or records its decisions. A skill for another of these three jobs does not count. A skill that makes document files (Word, PDF, slides, a shared editor) is not one. A skill whose name starts with `brain:` or `clear-coding:` never counts.
2. No docs rule and no docs skill: skip this job. Write nothing about it, neither in your reply nor in a file. Go on with the skill that sent you here.
3. Already done: earlier in this session you did this same job (read the docs, update the docs, or record this same decision) with that docs skill or docs rule, and you edited no code file after it. Do not do it again: use that result. Another job, or another decision, is not done yet.
4. Else do it: follow the docs rule, and open the docs skill with the Skill tool if there is one. Then go on with the skill that sent you here.
5. Files you changed here are normal changed files, not leftovers: they go in the same commit and the same review as the code. The finishing report's `Docs:` line says what was updated.
