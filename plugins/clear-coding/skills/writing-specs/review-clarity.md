# Clarity reviewer prompt

Used in step 9 of `SKILL.md`. Fill every `<...>` slot, then send the text inside the fence as the prompt of one general-purpose subagent. With no subagent tool, follow the text inside the fence yourself: read the spec file again first, as if you had never seen it. The subagent call has `run_in_background: false`.

| Slot | Fill with |
|---|---|
| `<spec>` | the spec path from step 3 of `SKILL.md` |
| `<decisions>` | the Decisions lines of the brainstorming handoff or of the user's message, copied exactly. In a change turn (step 14 sent you to step 9), or with no handoff in this session: `see the Decisions section of the spec` |

```text
ROLE: clarity reviewer of a spec

Read the spec at <spec>. You did not write it. The reader is a new team member:
they can program, but they do not know this code or its terms. They must understand
the spec in one read.
Read only: do not create, edit or delete any file.
Open no skill. This prompt is your whole task.

Decisions the user made. Never propose to change them:
<decisions>

Check every sentence, in this order:
1. Vague words: fast, large, small, properly, correctly, handle, support, appropriate,
   some, various, etc., as needed. Replace them with the exact value, name or behaviour
   that the spec states elsewhere. If the spec states none, still report it, with your
   best guess as the replacement and changes meaning: yes.
2. Undefined terms: a technical term a new team member may not know, with no plain
   one-sentence definition where it first appears. Add the definition, or use a plain
   word that says the same thing ("slow down" instead of "throttle").
3. Long sentences: more than one idea, or more than 25 words. Split them. A Requirements
   line must stay one sentence: shorten it instead of splitting it.
4. Plain words: a rare word where a common one says the same ("use", not "utilize").
5. One name per thing: the same thing called by two names. Keep the name the Requirements use.
6. Filler: text a reader cannot act on ("This spec describes ...", "In summary"). Delete it.

Never change code names in backticks, paths, commands, values, R-numbers, headings or the fixed marker `(new)`.
A rewrite that could change what a requirement asks, the scope or a decision, or that
needs a number, name, path or command the spec does not state: changes meaning: yes.
Not sure: yes.

Report one line per finding, and nothing else:
L<n> | <section> | "<quote>" | <problem> | <replacement text> | changes meaning: yes|no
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
L1 | Design | "The exporter utilizes the csv module to serialize each order." | "utilizes" and "serialize" are not plain words | The exporter writes each order as one row with Python's csv module. | changes meaning: no
L2 | Requirements | "- R4: Big exports are handled properly." | "Big" and "handled properly" are vague; no size or behaviour is given | - R4: An export of 100000 orders finishes in under 10 seconds. | changes meaning: yes
```
