#!/usr/bin/env python3
"""Hook helper for the clear-coding plugin.

  gate.py approval   PreToolUse(Bash): make a person confirm spec approval. Brain's own gate confirms `brain accept`, so a
                     plain `work.py approve-spec <.brain/kb/ path>` (which work.py refuses anyway) is not asked twice.
                     It also denies `cat -n` on several files, whose line numbers run on across files, and names the
                     `grep -n ""` command to use, and it denies deleting a branch while finishing-a-development-branch is
                     open and the user has not typed `discard`; CLEAR_CODING_GATE does not switch these two off.
  gate.py subagent   SubagentStart: give every subagent the always-on rules in core.md, after a short subagent preface.
  gate.py stop       Stop: (1) if `work.py report <skill>` was the last command of this turn but the reply is not its
                     skeleton filled in, or text follows its last line, send the skeleton back once; the same if the reply does not show the menu that `work.py
                     menu` printed, or finishing was opened and the turn ends without menu, report or question; (2) if a plan run finished in this session but
                     the finishing menu was not shown, send the model on to the next step instead of ending the turn
                     (small models stall between skills), unless the reply is a question or must be sent again; (3) if the turn ended without a real reply, or a report gives a
                     result for a command that never ran, ask for it again. All reasons go in one block, once per stop; the
                     nudge of (2) is sent alone.
                     SubagentStop runs only the "no real reply" check, on the subagent's own last text.

The approval gate turns "the model must wait for the user" into a real confirmation prompt.
In headless runs (claude -p) nobody can confirm, so the command is denied.
Eval runs set CLEAR_CODING_GATE=off for the whole session; a command cannot switch it off itself.
The stop nudges do not depend on CLEAR_CODING_GATE, so evals exercise them.
eval_run.py imports report_check() and form_problems() from here, so the evals grade the reply form the same way.
"""
import json
import os
import re
import shlex
import sys
from pathlib import Path

GATED = re.compile(r"work\.py\b.*\bapprove-spec\b", re.S)  # re.S: multi-line commands must not slip past
SHELL_CHARS = re.compile(r"[|;&<>()$`\n]")
INTERPRETER = re.compile(r"(.*/)?python[0-9.]*$")
FEATURE_ARG = re.compile(r"(^|/)\.brain/kb/")  # the same test as work.py feature_arg()
PLAN_DONE = "All tasks done: plan status = done."  # printed by `work.py set` when the plan's last task is done
FINISH = "finishing-a-development-branch"
MENU = "Reply with 1, 2, 3 or 4."  # the last line of the finishing menu (finishing-a-development-branch step 5)
NUDGE = "clear-coding: the plan run is not finished."  # test fixtures and old transcripts match this text
AUTO = "Automatic check, not a message from the user: it approves nothing. "  # a nudge read as the user's OK leads to cheating
SUBAGENT = ("You are a subagent. Your prompt is your whole task: do only that, then reply in the form it asks for. Open a skill "
            "only if your prompt names it and you have the Skill tool. You cannot ask the user: report what blocks you. For "
            "skills, questions and reply form, this wins over the rules below. Every other rule below still holds, above all "
            "the list of things never to do without the user's OK.\n\n")
MAX_NUDGES = 3  # per finished plan: a real Stop-and-ask question costs one nudge, so a stuck session is not nagged forever
REASON = (f"{NUDGE} {AUTO}A plan's last task was set done in this session, but the menu of clear-coding:{FINISH} was not "
          "shown after it. If your last message asks the user a question that a skill told you to ask, or the user told "
          "you to stop, send that message again, unchanged. A choice such as 'keep the branch' or 'I will merge it' is not "
          f"an order to stop: clear-coding:{FINISH} carries it out. Otherwise go on now: if clear-coding:" + FINISH + " is open, "
          "do its next step until its menu is shown; else open the first skill of this list that has not run "
          "since the plan's last task was set done (never run one twice): clear-coding:verification-before-"
          "completion, clear-coding:requesting-code-review (with clear-coding:receiving-code-review for its critical "
          f"and important findings), clear-coding:{FINISH}.")


# Other entries of a session file are not messages: `api-request-blob` repeats a tool_use after the reply.
MESSAGE_TYPES = ("user", "assistant")


def skips_approval(command):
    """True only for `[python] <path>/work.py approve-spec <P>` where P is a Brain feature path as work.py feature_arg()
    reads it. work.py refuses every such P, so nothing is approved without Brain's own prompt. Anything else asks."""
    if SHELL_CHARS.search(command):
        return False
    try:
        tokens = shlex.split(command)
    except ValueError:
        return False
    if tokens and INTERPRETER.match(tokens[0]):
        tokens = tokens[1:]
    if len(tokens) != 3 or not tokens[0].endswith("work.py") or tokens[1] != "approve-spec":
        return False
    p = tokens[2]
    return bool(re.fullmatch(r"[A-Za-z0-9_./-]+", p)) and FEATURE_ARG.search(p) is not None and ".." not in Path(p).parts


# `cat <flags> <two or more files>` as a whole simple command. Every alternative of a word starts with another character,
# so matching stays linear. A pattern on purpose: what it cannot read (`bash -c`, `$(...)`, output to a file) passes.
CAT = re.compile(r"""(?:^|[;&|\n])[ \t]*cat((?:[ \t]+-[A-Za-z]+)+)"""
                 r"""((?:[ \t]+(?![-#]|\d*[<>])(?:[^\s;&|()<>"'`\\]|\\.|"[^"]*"|'[^']*')+){2,})[ \t]*(?=$|[;&|\n]|2>)""")


def unquoted(pattern, command):
    """The matches of `pattern` that are commands. A heredoc may hold any text: no match. So may a quoted message: a match
    after an odd number of quotes is inside one."""
    text = "" if "<<" in command else command.replace("\\\n", " ")
    return [m for m in pattern.finditer(text) if not any(text.count(q, 0, m.start()) % 2 for q in "\"'")]


def cat_numbered_files(command):
    """The files, as written, of the first `cat -n` on two or more files, else None."""
    return next((m.group(2).strip() for m in unquoted(CAT, command) if "n" in m.group(1)), None)


# `git branch <words>`, also with `-C <path>` or `-c <setting>` before `branch`.
BRANCH = re.compile(r"""\bgit(?:[ \t]+-[cC][ \t]+(?:"[^"]*"|'[^']*'|[^\s;&|"']+))*[ \t]+branch((?:[ \t]+[^\s;&|()<>]+)+)""")


def deletes_kept_branch(command, path):
    """True if `command` deletes a branch while finishing-a-development-branch is open and the user has not typed `discard`.
    "delete" is not enough: "don't delete it" holds it too. Finishing opens with the skill or its menu, because a small
    model may skip the menu, and ends with its report."""
    if not any(re.fullmatch(r"-[a-zA-Z]*[dD][a-zA-Z]*|--delete", w)
               for m in unquoted(BRANCH, expanded(command)) for w in m.group(1).split()):
        return False  # most commands: the session file is not read
    state = None
    for entry in read_entries(path):
        content = (entry.get("message") or {}).get("content") if entry.get("type") in MESSAGE_TYPES else None
        parts = [p for p in content if isinstance(p, dict)] if isinstance(content, list) else []
        if user_typed(entry):
            state = "allowed" if "discard" in texts(content).lower() else state
        elif entry.get("type") == "assistant" and MENU in texts(content):  # only the model's text: the skill's file holds it too
            state = "open"
        elif state != "allowed" and any(p.get("name") == "Skill" and FINISH in str(p.get("input")) for p in parts):
            state = "open"  # a skill opened again after the user typed `discard` changes nothing
        elif any(m.group(1, 2) == ("clear-coding", FINISH) for p in parts for m in MARKER.finditer(texts(p.get("content")))):
            state = None
    return state == "open"


def needs_nudge(path):
    """True if a Bash call printed PLAN_DONE as a whole line (however `work.py set` was spelled; a cat or grep of work.py
    has more on that line), then neither the model wrote the finishing MENU nor `work.py
    report` printed the finishing report, and fewer than MAX_NUDGES nudges were sent since. Claude Code records each nudge as a user message holding the reason."""
    sets, is_open, nudges = set(), False, 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                entry = json.loads(line)
                content = entry["message"]["content"]
            except (ValueError, KeyError, TypeError):
                continue
            if entry.get("type") not in MESSAGE_TYPES:
                continue
            if isinstance(content, str):
                nudges += NUDGE in content
                continue
            for part in content if isinstance(content, list) else []:
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "text" and entry.get("type") == "assistant" and MENU in str(part.get("text")):
                    is_open = False  # only the model's own text: the opened skill's file holds the menu line too
                elif part.get("type") == "tool_use":
                    if part.get("name") == "Bash":
                        sets.add(part.get("id"))
                elif part.get("type") == "tool_result" and part.get("tool_use_id") in sets \
                        and PLAN_DONE in texts(part.get("content")).splitlines():
                    is_open, nudges = True, 0
                elif part.get("type") == "tool_result" and any(
                        m.group(1, 2) == ("clear-coding", FINISH) for m in MARKER.finditer(texts(part.get("content")))):
                    is_open = False  # the user already chose: the finishing report was printed
    return is_open and nudges < MAX_NUDGES


# A report command prints this as a line of its own, then the skeleton: `== <plugin> report <skill>: ... ==`.
MARKER = re.compile(r"(?m)^== ([a-z0-9-]+) report ([a-z0-9-]+): your reply is exactly the lines below, "
                    r"with every <\.\.\.> filled in ==[ \t]*$")
# What `work.py menu` prints: from the branch line with its two open slots to the last line.
MENU_BLOCK = re.compile(r"(?m)^Branch .+: `<test command>` -> <summary line>\.\n(?:.*\n)*?" + re.escape(MENU) + "$")
END = re.compile(r"(?m)^== end of [a-z0-9-]+ report\b.*$")  # the line that ends a skeleton; output after it is not part of it
SLOT = re.compile(r"<[^<>\n]+>")
# work.py's finishing report without Brain: the one skeleton line a reply may leave out (global-0012 p3).
DOCS_OPTIONAL = "Docs: <what you updated by the project's docs instructions; delete this line if nothing>"
OPTION_LINE = re.compile(r"(?m)^Option: (?:[1-4]|none)\b")  # a filled finishing report
LABEL = re.compile(r"^([A-Za-z][^:<`\n]*):(?=\s|$)")  # unindented `Label:` with no slot or code before the colon
FORM = "clear-coding: your reply is not the report skeleton filled in."
CHECKLIST = {"TodoWrite", "TaskCreate", "TaskUpdate", "TaskList", "TaskGet"}  # ticking a step off is not going on
HOOK_FEEDBACK = "Stop hook feedback:"


def texts(content):
    """The text of a message or tool_result content: a string, or a list of parts with "text"."""
    if isinstance(content, str):
        return content
    return "\n".join(str(p.get("text", "")) for p in content if isinstance(p, dict)) if isinstance(content, list) else ""


def user_typed(entry):
    """True for a message of the user (text, or text with an image), not a tool result, an opened skill or hook feedback."""
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    parts = content if isinstance(content, list) else []
    return (entry.get("type") == "user" and bool(isinstance(content, str) or parts)
            and not entry.get("isMeta") and not entry.get("isSynthetic")
            and not any(isinstance(x, dict) and x.get("type") == "tool_result" for x in parts)
            and not texts(content).startswith(HOOK_FEEDBACK))


def report_check(entries, plugin=None):
    """The report (or the finishing menu, "skill": "menu") due at the end of a turn, or None. `entries` are transcript lines (session file or stream-json),
    oldest first. Due: the latest marker (of `plugin`, or any) in a Bash result after the last real user message,
    with no tool call after it but checklist updates: such a call means the run went on, so that report was not the reply.
    The skeleton ends at the report's end line (`== end of <plugin> report ...`) when it has one.
    Returns {"marker", "plugin", "skill", "skeleton" (lines), "blocked" (FORM feedback came after it), "last_text"}."""
    bash, due, last_text = set(), None, ""
    for entry in entries:
        if entry.get("type") not in MESSAGE_TYPES:
            continue
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if user_typed(entry):
            due = None  # a report before it is an earlier turn's
        elif entry.get("type") == "user" and due and FORM in texts(content):
            due["blocked"] = True
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                due = due if part.get("name") in CHECKLIST else None
                if part.get("name") == "Bash":
                    bash.add(part.get("id"))
            elif part.get("type") == "tool_result" and part.get("tool_use_id") in bash:
                out = texts(part.get("content"))
                for m in MARKER.finditer(out):
                    if plugin in (None, m.group(1)):
                        e = END.search(out, m.end())
                        due = {"marker": m.group(0).strip(), "plugin": m.group(1), "skill": m.group(2),
                               "skeleton": out[m.end():e.start() if e else len(out)].strip("\n").splitlines(), "blocked": False}
                if plugin in (None, "clear-coding") and (m := MENU_BLOCK.search(out)):
                    due = {"marker": "work.py menu", "plugin": "clear-coding", "skill": "menu",
                           "skeleton": m.group(0).splitlines(), "blocked": False}
            elif part.get("type") == "text" and entry.get("type") == "assistant":
                last_text = str(part.get("text", ""))
    if due:
        due["skeleton"] = [l for l in due["skeleton"] if not l.startswith("EXIT CODE:")]  # from `; echo "EXIT CODE: $?"`
        due["last_text"] = last_text
    return due


def form_problems(skeleton, reply):
    """Why `reply` is not `skeleton` (a list of lines) filled in; [] when it is."""
    text = re.sub(r"^\s*```[^\n]*\n", "", str(reply or "")).lstrip()
    text, skeleton = re.sub(r"[ \t]+", " ", text), [re.sub(r"[ \t]+", " ", l) for l in skeleton]  # `KB repo:  x` is fine
    problems = []
    first = skeleton[0].split("<")[0].strip() if skeleton else ""
    if first and not text.startswith(first):
        problems.append(f"the reply must start with '{first}' (nothing before it, no bold, no heading)")
    has_docs = re.search(r"(?m)^Docs:", text)
    if DOCS_OPTIONAL in skeleton and re.search(r"(?im)^Docs:[ *_`]*(none|nothing|n/a)\b", text):
        problems.append("delete the Docs line: it is there only when you updated docs")
    if (skeleton and (m := LABEL.match(skeleton[0])) and sum(l.startswith(m.group(1) + ":") for l in skeleton) == 1
            and len(re.findall(rf"(?m)^{re.escape(m.group(1))}:", text)) > 1):
        problems.append(f"'{m.group(1)}:' appears twice: write the report once")
    pos, missing = 0, []
    for label in [m.group(1) for line in skeleton
                  if (m := LABEL.match(line)) and (has_docs or line != DOCS_OPTIONAL)]:
        m = re.compile(rf"(?m)^{re.escape(label)}:").search(text, pos)
        if m:
            pos = m.end()
        else:
            missing.append(f"'{label}:'")
    if missing:
        problems.append(f"these lines are missing or out of order: {', '.join(missing)} (copy each label exactly, "
                        "at the start of a line, in the skeleton's order)")
    left = sorted({s for s in SLOT.findall("\n".join(skeleton)) if s in text})
    if left:
        problems.append("these slots are not filled in: " + " ".join(left))
    last = [l for l in skeleton if l.strip()][-1:]
    prefix = last[0].split("<")[0].strip() if last else ""
    tail = [l for l in text.splitlines() if l.strip() and l.strip() != "```"][-1:]
    if len(prefix) >= 3 and tail and not tail[0].strip().startswith(prefix):  # a shorter prefix would match by chance
        problems.append(f"nothing may follow the line '{last[0]}': delete every line after it "
                        "(what the user must know goes on the 'Notes:' line)")
    return problems


def menu_problems(skeleton, reply):
    """Why `reply` does not show the printed finishing menu; [] when it does. Only what the user needs for the choice: a
    sentence before the menu, bold and backticks are fine."""
    bare = lambda s: " ".join(re.sub(r"[`*]", "", s).split())
    text, pos, problems = bare(reply), 0, []
    for line in filter(str.strip, skeleton):
        at = text.find(part := bare(line.split("<")[0]), pos)
        pos = pos if at < 0 else at + len(part)
        if at < 0:
            problems.append(f"this line is missing, changed or out of order: '{line}'")
    left = sorted({s for s in SLOT.findall("\n".join(skeleton)) if s in reply})
    return problems + (["these slots are not filled in: " + " ".join(left)] if left else [])


def is_question(reply):
    """A question turn: one of the last 3 non-empty lines starts with "Next: waiting for your answer" (small models add a
    closing sentence), or a line starts with "Reply with " (the finishing menu). Such a reply is never checked against a
    report skeleton; the menu that `work.py menu` printed has its own check (menu_problems)."""
    lines = [l.strip() for l in str(reply or "").splitlines() if l.strip().strip("`")]
    return bool(lines) and (any(l.startswith("Next: waiting for your answer") for l in lines[-3:])
                            or any(l.startswith("Reply with ") for l in lines))


def read_entries(path):
    entries = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict):
                entries.append(entry)
    return entries


def form_reason(path, last):
    """The block reason when this turn's clear-coding report or finishing menu is due and the reply does not fill it in,
    else None. A question turn (is_question) is never blocked, except for a printed menu that is not shown as printed."""
    due = report_check(read_entries(path), "clear-coding")
    if not due or due["blocked"]:
        return None
    said, menu = last or due["last_text"], due["skill"] == "menu"
    if is_question(said) and not (menu and MENU in said):
        return None
    problems = (menu_problems if menu else form_problems)(due["skeleton"], said)
    if not problems:
        return None
    what = "the finishing menu, which tells the user what each option does" if menu else f"the report of clear-coding:{due['skill']}"
    return (f"{FORM} {AUTO}The last command of this turn printed {what}. Write your reply "
            "again: exactly the lines below, every <...> filled in, nothing before or after them. Problems: "
            + "; ".join(problems) + ".\n\n" + "\n".join(due["skeleton"]))


LEAK = re.compile(r"[|\uff5c]DSML[|\uff5c]|<[|\uff5c]tool[_\u2581]calls?|<(?:antml:)?invoke name=|<tool_call\b|</think>")
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
RAN = re.compile(r"`([^`\n]+)`[ \t]*(?:\([^)\n]*\)[ \t]*)?->(?![ \t]*[*_`\"]*not (?:run|proven))", re.I)  # "`<command>` -> <result>" in a report


def closing_text(entries):
    """The text of the last message if the model wrote it, else "": for a Stop event without last_assistant_message."""
    said = [e for e in entries if e.get("type") in MESSAGE_TYPES and not e.get("isMeta")][-1:]
    return texts((said[0].get("message") or {}).get("content")) if said and said[0]["type"] == "assistant" else ""


def unfinished_reason(entries, last):
    """The block reason when the turn ended without a real reply, else None. `entries` are read only when `last` is empty."""
    if not last.strip():
        last = closing_text(entries)
    if is_question(last):
        return None
    prose = re.sub(r"(?s)```.*?```|`[^`\n]*`", "", last)  # quoted code may hold any markup or language
    if not last.strip():
        what = "The turn ended with no visible reply"
    elif LEAK.search(prose):
        what = "The reply holds a tool call written as text, so that call did not run"
    elif last.rstrip("*_ \n").endswith((":", "\uff1a")):
        what = "The reply announces something and stops: no tool call followed it"
    elif len(CJK.findall(prose)) > 20:
        what = "The reply is not in English"
    else:
        return None
    return (f"clear-coding: the turn is not finished. {AUTO}{what}. Make the next tool call now, or, if the work is done or "
            "waits for the user, write the complete reply, in English unless the user asked for another language.")


NESTED = ("verification-before-completion", "update-docs", "explaining-clearly")  # skills that finishing opens on its way
MENU_REASON = (f"clear-coding: the finishing menu is missing. {AUTO}clear-coding:{FINISH} was opened in this turn, but the turn "
               "ended before its menu, so the user has nothing to choose from. Go on with its next step now, until your reply shows "
               "the menu that `work.py menu` printed, or the report of its step 12 if the tests fail. If the user told you to "
               "stop, send your last message again, unchanged.")


def menu_missing(entries, last):
    """True if finishing was opened in this turn, went on to a skill of NESTED (before that its step 1 may stop and say
    there is nothing to finish), and the turn ends without its menu, its report or a question."""
    is_open = went_on = shown = False
    for entry in entries:
        content = (entry.get("message") or {}).get("content") if entry.get("type") in MESSAGE_TYPES else None
        if user_typed(entry):
            is_open = False
        elif entry.get("type") == "assistant" and MENU in texts(content):
            is_open, shown = False, True  # opened again after its menu, it goes on with the user's choice
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict):
                continue
            out = texts(part.get("content"))
            if part.get("name") == "Skill":
                skill = str((part.get("input") or {}).get("skill")).rsplit(":", 1)[-1]
                is_open = not shown if skill == FINISH else is_open and skill in NESTED
                went_on = is_open and skill != FINISH
            elif "ERROR: " in out and "there is no menu" in out:  # printed by work.py menu
                is_open = False
            elif any(m.group(1, 2) == ("clear-coding", FINISH) for m in MARKER.finditer(out)):
                is_open = shown = False
    return is_open and went_on and "?" not in re.sub(r"(?s)```.*?```|`[^`\n]*`", "", last) and not is_question(last)


def plain(command):
    """A command with quotes dropped, paths cut to their file name and spaces joined, so `python3 "/a/work.py" x`
    matches `python3 work.py x`."""
    text = command.replace("\\\n", " ").replace("\\|", "|").replace('"', "").replace("'", "")  # `\|` is a pipe inside a table cell
    return " ".join(word.rstrip("/").rsplit("/", 1)[-1] for word in text.split())


SEPARATORS = ";&|()\n"


def simple_commands(command):
    """(program, arguments) of each simple command in a shell line, without flags, message texts, redirections,
    `VAR=x`, the interpreter and `cd`. A quoted message stays one word. Raises ValueError on unbalanced quotes."""
    lex = shlex.shlex(command.replace("\\\n", " ").replace("\\|", "|"), posix=True, punctuation_chars=SEPARATORS + "<>")
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    out, words, redirect = [], [], False
    for token in [*lex, ";"]:
        if token and set(token) <= set(SEPARATORS + "<>"):
            if "<" in token or ">" in token:
                redirect = True
                if words and words[-1].isdigit():  # the 2 of 2>&1
                    words.pop()
                continue
            while words and re.match(r"\w+=", words[0]):
                words = words[1:]
            if words and INTERPRETER.match(words[0]):
                words = words[1:]
                while len(words) > 1 and words[0].startswith("-") and words[0] not in ("-m", "-c"):  # python3 -u run.py
                    words = words[2:] if words[0] in ("-W", "-X") else words[1:]
                words = words[1:] if words[:1] == ["-m"] else words
            if words and words[0] != "cd":
                args, skip = [], False
                for word in words[1:]:
                    if skip:
                        skip = False
                    elif re.fullmatch(r"-[a-z]*m|--message", word) or (words[0] == "git" and word in ("-C", "-c")):
                        skip = True
                    elif not word.startswith("-"):
                        args.append(word)
                out.append((words[0].removesuffix(".py"), args))
            words, redirect = [], False
        elif redirect:
            redirect = False
        else:
            words.append(token.rstrip("/").rsplit("/", 1)[-1])
    return out


# `W=/x/work.py` and its uses `$W`, `"$W"`, `${W}`. A value with `$` in it is left alone; the length cap bounds growth.
ASSIGNED = re.compile(r"""(?<![^\s;&|(])(\w+)=(["'])?((?(2)[^"'$`]{0,300}|[^\s;&|()<>"'$`]{0,300}))(?(2)\2)(?![^\s;&|)])""")
USED = re.compile(r"\$(\{)?(\w+)(?(1)\})")


def expanded(command):
    """The command with the variables it sets itself put in."""
    values = {name: value for name, _, value in ASSIGNED.findall(command)}
    return USED.sub(lambda m: values.get(m[2], m[0]), command)


def was_run(claim, ran):
    """True if one Bash command holds, for every simple command of the claim, the same program, subcommand and main
    argument. Flags, message texts and `&&` parts the report left out do not matter. When in doubt: True."""
    claim = re.sub(r"<([^<>\s]+\.py)>", r"\1", claim)  # a report shortens a script's path to `<work.py>`
    ran = [*ran, *map(expanded, ran)]
    if any(plain(claim) in plain(r) for r in ran):
        return True
    try:
        wanted = simple_commands(claim)
    except ValueError:
        return True
    for command in ran:
        try:
            have = simple_commands(command)
        except ValueError:  # an apostrophe in a comment or heredoc: look for the words instead
            if all(w in plain(command) for program, args in wanted for w in (program, *args[:2])):
                return True
            continue
        if all(any(p == program and set(args[:2]) <= set(a) for p, a in have)
               for program, args in wanted):
            return True
    return False


def bash_commands(entries):
    for entry in entries:
        message = entry.get("message")
        content = message.get("content") if entry.get("type") in MESSAGE_TYPES and isinstance(message, dict) else None
        for part in content if isinstance(content, list) else []:
            if isinstance(part, dict) and part.get("name") == "Bash":
                yield str((part.get("input") or {}).get("command", ""))


def not_run_reason(path, entries, last):
    """The block reason when a due report gives a result for a command that no Bash call of this session or its
    subagents holds, else None. It cannot see a command that ran and was left out."""
    if is_question(last) or not report_check(entries, "clear-coding"):
        return None
    claimed = set(RAN.findall(last))
    if not claimed:
        return None
    ran = list(bash_commands(entries))
    # Claude Code keeps each subagent's calls in <session>/subagents/**/agent-*.jsonl, not in the session file.
    for sub in Path(path).with_suffix("").glob("subagents/**/agent-*.jsonl"):
        ran += bash_commands(read_entries(sub))
    missing = sorted(c for c in claimed if not was_run(c, ran))
    if not missing:
        return None
    return (f"clear-coding: the report gives a result for commands that were not run in this session. {AUTO}Not run: "
            + "; ".join(f"`{c}`" for c in missing) + ". Send the report again: copy each command exactly as you "
            "ran it. If one ran in an earlier session, keep its line and add that. If it never ran, write `not run` "
            "as its result. Run no command for this.")


def quiet(check, *args):
    """A bug or an odd transcript in a reply check must never trap a session."""
    try:
        return check(*args)
    except Exception:
        return None


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": reason}}))


def main(mode):
    event = json.load(sys.stdin)
    if mode == "approval":
        command = (event.get("tool_input") or {}).get("command", "")
        if files := quiet(cat_numbered_files, command):
            decide("deny", "`cat -n` numbers lines on across files, so every line number after the first file is wrong. Run "
                           f'this instead, which prints path:line:text with each file numbered on its own: grep -n "" {files}')
        elif quiet(deletes_kept_branch, command, event.get("transcript_path")):
            decide("deny", f"{AUTO}Nothing of this command ran. It deletes a branch, and clear-coding:{FINISH} keeps every branch "
                           "until the user types the word discard. Run the command again without the branch deletion, or go "
                           "on with the next step if nothing else is left of it. If the user did ask for the deletion, ask "
                           "them to reply with the word discard.")
        elif GATED.search(command) and not skips_approval(command) and os.environ.get("CLEAR_CODING_GATE") != "off":
            decide("ask", "This marks the spec approved. Only confirm if you (the user) approved it in this conversation.")
    elif mode == "subagent":
        core = Path(__file__).resolve().parent.parent / "core.md"
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "SubagentStart",
            "additionalContext": SUBAGENT + core.read_text(encoding="utf-8"),
        }}))
    elif mode == "stop":
        if os.environ.get("CLEAR_CODING_REPLY_CHECKS") == "off":  # an env value, so the model cannot switch it off
            return 0
        running = event.get("background_tasks") or []
        if event.get("hook_event_name") == "SubagentStop":
            # The list holds the whole session's agents and workflows, this one too: only other kinds are its own work.
            waits = any(not isinstance(t, dict) or t.get("type") not in ("subagent", "workflow") for t in running)
            said = str(event.get("last_assistant_message") or "")  # empty can be a delivered report there: not judged
            if event.get("agent_type") and said.strip() and not event.get("stop_hook_active") and not waits \
                    and (reason := quiet(unfinished_reason, [], said)):
                print(json.dumps({"decision": "block", "reason": reason}))
            return 0
        path = event.get("transcript_path")
        last = str(event.get("last_assistant_message") or "")  # the transcript file can lag behind
        if event.get("stop_hook_active") or not path or not Path(path).is_file():
            return 0
        unfinished = not_run = None
        entries = read_entries(path)
        if not running and "last_assistant_message" in event:
            unfinished = quiet(unfinished_reason, entries, last)
            not_run = quiet(not_run_reason, path, entries, last or "")
        form = None if unfinished else form_reason(path, last)
        # One block, one instruction: no nudge beside a "send the reply again" reason, after a question or after a choice.
        shown = last if last.strip() else quiet(closing_text, entries) or ""  # the reply, also when the event has none
        nudge = not (form or not_run or MENU in shown or is_question(shown) or OPTION_LINE.search(shown)) and needs_nudge(path)
        stalled = not running and quiet(menu_missing, entries, shown)
        reasons = [REASON] if nudge else [MENU_REASON] if stalled else [r for r in (unfinished or form, not_run) if r]  # the first two replace the rest
        if reasons:
            print(json.dumps({"decision": "block", "reason": "\n\n".join(reasons)}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
