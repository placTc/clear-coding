#!/usr/bin/env python3
"""Hook helper for the clear-coding plugin.

  gate.py approval   PreToolUse(Bash): make a person confirm spec approval (the brain plugin gates ADR acceptance).
  gate.py subagent   SubagentStart: give every subagent the always-on rules in core.md.
  gate.py stop       Stop: if a plan run finished in this session but the finishing menu was not shown, send the
                     model on to the next step instead of ending the turn (small models stall between skills).

The approval gate turns "the model must wait for the user" into a real confirmation prompt.
In headless runs (claude -p) nobody can confirm, so the command is denied.
Eval runs set CLEAR_CODING_GATE=off for the whole session; a command cannot switch it off itself.
The stop nudge does not depend on CLEAR_CODING_GATE, so evals exercise it.
"""
import json
import os
import re
import sys
from pathlib import Path

GATED = re.compile(r"work\.py\b.*\bapprove-spec\b", re.S)  # re.S: multi-line commands must not slip past
WORK_SET = re.compile(r"work\.py[\"']?\s+set\s")  # `work.py set <plan> <n> <status>`, not a cat or grep of work.py
PLAN_DONE = "All tasks done: plan status = done."  # printed by `work.py set` when the plan's last task is done
FINISH = "finishing-a-development-branch"
MENU = "Reply with 1, 2, 3 or 4."  # the last line of the finishing menu (finishing-a-development-branch step 5)
NUDGE = "clear-coding: the plan run is not finished."
MAX_NUDGES = 3  # per finished plan: a real Stop-and-ask question costs one nudge, so a stuck session is not nagged forever
REASON = (f"{NUDGE} A plan's last task was set done in this session, but the menu of clear-coding:{FINISH} was not "
          "shown after it. If your last message asks the user a question that a skill told you to ask, or the user told "
          "you to stop, end your turn now and add nothing. Otherwise go on now: if clear-coding:" + FINISH + " is open, "
          "do its next step until its menu is shown; else open the first skill of this list that has not run "
          "since the plan's last task was set done (never run one twice): clear-coding:verification-before-"
          "completion, clear-coding:requesting-code-review (with clear-coding:receiving-code-review for its critical "
          f"and important findings), clear-coding:{FINISH}.")


def needs_nudge(path):
    """True if a `work.py set` call printed PLAN_DONE, the model wrote no finishing MENU after it, and fewer than
    MAX_NUDGES nudges were sent since. Claude Code records each nudge as a user message holding the reason."""
    sets, is_open, nudges = set(), False, 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                entry = json.loads(line)
                content = entry["message"]["content"]
            except (ValueError, KeyError, TypeError):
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
                    tool_input = part.get("input") or {}
                    if part.get("name") == "Bash" and WORK_SET.search(str(tool_input.get("command", ""))):
                        sets.add(part.get("id"))
                elif part.get("type") == "tool_result" and part.get("tool_use_id") in sets \
                        and PLAN_DONE in json.dumps(part.get("content")):
                    is_open, nudges = True, 0
    return is_open and nudges < MAX_NUDGES


def main(mode):
    event = json.load(sys.stdin)
    if mode == "approval":
        command = (event.get("tool_input") or {}).get("command", "")
        if GATED.search(command) and os.environ.get("CLEAR_CODING_GATE") != "off":
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": "This marks the spec approved. "
                                            "Only confirm if you (the user) approved it in this conversation.",
            }}))
    elif mode == "subagent":
        core = Path(__file__).resolve().parent.parent / "core.md"
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "SubagentStart",
            "additionalContext": core.read_text(encoding="utf-8"),
        }}))
    elif mode == "stop":
        path = event.get("transcript_path")
        shown = MENU in str(event.get("last_assistant_message") or "")  # the transcript file can lag behind
        if not event.get("stop_hook_active") and not shown and path and Path(path).is_file() and needs_nudge(path):
            print(json.dumps({"decision": "block", "reason": REASON}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
