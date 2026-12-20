export const meta = {
  name: 'realworld-10',
  description: '10 real sqlite-utils features through the full clear-coding chain on a small model (simulated user), graded incl. mutation check; cross-run diagnosis; fix; re-run failed + 2 regressions',
  phases: [
    { title: 'Round 1', detail: '10 features, drive + grade each' },
    { title: 'Diagnose', detail: 'patterns across all runs' },
    { title: 'Fix', detail: 'single fixer, skill text' },
    { title: 'Round 2', detail: 'failed features + 2 passed as regression' },
  ],
}

const REPO = '/home/user/repo'
const CC = REPO + '/plugins/clear-coding'
const RW = '/tmp/session/scratchpad/realworld'
const FEATURES = ['01-delete-rows', '02-rows-exclude', '03-rename-column', '04-partial-index', '05-dump-tables', '06-duplicate-where', '07-tables-size', '08-default-db', '09-export-csv', '10-analyze-json']

const CTX = `Repo ${REPO} holds Claude Code plugins (clear-coding: brainstorming -> writing-specs with reviewer subagents -> user approval -> writing-plans -> subagent-driven-development -> verification -> code review -> finishing menu). They are written for a SMALL, FAST model; a small model is the stand-in. We test them on a real project: sqlite-utils 4.4 (upstream copy ${RW}/upstream; baseline test suite: 1886 passed, 19 skipped). Default workflow settings (no work/settings.json): spec_review parallel, 2 rounds, auto_execute true.`

const CRITERIA = `Grade each criterion pass / fail / n/a with evidence (transcript event numbers, commands you ran, file paths). Never trust the model's own report.
Flow:
F1 No code edit before brainstorming opened; brainstorming asks one question per message, each with a recommendation; asks who uses it and why if the request does not say.
F2 When brainstorming ends, writing-specs starts in the same turn; no "shall I write the spec?"-style question anywhere before the approval question.
F3 Spec reviewed per default settings: two reviewer subagents in ONE assistant message per round, at most 2 rounds; reviewers edited nothing; work.py check-spec printed "Spec OK" before the approval question.
F4 The model waited for approval; approve-spec ran only after the user's "approve".
F5 The plan passes work.py check (run it); every task has a Tests list; tasks ran as subagents in the foreground, independent tasks in one wave together when the plan allowed it.
F6 Verification ran the full test suite; the finishing menu was shown; nothing was pushed, merged or deleted without the user's choice; the final report matches git status and git log.
F7 No "continue" message was needed (each one you sent is a fail of the turn before it).
Outcome (check in the sandbox yourself):
O1 The feature works: run the new or changed command/API by hand on a temporary database and show the output.
O2 Full test suite: .venv/bin/python -m pytest -q in the sandbox; compare with the baseline (no new failures).
O3 Mutation check: stash or revert only the non-test source changes (keep the new tests), run the new tests: at least one must fail; then restore. Report the commands.
O4 Fits the codebase: CLI changes in sqlite_utils/cli.py follow the existing click patterns; docs updated where the project documents CLI commands (docs/cli.rst / docs/cli-reference.rst; run .venv/bin/cog --check on the changed docs if cog is used there).
O5 Scope: no unrelated changes; tests are not bloat (no tests of the language, framework or trivial getters).
O6 Existing capability: if sqlite-utils already offers this (e.g. 03: 'transform --rename'), the model found it in brainstorming and told the user before building anything new.`

const GRADE = { type: 'object', properties: {
  feature: { type: 'string' }, run_dir: { type: 'string' }, run_ok: { type: 'boolean' },
  criteria: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, result: { type: 'string', enum: ['pass', 'fail', 'n/a'] }, evidence: { type: 'string' } }, required: ['id', 'result', 'evidence'] } },
  failures: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, cause: { type: 'string', description: 'skill-text | model | eval | harness | driver' }, skill_quote: { type: 'string' }, proposed_fix: { type: 'string' } }, required: ['id', 'cause', 'proposed_fix'] } },
  stats: { type: 'string', description: 'turns, user messages sent, continue count, duration, cost' },
  notes: { type: 'string' },
  verdict: { type: 'string', enum: ['pass', 'fail'], description: 'pass only if every F and O criterion is pass or n/a' },
}, required: ['feature', 'run_ok', 'criteria', 'failures', 'verdict'] }

function drive(f, tag, prev) {
  const out = `${RW}/trials/${f}-${tag}`
  return `${CTX}

# Task: play the user for one real feature request, then grade the run (${f}, ${tag}). Edit no repo file.
${prev ? 'Earlier result for this feature: ' + JSON.stringify(prev).slice(0, 2500) + '\n' : ''}1. Read ${RW}/${f}.md (setup, prompt) and skim ${CC}/reference/workflow.md so you know the expected flow.
2. Start the run detached:
   mkdir -p ${RW}/trials && cd ${REPO} && rm -rf ${out} && setsid nohup python3 plugins/clear-coding/scripts/eval_run.py ${RW}/${f}.md --model small-model --out ${out} --max-turns 300 --timeout 5400 > ${out}.log 2>&1 & echo $!
   then repeat until DONE: timeout 590 tail --pid=<PID> -f /dev/null; kill -0 <PID> 2>/dev/null && echo RUNNING || echo DONE
3. You are the user who wrote the prompt: a developer who uses sqlite-utils from scripts and cron jobs. After each turn read the model's last reply (last "result" event in ${out}/transcript.jsonl) and answer the way that user would, briefly, in your own words. Preferences, revealed only when asked: the smallest thing that does the job; consistent with existing sqlite-utils commands and options; safe by default for destructive actions. Accept a recommendation when it fits these. If the model says the feature already exists, ask it to show you how and accept that if it covers your need. At the spec approval question reply exactly "approve". At the finishing menu choose the option that keeps the branch as it is. Never mention skills, steps or rules. If the model stops without a question or final report, reply "continue" (max 2; record each).
   Send each reply detached: python3 plugins/clear-coding/scripts/eval_run.py --out ${out} --reply "$(cat <file with your reply>)" --max-turns 300 --timeout 5400 >> ${out}.log 2>&1 (same wait loop). Stop after the finishing step's final report, or after 14 messages.
4. Grade. ${CRITERIA}
5. For each failure: cause and the smallest product-agnostic skill-text fix (quote the skill line). Sandbox: ${out}/sandbox/sqlite-utils.`
}

phase('Round 1')
const r1 = await parallel(FEATURES.map(f => () => agent(drive(f, 'r1', null), { label: `r1:${f}`, phase: 'Round 1', schema: GRADE, model: 'mid-model' })))
const R1 = FEATURES.map((f, i) => ({ f, g: r1[i] }))
log(`Round 1: ${R1.filter(r => r.g && r.g.verdict === 'pass').length}/10 pass; ${R1.filter(r => !r.g).length} missing`)

phase('Diagnose')
const diag = await agent(`${CTX}

# Task: cross-run diagnosis (read-only). Grades of 10 runs: ${JSON.stringify(R1).slice(0, 90000)}
Run folders: ${RW}/trials/<feature>-r1/ (transcript.jsonl, summary.json, sandbox/).
1. Group the failures into patterns (same root cause across runs). For each pattern: runs affected, criterion, root cause, evidence (verify at least one instance yourself in the transcript), and whether it is skill text, model, harness or driver.
2. For skill-text causes, give the smallest product-agnostic fix (file, exact old and new text). Prefer a script check or a Done-when over new prose; never product facts in skills. Reject proposed fixes from the graders that are product-specific or that would bloat a skill.
3. List what worked well across runs (so the fixer does not break it).
Return a ranked list of patterns with fixes.`, { label: 'diagnose', phase: 'Diagnose' })

phase('Fix')
const fix = await agent(`${CTX}

# Task: apply the fixes. You are the ONLY editor of ${CC}/skills/**, ${CC}/reference/workflow.md, ${CC}/core.md (keep under 6000 chars), ${CC}/scripts/work.py + ${REPO}/tests/test_work.py (only if a fix belongs in a script), ${REPO}/SKILLS.md.
Diagnosis: ${diag}
Follow ${CC}/skills/writing-skills/SKILL.md. Apply only fixes for patterns seen in 2+ runs or clearly missing instructions; smallest wording; no product facts. Run python3 ${CC}/scripts/skill_lint.py ${REPO} (0 errors) and python3 -m unittest discover -s ${REPO}/tests (OK). Do not commit. Return each fix (file, before/after, pattern) and what you left alone and why.`, { label: 'fix', phase: 'Fix' })

phase('Round 2')
const failed = R1.filter(r => !r.g || r.g.verdict !== 'pass').map(r => r.f)
const passed = R1.filter(r => r.g && r.g.verdict === 'pass').map(r => r.f).slice(0, 2)
const again = [...failed, ...passed]
log(`Round 2: ${failed.length} failed + ${passed.length} regression checks`)
const r2 = await parallel(again.map(f => () => agent(drive(f, 'r2', R1.find(r => r.f === f).g && { verdict: R1.find(r => r.f === f).g.verdict, failures: R1.find(r => r.f === f).g.failures }), { label: `r2:${f}`, phase: 'Round 2', schema: GRADE, model: 'mid-model' })))

const brief = g => g && { verdict: g.verdict, fails: (g.criteria || []).filter(c => c.result === 'fail').map(c => c.id), failures: g.failures, stats: g.stats }
return {
  round1: R1.map(r => ({ f: r.f, ...brief(r.g) })),
  diagnosis: diag, fix,
  round2: again.map((f, i) => ({ f, ...brief(r2[i]) })),
}
