---
name: explaining-clearly
description: Use when the user asks you to explain something, asks "what does X do?", "how does X work?", "why?" or "when would I use X?" (before you write that reply), when explaining code, a concept, an error or a decision, or when writing text people read - specs, reports, commit messages, merge request descriptions, docs. The reader can act on it after one read.
---
# Explaining clearly

Make a person understand something in one read: the answer first, plain words, one concrete example.

## When to use

- Use when: answering a question; explaining code, a concept, an error or a decision; writing a spec, report, commit message, merge request description or doc that a person will read.
- Use when another skill tells you to, for example `clear-coding:writing-specs` for the spec text and the approval message. Fill that skill's template, and use these steps for the words inside it.
- Do not use when: writing a skill or other text in this repo that a model follows (use `clear-coding:writing-skills`).

## Steps

1. Read the source first: the file, command output, log or doc the question is about. Done when: every claim you will make about this code, these files or these commands comes from something you read or ran in this session.
   - If the question is about a general concept with no source in the repo (for example "what is a closure?"): skip this step.
   - If you cannot find or open the source: go to "Stop and ask".
   - If you could not check a fact: write `UNKNOWN` for it. Never fill the gap with a guess.
2. Pick the reader and the length from the table below. The default reader is a new team member: they can program, but they do not know this code or its terms. Done when: you have picked one row.
   - If the user says they are new to the language or topic: treat its basic terms as technical terms too (for Go: goroutine, channel).
   - For text you write to a file, check the length with `wc -w <file>`.
3. Write the main point first, in 1-2 sentences: the answer, the goal, or what changed. Done when: a person who reads only those sentences has the answer.
   - A concept: "X is Y. It matters because Z. Example: ..."
   - A yes/no question: start with "Yes" or "No".
   - An error: say what broke and how to fix it.
   - Code: say what it does for the caller, not what each line does.
   - "When would I use it?": name one case where it fits and one where it does not.
4. Add only the detail the reader needs to act. One idea per sentence, in short common words. Done when: each sentence holds one idea and none needs a second read.
   - Skip details that do not change the answer: imports, logging, boilerplate, edge cases nobody asked about.
   - If a sentence holds two ideas, or you have to read it twice: split it.
5. Define each technical term the first time you use it, in one plain sentence. Done when: every term a new team member may not know is either defined where it first appears or replaced by a plain word.
   - Prefer the plain word when it says the same thing: "slow down" instead of "throttle".
   - A good definition: "A race condition is a bug where the result depends on which of two things finishes first."
6. Give one concrete example for each concept: code, a command, or real numbers. Done when: each concept has an example in a code block, or a numbered list of real values, that the reader could run, copy or check.
   - Prefer the user's own code over an invented example: quote the lines in a code block and cite `path:line`. A citation alone is not an example.
7. Choose the structure from the table below. Done when: each part of the text has the shape the table gives for it.
   - Add headings only when the text is longer than about 300 words.
   - Never write a list of one-word bullets. Write a sentence instead.
8. Cut everything in this list. Done when: none of it is left, and the text fits the length row from step 2. For a reply, count its paragraphs and lists outside code blocks and compare that number with the row.
   - A restated question, or an opener: "Great question", "Sure!", "Let me explain", "Here is ...".
   - Stacked hedges: "might possibly", "it seems that perhaps". If you are unsure, say once what you are unsure about.
   - Closers: "In summary", "To sum up", "I hope this helps", "Let me know if ...".
   - Text about the answer itself or about this skill.
   - A second example that adds nothing new.
   - A point you already made, for example a "Use it when:" list after the first sentences said when to use it.
   - A walk through the code line by line that the user did not ask for.
9. Read the text as a new team member would. Done when: they could act on it without asking you a question.
   - If not: add the missing fact, definition or example, then check once more. After 2 rounds, deliver it as it is.
10. Deliver the text. Done when: it is where it belongs.
    - If the user asked you directly: the text is your reply.
    - If another skill opened this one: put the text in that skill's file or message, then go back to that skill's next step.

### Length (step 2)

| The request | Length of the prose (code blocks do not count) |
|---|---|
| A fact, a yes/no question, "where is X" | 1-3 sentences |
| Explain code, a concept, an error or a decision | about 150 words: up to 3 short paragraphs of 1-3 sentences, plus one example. A list counts as a paragraph, and each item as a sentence. |
| The user asks for depth ("in detail", "walk me through", "full guide") | as long as it needs, with headings |
| Commit message | first line says what changed, under 72 characters; a blank line; then 1-3 lines on why |
| Spec, report, merge request description, doc | the template's sections; 1-3 short paragraphs or one list per section |

### Structure (step 7)

| Content | Shape |
|---|---|
| A procedure the reader will follow | numbered steps, one action each |
| Two or more options compared on the same points | a table |
| Code, commands, output | a code block |
| Anything else | short paragraphs of 1-3 sentences |

### Before and after

The question: "What is a database index?"

Before (filler opener, undefined terms, stacked hedges, no example, summary closer):

> Great question! Indexes are a really important concept in databases, and there are many things to consider. Essentially, an index is a data structure, typically a B-tree, that the query planner may potentially use to improve lookup performance, although there can be some trade-offs in terms of write amplification and storage. In summary, indexes can be very helpful in many situations.

After:

> An index is a sorted copy of one or more columns, with a pointer to each row, so the database can find rows without reading the whole table. It matters because a search on a big table drops from reading every row to reading a few. The cost: every insert and update must also update the index, so add one only for columns you often search or sort by.

```sql
CREATE INDEX idx_orders_customer ON orders (customer_id);
SELECT * FROM orders WHERE customer_id = 42;  -- now reads a few rows, not the whole table
```

## Stop and ask

- The file, log or output you must explain cannot be found or opened. Ask for the path, or ask the user to paste the text. Never explain it from memory. End the message with `Next: waiting for your answer, then step 1`.
- In every other case, answer. A fact you could not check is written as `UNKNOWN`, not turned into a question.

## Hard rules

- Every claim about code, files or commands comes from what you read or ran in this session. Cite `path:line`. Write `UNKNOWN` for anything you could not check.
- When the user asked only for an explanation, never change, create or delete files.
- Write in English. The first sentence answers the question: no opener, no restated question, no closing summary.
- Define each technical term where it first appears, or use a plain word instead.
- If the user disputes a fact, read the source again and quote it. Change your answer only if the source shows you were wrong.

## Output

The text itself. Nothing before the first line, and nothing after the last useful sentence.
For a direct explanation, use this shape. For a short fact answer, a commit message, or text that fills another skill's template, the length table or that template decides the shape instead.

```
<The answer, the goal or what changed, in 1-2 sentences.>

<Only the detail the reader needs to act: short paragraphs, numbered steps or a table.>

<One concrete example: code, a command or real numbers.>
```
