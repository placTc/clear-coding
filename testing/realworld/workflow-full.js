export const meta = {
  name: 'realworld-full',
  description: 'Full sqlite-utils real-world trial: round 1 on every feature, cross-run diagnosis, one fixer, round 2 on the failed features plus 2 passed ones as regression checks',
  phases: [
    { title: 'Round 1', detail: 'every feature, drive + grade each (workflow-round.js)' },
    { title: 'Diagnose', detail: 'patterns across all runs' },
    { title: 'Fix', detail: 'single fixer: skill text, scripts, hooks' },
    { title: 'Round 2', detail: 'failed features + 2 passed as regression (workflow-round.js)' },
  ],
}

// args (see testing/realworld/README.md):
//   repo   absolute path of the clear-coding checkout under test. The Fix phase edits it (no commit),
//          so nothing else may edit or run evals from it while this runs.
//   runs   absolute path of the folder that receives the run folders
//   model  model under test
const A = args || {}
for (const k of ['repo', 'runs']) {
  if (!A[k] || !A[k].startsWith('/')) throw new Error(`args.${k} must be an absolute path. Pass {repo: '<clear-coding checkout>', runs: '<run folder>'}; see testing/realworld/README.md.`)
}
if (!A.model) throw new Error('args.model is missing: the model under test.')
const REPO = A.repo
const CC = REPO + '/plugins/clear-coding'
const ROUND = { scriptPath: REPO + '/testing/realworld/workflow-round.js' }
const CTX = `Repo ${REPO} holds the clear-coding Claude Code plugins (brainstorming -> writing-specs with reviewer subagents -> user approval -> writing-plans -> subagent-driven-development -> verification -> code review -> finishing menu). They are written for a SMALL, FAST model; ${A.model} is under test. We test them on a real project: sqlite-utils 4.4, one feature per run, driven by a simulated user and graded (testing/realworld/README.md).`

phase('Round 1')
const r1 = await workflow(ROUND, { repo: REPO, runs: A.runs, round: 'r1', model: A.model })

phase('Diagnose')
const diag = await agent(`${CTX}

# Task: cross-run diagnosis (read-only). Grades of ${r1.length} runs: ${JSON.stringify(r1).slice(0, 90000)}
Run folders: ${A.runs}/<feature>-r1/ (transcript.jsonl, summary.json, sandbox/).
1. Group the failures into patterns (same root cause across runs). For each pattern: runs affected, criterion, root cause, evidence (verify at least one instance yourself in the transcript), and whether it is skill text, hook, model, harness or driver.
2. For skill-text and hook causes, give the most general fix that removes the root cause for any feature and any small, weak model: clearer skill text, a script check or a hook (file, exact old and new text). Prefer a script check or a Done-when over new prose; never product facts in skills. Reject proposed fixes from the graders that patch one feature or one tool, or that would bloat a skill.
3. List what worked well across runs (so the fixer does not break it).
Return a ranked list of patterns with fixes.`, { label: 'diagnose', phase: 'Diagnose' })

phase('Fix')
const fix = await agent(`${CTX}

# Task: apply the fixes. You are the ONLY editor of ${CC}/skills/**, ${CC}/reference/workflow.md, ${CC}/core.md (keep under 6000 chars), ${CC}/hooks/gate.py + ${REPO}/testing/tests/test_hooks.py and ${CC}/scripts/work.py + ${REPO}/testing/tests/test_work.py (only if a fix belongs in a hook or script), ${REPO}/SKILLS.md.
Diagnosis: ${diag}
Follow ${CC}/skills/writing-skills/SKILL.md. Apply only fixes for patterns seen in 2+ runs or clearly missing instructions; fix each root cause once, in the most general way for weak small models; smallest wording; no product facts. Run python3 ${CC}/scripts/skill_lint.py ${REPO} (0 errors) and python3 -m unittest discover -s ${REPO}/testing/tests (OK). Do not commit. Return each fix (file, before/after, pattern) and what you left alone and why.`, { label: 'fix', phase: 'Fix' })

phase('Round 2')
const failed = r1.filter(r => r.verdict !== 'pass').map(r => r.f)
const passed = r1.filter(r => r.verdict === 'pass').map(r => r.f).slice(0, 2)
log(`Round 2: ${failed.length} failed + ${passed.length} regression checks`)
const prev = Object.fromEntries(r1.map(r => [r.f, { verdict: r.verdict, failures: r.failures }]))
const r2 = await workflow(ROUND, { repo: REPO, runs: A.runs, round: 'r2', model: A.model, features: [...failed, ...passed], prev, changes: String(fix).slice(0, 4000) })

return { round1: r1, diagnosis: diag, fix, round2: r2 }
