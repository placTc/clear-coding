"""Tests for the plugin hooks: plugins/clear-coding/hooks/gate.py and plugins/brain/hooks/gate.py.

Run: cd <repo> && python3 -m unittest discover -s tests -v
Each hook runs as a subprocess with the event JSON on stdin, the way Claude Code calls it.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGINS = Path(__file__).resolve().parent.parent / "plugins"
CC_GATE = PLUGINS / "clear-coding" / "hooks" / "gate.py"
KB_GATE = PLUGINS / "brain" / "hooks" / "gate.py"
CORE = PLUGINS / "clear-coding" / "core.md"
# Eval sessions set CLEAR_CODING_GATE=off; the gate must be on unless a test turns it off.
ENV = {k: v for k, v in os.environ.items() if k != "CLEAR_CODING_GATE"}


def run_hook(script, *args, event, env=None):
    p = subprocess.run([sys.executable, str(script), *args], input=json.dumps(event), capture_output=True,
                       text=True, env=ENV | (env or {}))
    assert p.returncode == 0, p.stdout + p.stderr
    return p.stdout


def bash(command):
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}


class GateTest(unittest.TestCase):
    """Shared checks for an approval gate; subclasses set the script, its args and the commands."""
    script, args, gated, other = None, (), (), ()

    def assert_asks(self, out):
        hook = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(hook["hookEventName"], "PreToolUse")
        self.assertEqual(hook["permissionDecision"], "ask")
        self.assertTrue(hook["permissionDecisionReason"].strip())

    def run_gate(self, command, env=None):
        return run_hook(self.script, *self.args, event=bash(command), env=env)

    def test_asks_for_gated_commands(self):
        for command in self.gated:
            with self.subTest(command=command):
                self.assert_asks(self.run_gate(command))

    def test_silent_for_other_commands(self):
        for command in self.other:
            with self.subTest(command=command):
                self.assertEqual(self.run_gate(command), "")
        self.assertEqual(run_hook(self.script, *self.args, event={"hook_event_name": "PreToolUse"}), "")

    def test_silent_when_gate_is_off(self):
        for command in self.gated:
            with self.subTest(command=command):
                self.assertEqual(self.run_gate(command, env={"CLEAR_CODING_GATE": "off"}), "")


class ClearCodingApprovalTest(GateTest):
    script, args = CC_GATE, ("approval",)
    gated = ('python3 "/home/u/.claude/plugins/clear-coding/scripts/work.py" approve-spec work/specs/2026-01-01-a.md',
             "cd /repo && python3 work.py approve-spec work/specs/a.md",
             "python3 work.py \\\n  approve-spec work/specs/a.md",
             'W=/p/work.py\npython3 "$W" approve-spec work/specs/a.md')
    other = ("python3 work.py check work/plans/a.md", "python3 work.py new-spec --title approve",
             "echo approve-spec", "git status")


class KbAcceptTest(GateTest):
    script = KB_GATE
    gated = ('python3 "/home/u/.claude/plugins/brain/scripts/brain.py" accept billing-0003',
             "cd /repo && python3 brain.py accept 0007",
             "python3 brain.py \\\n  accept 0007",
             'K=/p/brain.py\npython3 "$K" accept 0007')
    other = ("python3 brain.py lint", "python3 brain.py decisions --product billing", "echo accept", "git status")


class SubagentContextTest(unittest.TestCase):
    def test_additional_context_is_core_md(self):
        out = run_hook(CC_GATE, "subagent", event={"hook_event_name": "SubagentStart", "agent_type": "general-purpose"})
        hook = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(hook["hookEventName"], "SubagentStart")
        self.assertEqual(hook["additionalContext"], CORE.read_text(encoding="utf-8"))


SET_CMD = 'python3 "/p/clear-coding/scripts/work.py" set work/plans/2026-01-01-a.md 2 done'
PLAN_DONE_OUT = "Task 2: status = done\nAll tasks done: plan status = done."


def use(tool_id, name, tool_input):
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}]}}


def result(tool_id, text):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tool_id, "content": text}]}}


def plan_done(tool_id="t1"):
    return [use(tool_id, "Bash", {"command": SET_CMD}), result(tool_id, PLAN_DONE_OUT)]


def nudge():
    return {"type": "user", "message": {"content": "Stop hook feedback:\nclear-coding: the plan run is not finished. ..."}}


class StopNudgeTest(unittest.TestCase):
    """gate.py stop: send the model on after a finished plan until the finishing skill is opened."""

    def run_stop(self, lines, active=False, raw="", last=""):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.jsonl"
            path.write_text(raw + "".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
            return run_hook(CC_GATE, "stop", event={"hook_event_name": "Stop", "transcript_path": str(path),
                                                    "stop_hook_active": active, "last_assistant_message": last})

    def test_silent_when_the_last_message_shows_the_menu_before_the_transcript_has_it(self):
        self.assertEqual(self.run_stop(plan_done(), last="4. Discard\n\nReply with 1, 2, 3 or 4."), "")

    def assert_blocks(self, out):
        decision = json.loads(out)
        self.assertEqual(decision["decision"], "block")
        self.assertIn("clear-coding:finishing-a-development-branch", decision["reason"])

    def test_blocks_after_plan_done_without_finishing(self):
        self.assert_blocks(self.run_stop(plan_done(), raw="not json\n{}\n"))

    def test_silent_once_the_finishing_menu_was_shown(self):
        menu = {"type": "assistant", "message": {"content": [{"type": "text", "text": "4. Discard\n\nReply with 1, 2, 3 or 4."}]}}
        self.assertEqual(self.run_stop(plan_done() + [menu]), "")

    def test_blocks_when_finishing_was_opened_but_its_menu_not_shown(self):
        finish = use("t2", "Skill", {"skill": "clear-coding:finishing-a-development-branch"})
        skill_file = {"type": "user", "message": {"content": [{"type": "text", "text": "...Reply with 1, 2, 3 or 4."}]}}
        self.assert_blocks(self.run_stop(plan_done() + [finish, skill_file]))

    def test_silent_when_already_continuing_from_a_stop_hook(self):
        self.assertEqual(self.run_stop(plan_done(), active=True), "")

    def test_silent_without_a_finished_plan(self):
        cat = [use("t1", "Bash", {"command": "cat work.py | grep set"}), result("t1", PLAN_DONE_OUT)]
        not_done = [use("t2", "Bash", {"command": SET_CMD}), result("t2", "Task 2: status = done")]
        self.assertEqual(self.run_stop(cat + not_done), "")
        self.assertEqual(run_hook(CC_GATE, "stop", event={"hook_event_name": "Stop"}), "")

    def test_stops_nudging_after_three_nudges_until_the_next_finished_plan(self):
        self.assert_blocks(self.run_stop(plan_done() + [nudge(), nudge()]))
        self.assertEqual(self.run_stop(plan_done() + [nudge(), nudge(), nudge()]), "")
        self.assert_blocks(self.run_stop(plan_done() + [nudge(), nudge(), nudge()] + plan_done("t9")))


del GateTest  # the base class has no script; only its subclasses run

if __name__ == "__main__":
    unittest.main()
