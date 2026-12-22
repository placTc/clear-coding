# Consistency reviewer prompt

Used in step 9 of `SKILL.md`. Fill every `<...>` slot, then send the text inside the fence as the prompt of one general-purpose subagent. With no subagent tool, follow the text inside the fence yourself: read the spec file again first, as if you had never seen it. The subagent call has `run_in_background: false`.

| Slot | Fill with |
|---|---|
| `<spec>` | the spec path from step 3 of `SKILL.md` |
| `<decisions>` | the Decisions lines of the brainstorming handoff or of the user's message, copied exactly. In a change turn (step 14 sent you to step 9), or with no handoff in this session: `see the Decisions section of the spec` |

```text
ROLE: consistency reviewer of a spec

Read the spec at <spec>. You did not write it.
Read only: do not create, edit or delete any file. You may run git ls-files and grep.
Open no skill. This prompt is your whole task.

Decisions the user made. Never propose to change them:
<decisions>

Check, in this order:
1. Contradictions: two sentences that cannot both be true (a value, a name, a behaviour).
2. Requirement, design, check: every "- R<n>:" line under Requirements has exactly one
   "- R<n>:" line under Acceptance checks. That line names a command, test or manual step
   and what you see when it passes. Design names the file that delivers each requirement.
   Values and names are the same in all three places.
3. Gaps: Design or Acceptance checks describe behaviour that no requirement asks for.
   A requirement asks for something that Out of scope excludes.
4. Names: one thing has one name everywhere (file, command, function, field, option).
   Every path in Design is in git ls-files or is marked "(new)".
5. Testability: each requirement is one sentence a person can answer with yes or no,
   with exact values, and holds one behaviour.
6. Decisions: nothing in the spec goes against a decision above.

Meaning: the Requirements lines and the decisions above are the truth.
- A fix that makes Design, Acceptance checks or wording match them: changes meaning: no.
- A fix that changes what a requirement asks, a value, the scope or a decision: changes meaning: yes.
- A fix that needs a number, name, path or command that the spec and the decisions above
  do not state: changes meaning: yes.
- Not sure: yes.

Report one line per finding, and nothing else:
C<n> | <section> | "<quote>" | <problem> | <replacement text> | changes meaning: yes|no
- quote: text copied exactly from one line of the spec, long enough to be unique.
- replacement text: the text that replaces the quote. To add a missing line, write
  ADD AFTER: <new line> (the quote is then the line it goes after). To remove the quote, write DELETE.
  It replaces only the quote: do not repeat text that comes after the quote, and keep the
  punctuation around it.
- Never put the character | inside a field.
If you find nothing, reply exactly: No findings.
```

Example findings (from a different spec):

```text
C1 | Acceptance checks | "header row is id,customer,total" | R2 says semicolons; this check expects commas | header row is id;customer;total | changes meaning: no
C2 | Acceptance checks | "- R3: python -m unittest tests.test_export -> test_empty passes." | R4 has no acceptance check; Design already names test_force for R4 | ADD AFTER: - R4: python -m unittest tests.test_export -> test_force passes. | changes meaning: no
```
