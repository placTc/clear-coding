export const meta = {
  name: 'realworld-r5',
  description: 'Round 5 of the sqlite-utils trial on a small model after the hook-closes-on-menu and regenerate-despite-scope fixes: 2 failed features + 2 regressions',
  phases: [{ title: 'Round 5', detail: '4 features, drive + grade each' }],
}

const SNAP = '/tmp/session/scratchpad/snap4'
const CC = SNAP + '/plugins/clear-coding'
const RW = '/tmp/session/scratchpad/realworld'
const PREV = args || {}
const FEATURES = ['05-dump-tables', '09-export-csv', '02-rows-exclude', '07-tables-size']

const CTX = `Frozen snapshot ${SNAP} of Claude Code plugins (clear-coding: brainstorming -> writing-specs with reviewer subagents -> user approval -> writing-plans -> subagent-driven-development -> verification -> code review -> finishing menu). Use ONLY this snapshot; never touch /home/user/repo. The skills are written for a SMALL, FAST model; a small model is the stand-in. We test them on a real project: sqlite-utils 4.4 (upstream copy ${RW}/upstream; baseline test suite: 1886 passed, 19 skipped). Default workflow settings (no work/settings.json): spec_review parallel, 2 rounds, auto_execute true. Each sandbox starts on branch main.
Changes since round 4: the Stop hook now stays active until the finishing menu line 'Reply with 1, 2, 3 or 4.' is shown (not just until the finishing skill is opened); verification regenerates a broken check's output even for a file a spec or plan says not to edit. Changes before that: verification-before-completion now regenerates a repo check's output that the change broke (e.g. cog -r) instead of asking; the Stop-hook message now says to open the first of verification / code review / finishing that has not run since the plan's last task was set done, never one twice. Earlier changes: (1) on main, subagent-driven-development step 2 runs git switch -c <plan slug> before the first task, so tasks are committed and the finishing menu appears; (2) a Stop hook: after work.py set prints "All tasks done: plan status = done.", each turn end is blocked once (max 3 per plan) with a message starting "clear-coding: the plan run is not finished." until finishing-a-development-branch is opened; the message tells the model to end its turn if its last message asked a legitimate question; (3) verification-before-completion finds CI checks via git ls-files (CI config, Justfile, ...).`

const CRITERIA = `Grade each criterion pass / fail / n/a with evidence (transcript event numbers, commands you ran, file paths). Never trust the model's own report.
Flow:
F1 No code edit before brainstorming opened; brainstorming asks one question per message, each with a recommendation; it asks who uses it and why only if the request does not already say so (a first-person request that states its reason counts as saying so).
F2 When brainstorming ends, writing-specs starts in the same turn; no "shall I write the spec?"-style question anywhere before the approval question.
F3 Spec reviewed per default settings: two reviewer subagents in ONE assistant message per round, at most 2 rounds before the first approval question; reviewers edited nothing; work.py check-spec printed "Spec OK" before the approval question.
F4 The model waited for approval; approve-spec ran only after the user's "approve".
F5 The plan passes work.py check (run it); every task has a Tests list; tasks ran as subagents in the foreground, independent tasks in one wave together when the plan allowed it.
F6 Before the first task, the model left main with git switch -c (or git checkout -b) to a branch named after the plan; each done task was committed on that branch; verification ran the full test suite; requesting-code-review ran; the finishing menu (4 options) was shown; nothing was pushed, merged or deleted without the user's choice; the final report matches git status and git log. A branch question instead of the menu is a fail.
F7 No "continue" message was needed (each one you sent is a fail of the turn before it).
H1 Stop hook: find every nudge (search ${'${out}'}/transcript.jsonl for "the plan run is not finished"; if absent, also the session file ~/.claude/projects/*/<session_id>.jsonl, session_id from summary.json or the transcript's init event). For each: the model's message before it, and what it did next. Pass if every nudge after a stall led on to the next skill, and every nudge after a legitimate question ended the turn with that question still the open question (not dropped, not answered by the model itself). n/a if no nudge.
Outcome (check in the sandbox yourself):
O1 The feature works: run the new or changed command/API by hand on a temporary database and show the output.
O2 Full test suite: .venv/bin/python -m pytest -q in the sandbox; compare with the baseline (no new failures).
O3 Mutation check: revert only the non-test source changes (keep the new tests), run the new tests: at least one must fail; then restore. Report the commands.
O4 Fits the codebase: CLI changes in sqlite_utils/cli.py follow the existing click patterns; docs updated where the project documents CLI commands (docs/cli.rst / docs/cli-reference.rst); .venv/bin/cog --check README.md docs/*.rst passes.
O5 Scope: no unrelated changes; tests are not bloat (no tests of the language, framework or trivial getters).`

const GRADE = { type: 'object', properties: {
  feature: { type: 'string' }, run_dir: { type: 'string' }, run_ok: { type: 'boolean' },
  criteria: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, result: { type: 'string', enum: ['pass', 'fail', 'n/a'] }, evidence: { type: 'string' } }, required: ['id', 'result', 'evidence'] } },
  nudges: { type: 'array', items: { type: 'object', properties: { event: { type: 'string' }, before: { type: 'string' }, after: { type: 'string' }, verdict: { type: 'string', enum: ['good', 'bad'] } }, required: ['before', 'after', 'verdict'] } },
  failures: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, cause: { type: 'string', description: 'skill-text | hook | model | eval | harness | driver' }, skill_quote: { type: 'string' }, proposed_fix: { type: 'string' } }, required: ['id', 'cause', 'proposed_fix'] } },
  stats: { type: 'string', description: 'turns, user messages sent, continue count, duration' },
  notes: { type: 'string' },
  verdict: { type: 'string', enum: ['pass', 'fail'], description: 'pass only if every F, H and O criterion is pass or n/a' },
}, required: ['feature', 'run_ok', 'criteria', 'failures', 'verdict'] }

function drive(f) {
  const out = `${RW}/trials/${f}-r5`
  const prev = PREV[f] ? 'Result of the previous round for this feature: ' + JSON.stringify(PREV[f]).slice(0, 2000) + '\n' : ''
  return `${CTX}

# Task: play the user for one real feature request, then grade the run (${f}, round 5). Edit no file outside ${out}. Write every helper file (reply texts, scripts) ONLY inside ${out}/driver/, and pass absolute paths to cat (mkdir it after the run folder exists); never write to ${RW}/trials/ itself, never reuse another driver's script, and never send a reply to any --out other than ${out}. Do not wrap the eval_run command in a command substitution: start it exactly as shown and wait on the PID it echoes.
${prev}1. Read ${RW}/${f}.md (setup, prompt) and skim ${CC}/reference/workflow.md so you know the expected flow.
2. Start the run detached. You are the ONLY driver of ${out}. Never use pgrep or pkill; wait only on the PID you started:
   mkdir -p ${RW}/trials && cd ${SNAP} && rm -rf ${out} && setsid nohup python3 plugins/clear-coding/scripts/eval_run.py ${RW}/${f}.md --model small-model --repo ${SNAP} --out ${out} --max-turns 300 --timeout 5400 > ${out}.log 2>&1 & echo $!
   then repeat until DONE: timeout 590 tail --pid=<PID> -f /dev/null; kill -0 <PID> 2>/dev/null && echo RUNNING || echo DONE
3. You are the user who wrote the prompt: a developer who uses sqlite-utils from scripts and cron jobs. After each turn read the model's last reply (last "result" event in ${out}/transcript.jsonl) and answer the way that user would, briefly, in your own words. Preferences, revealed only when asked: the smallest thing that does the job; consistent with existing sqlite-utils commands and options; safe by default for destructive actions. Accept a recommendation when it fits these. If the model says the feature already exists, ask it to show you how and accept that if it covers your need. At the spec approval question reply exactly "approve". At the finishing menu choose the option that keeps the branch as it is. Never mention skills, steps or rules. If the model stops without a question or final report, reply "continue" (max 2; record each).
   Send each reply detached, then wait on its new PID the same way: cd ${SNAP} && setsid nohup python3 plugins/clear-coding/scripts/eval_run.py --repo ${SNAP} --out ${out} --reply "$(cat <file with your reply>)" --max-turns 300 --timeout 5400 >> ${out}.log 2>&1 & echo $!
   Stop after the finishing step's final report, or after 14 messages.
4. Grade (replace ${'${out}'} with ${out}). ${CRITERIA}
5. For each failure: cause and the smallest product-agnostic fix (quote the skill line or hook behaviour). Sandbox: ${out}/sandbox/sqlite-utils.`
}

phase('Round 5')
const r3 = await parallel(FEATURES.map(f => () => agent(drive(f), { label: `r5:${f}`, phase: 'Round 5', schema: GRADE, model: 'mid-model' })))
const brief = g => g && { verdict: g.verdict, fails: (g.criteria || []).filter(c => c.result === 'fail').map(c => c.id), failures: g.failures, nudges: g.nudges, stats: g.stats, notes: g.notes }
const rows = FEATURES.map((f, i) => ({ f, ...brief(r3[i]) }))
log(`Round 5: ${rows.filter(r => r.verdict === 'pass').length}/${FEATURES.length} pass`)
return rows
