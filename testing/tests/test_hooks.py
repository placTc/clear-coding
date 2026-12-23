"""Tests for the plugin hook plugins/clear-coding/hooks/gate.py.

Run: cd <repo> && python3 -m unittest discover -s testing/tests -v
Each hook runs as a subprocess with the event JSON on stdin, the way Claude Code calls it.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

PLUGINS = Path(__file__).resolve().parents[2] / "plugins"
CC_GATE = PLUGINS / "clear-coding" / "hooks" / "gate.py"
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


WORK = '/home/u/.claude/plugins/clear-coding/scripts/work.py'
FEATURE_PATH = ".brain/kb/kb/products/p/features/2026-01-01-demo.md"


class CatNumberTest(unittest.TestCase):
    """`cat -n` on several files numbers across them, so it is refused with `grep -n ""`."""

    def gate(self, command, env=None):
        return run_hook(CC_GATE, "approval", event=bash(command), env=env)

    def test_denies_cat_n_on_several_files(self):
        for command, files in (
                ("cat -n a.py b.py", "a.py b.py"),
                ("cat -n README.md shop/cli.py tests/test_cli.py", "README.md shop/cli.py tests/test_cli.py"),
                ("cd x && cat -n a.py b.py | head -50", "a.py b.py"),
                ("cat -An a b", "a b"),
                ('cat -n "my file.py" b.py', '"my file.py" b.py')):
            for env in (None, {"CLEAR_CODING_GATE": "off"}):
                with self.subTest(command=command, env=env):
                    hook = json.loads(self.gate(command, env))["hookSpecificOutput"]
                    self.assertEqual(hook["permissionDecision"], "deny")
                    self.assertIn(f'grep -n "" {files}', hook["permissionDecisionReason"])

    def test_allows_other_commands(self):
        for command in ("cat -n a.py", "cat a.py b.py", "cat -n a.py 2>/dev/null", "cat -n a.py; cat b.py c.py",
                        'cat -n "my file.py"', "cat -n a.py | grep x", "cat -n a.py && cat -n b.py",
                        "cat -n work/plans/*.md", "cat -n a.py > out.txt", 'echo "cat -n a b"', "",
                        "cat --show-ends a b", "cat -n a.py # b.py", "cat -n a.py\nls b c",
                        "cat > x <<EOF\ncat -n a b\nEOF", 'git commit -m "x\ncat -n a b\ny"', "printf 'x; cat -n a b; y'", "cat -n a.py $(ls b)", 'cat -n "a b'):
            with self.subTest(command=command):
                self.assertEqual(self.gate(command), "")

    def test_long_argument_is_fast(self):
        long = "a" * 50_000
        for command in ("cat -" + "n" * 50_000 + "! a b", f"cat -n {long}", f'cat -n "{long}', f"cat -n a {long}'", "cat -n " + '\\"' * 25_000):
            start = time.monotonic()
            self.gate(command)
            self.assertLess(time.monotonic() - start, 5)


class ApprovalSkipTest(unittest.TestCase):
    """The gate skips only a command that work.py refuses (Brain's gate asks for `accept` instead)."""

    def gate(self, command):
        return run_hook(CC_GATE, "approval", event=bash(command))

    def asks(self, command):
        self.assertEqual(json.loads(self.gate(command))["hookSpecificOutput"]["permissionDecision"], "ask", command)

    def test_gate_skips_feature_path(self):
        for command in (f"python3 {WORK} approve-spec {FEATURE_PATH}", f'python3 "{WORK}" approve-spec {FEATURE_PATH}',
                        f"{WORK} approve-spec /r/{FEATURE_PATH}"):
            with self.subTest(command=command):
                self.assertEqual(self.gate(command), "")

    def test_reply_checks_can_be_switched_off_but_not_the_approval_question(self):
        off = {"CLEAR_CODING_REPLY_CHECKS": "off"}
        event = {"hook_event_name": "SubagentStop", "agent_type": "x", "last_assistant_message": "Now I will run the tests:"}
        self.assertIn('"block"', run_hook(CC_GATE, "stop", event=event))
        self.assertEqual(run_hook(CC_GATE, "stop", event=event, env=off), "")
        self.assertIn('"ask"', run_hook(CC_GATE, "approval", event=bash(f"{WORK} approve-spec work/specs/a.md"), env=off))

    def test_gate_asks_for_work_specs_path(self):
        self.asks(f"python3 {WORK} approve-spec work/specs/2026-01-01-a.md")

    def test_gate_asks_when_path_has_dotdot(self):
        self.asks(f"python3 {WORK} approve-spec .brain/kb/../../work/specs/a.md")

    def test_gate_asks_when_feature_path_is_only_in_a_comment(self):
        self.asks(f"python3 {WORK} approve-spec work/specs/x.md # .brain/kb/")

    def test_gate_asks_on_two_approve_specs(self):
        self.asks(f"python3 {WORK} approve-spec {FEATURE_PATH} approve-spec work/specs/x.md")

    def test_gate_asks_when_command_does_not_parse(self):
        self.asks(f"python3 {WORK} approve-spec '{FEATURE_PATH}")

    def test_gate_asks_when_token_has_shell_expansion(self):
        self.asks(f'python3 {WORK} approve-spec "${{X%.brain/kb/}}"')

    def test_gate_asks_for_xargs_replacement(self):
        self.asks(f"echo work/specs/x.md | xargs -I.brain/kb/ python3 {WORK} approve-spec .brain/kb/")

    def test_gate_asks_when_commands_are_chained(self):
        self.asks(f"cd /r && python3 {WORK} approve-spec {FEATURE_PATH}")


class SubagentContextTest(unittest.TestCase):
    def test_additional_context_is_core_md(self):
        out = run_hook(CC_GATE, "subagent", event={"hook_event_name": "SubagentStart", "agent_type": "general-purpose"})
        hook = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(hook["hookEventName"], "SubagentStart")
        self.assertTrue(hook["additionalContext"].endswith(CORE.read_text(encoding="utf-8")))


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

    def test_silent_when_a_sentence_follows_the_waiting_line(self):  # cc-release4 run ep1
        asked = "1) keep 2) raise\nNext: waiting for your answer, then step 8\n```\n\nAfter your answers I'll apply the fixes."
        self.assertEqual(self.run_stop(plan_done(), last=asked), "")
        self.assert_blocks(self.run_stop(plan_done(), last=asked + "\nDone.\nAll fixed.\nBranch kept."))

    def test_blocks_when_work_py_was_called_through_a_variable(self):  # runs fc1 and e1
        for command in ('W="/p/scripts/work.py"; python3 "$W" set work/plans/a.md 2 done', "cd /r && python3 $W set a.md 2 done"):
            with self.subTest(command=command):
                self.assert_blocks(self.run_stop([use("t1", "Bash", {"command": command}), result("t1", PLAN_DONE_OUT)],
                                                 last="The branch stays as it is."))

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
        source = '582:        print("All tasks done: plan status = done.")'  # the line as grep or cat shows it in work.py
        cat = [use("t1", "Bash", {"command": "grep -n done work.py"}), result("t1", source)]
        not_done = [use("t2", "Bash", {"command": SET_CMD}), result("t2", "Task 2: status = done")]
        self.assertEqual(self.run_stop(cat + not_done, last="Done."), "")
        self.assertEqual(run_hook(CC_GATE, "stop", event={"hook_event_name": "Stop"}), "")

    def test_stops_nudging_after_three_nudges_until_the_next_finished_plan(self):
        self.assert_blocks(self.run_stop(plan_done() + [nudge(), nudge()]))
        self.assertEqual(self.run_stop(plan_done() + [nudge(), nudge(), nudge()], last="Done."), "")
        self.assert_blocks(self.run_stop(plan_done() + [nudge(), nudge(), nudge()] + plan_done("t9")))


MARKER = ("== clear-coding report test-driven-development: your reply is exactly the lines below, "
          "with every <...> filled in ==")
SKELETON = "Result: <one sentence>\nFiles changed (git status --short):\n M a.py\nNotes: <one line | none>\nNext: <step | nothing>"
FILLED = "Result: The discount works.\nFiles changed (git status --short):\n M a.py\nNotes: none\nNext: nothing"


END = "== end of clear-coding report: your reply ends with the line above =="


def report(tool_id="r1", plugin="clear-coding", skeleton=SKELETON):
    marker = MARKER.replace("clear-coding", plugin)
    cmd = 'python3 "/p/scripts/work.py" report test-driven-development; echo "EXIT CODE: $?"'
    return [use(tool_id, "Bash", {"command": cmd}), result(tool_id, f"{marker}\n{skeleton}\n{END}\nEXIT CODE: 0\n")]


def say(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


def user(text):
    return {"type": "user", "message": {"content": text}}


MENU_TEXT = "Branch feature/x: 2 commits ahead of main. Tests: `t` -> OK.\n\n4. Discard it.\n\nReply with 1, 2, 3 or 4."
SKILL_BODY = {"type": "user", "isMeta": True, "message": {"content": [{"type": "text", "text": "Only after `discard`."}]}}
OPENED = use("s1", "Skill", {"skill": "clear-coding:finishing-a-development-branch"})
FINISHED = [use("f1", "Bash", {"command": "work.py report"}), result(
    "f1", "== clear-coding report finishing-a-development-branch: your reply is exactly the lines below, "
          "with every <...> filled in ==\nResult: <x>\n")]


class KeptBranchTest(unittest.TestCase):
    """gate.py approval: while finishing is open a branch is deleted only when the user typed `discard`."""
    DELETE = 'git -C "/r/main" worktree remove "/r/wt"; git -C "/r/main" branch -D feature/x; echo "EXIT CODE: $?"'

    def gate(self, command, lines, env=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.jsonl"
            path.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
            return run_hook(CC_GATE, "approval", event=bash(command) | {"transcript_path": str(path)}, env=env)

    def test_refuses_to_delete_a_branch_while_finishing(self):
        kept = [user("discard the old idea, finish this"), SKILL_BODY, say(MENU_TEXT), user("1"), SKILL_BODY]
        for command in (self.DELETE, "git branch -d feature/x", "git branch --delete --force feature/x",
                        'B=feature/x; git branch -D "$B"', "cd /r && git branch -D other 'feature/x'",
                        "git -c a.b=c -C '/my repo' branch -D feature/x", "git checkout main\ngit branch -Dq feature/x"):
            for env in (None, {"CLEAR_CODING_GATE": "off"}):
                with self.subTest(command=command, env=env):
                    hook = json.loads(self.gate(command, kept, env))["hookSpecificOutput"]
                    self.assertEqual(hook["permissionDecision"], "deny")
                    self.assertIn("Nothing of this command ran", hook["permissionDecisionReason"])
        for lines in ([say(MENU_TEXT)], [say(MENU_TEXT), user("4")], [*FINISHED, *kept],
                      [say(MENU_TEXT), user("discard"), say(MENU_TEXT), user("1")],
                      [user("finish"), OPENED, SKILL_BODY, say("Moving on to step 3."), user("1")],  # no menu was shown
                      [say(MENU_TEXT), user("1, but don't delete the branch")], [say(MENU_TEXT), user("1, then delete it")],
                      [OPENED, say("1. Merge it\n4. Discard it\nWhich one?"), user("1"), OPENED],
                      [OPENED, {"type": "user", "message": "x"}, {"type": "user", "message": {"content": ["x", None]}}]):  # odd entries
            with self.subTest(lines=lines):
                self.assertIn("deny", self.gate(self.DELETE, lines))

    def test_a_deletion_the_user_wants_passes(self):
        for lines in ([say(MENU_TEXT), user("4"), say("Type discard."), user("Discard")],
                      [say(MENU_TEXT), user([{"type": "text", "text": "4, discard"}])],
                      [OPENED, say(MENU_TEXT), user("4"), say("Type discard."), user("discard"), OPENED, SKILL_BODY],
                      [say(MENU_TEXT), user("1"), *FINISHED, say("Result: x"), user("get rid of it now")],
                      [user("clean up my branches")], [SKILL_BODY, user("finish")],
                      [use("s2", "Skill", {"skill": "clear-coding:brainstorming"}), user("ok")], []):
            with self.subTest(lines=lines):
                self.assertEqual(self.gate(self.DELETE, lines), "")

    def test_other_commands_and_events_without_a_transcript_pass(self):
        for command in ("git branch --list feature/x", "git branch feature/x abc123",
                        '[ -d "/r/wt/.brain/kb" ]; git branch --list feature/x', "git branch --show-current; ls -d feature/x",
                        'git commit -m "git branch -D feature/x"', "echo 'git branch -D feature/x'",
                        "cat > n <<EOF\ngit branch -D feature/x\nEOF", "git merge feature/x"):
            with self.subTest(command=command):
                self.assertEqual(self.gate(command, [say(MENU_TEXT), user("1")]), "")
        for extra in ({}, {"transcript_path": "/no/such/file"}, {"transcript_path": None}):
            with self.subTest(extra=extra):
                self.assertEqual(run_hook(CC_GATE, "approval", event=bash(self.DELETE) | extra), "")

    def test_long_command_is_fast(self):
        for command in ("git branch " * 5_000, "git -C " + "a" * 50_000, "git" + " -c a" * 12_000 + " x",
                        "git branch" + " -a" * 16_000, "git branch -D 'x' " * 3_000):
            start = time.monotonic()
            self.gate(command, [say(MENU_TEXT), user("1")])
            self.assertLess(time.monotonic() - start, 5)


MENU_LINES = ["Branch feature/x: 2 commits ahead of main. Tests: `<test command>` -> <summary line>.",
              "Not committed: notes.md (new file). Options 1 and 2 do not include these.",
              "Worktree: /r/wt. Options 1 and 4 also remove this folder, and option 2 does if the push works.", "",
              "What should I do with this branch?", "1. Merge it into main here, on this machine. The branch is kept.",
              "4. Discard it: delete the branch and its 2 commits for good. You must type the word discard.", "",
              "Reply with 1, 2, 3 or 4."]
PRINTED = [use("m1", "Bash", {"command": "python3 work.py menu"}), result("m1", "\n".join([*MENU_LINES, "EXIT CODE: 0"]))]
MENU_REPLY = "\n".join(MENU_LINES).replace("<test command>", "make test").replace("<summary line>", "12 passed")


class MenuTest(unittest.TestCase):
    """gate.py stop: the menu that `work.py menu` printed reaches the user, and finishing does not end without one."""
    run_stop = StopNudgeTest.run_stop

    def reason(self, lines, last):
        out = self.run_stop([user("finish the branch"), *lines, say(last)], last=last)
        return json.loads(out)["reason"] if out else ""

    def test_the_printed_menu_passes_also_with_a_sentence_before_it_or_other_markup(self):
        for last in (MENU_REPLY, "Heads-up: the docs step published a file.\n\n" + MENU_REPLY, f"```\n{MENU_REPLY}\n```",
                     MENU_REPLY.replace("Branch feature/x: 2 commits", "Branch: feature/x, 2 commits"),
                     MENU_REPLY.replace("feature/x", "`feature/x`").replace("Worktree:", "**Worktree:**").replace("\n\n", "\n")):
            with self.subTest(last=last):
                self.assertEqual(self.reason(PRINTED, last), "")

    def test_a_changed_menu_is_sent_back_with_the_lines(self):
        for last in (MENU_REPLY.replace(MENU_LINES[2] + "\n", ""), MENU_REPLY.replace("Not committed: notes.md (new file). ", ""),
                     MENU_REPLY.replace("2 commits ahead", "3 commits ahead"), "\n".join(MENU_LINES),
                     "The branch is ready.\n\nReply with 1, 2, 3 or 4.", "The branch is ready and all tests pass."):
            with self.subTest(last=last):
                reason = self.reason(PRINTED, last)
                self.assertIn(MENU_LINES[2], reason)
                self.assertIn("finishing menu", reason)
        blocked = [*PRINTED, say("Ready."), user("Stop hook feedback:\nclear-coding: your reply is not the report skeleton filled in. ...")]
        self.assertEqual(self.reason(blocked, "Ready."), "")  # once per turn
        self.assertEqual(self.reason([*PRINTED, say(MENU_REPLY), user("3")], "Kept."), "")  # an earlier turn's menu
        self.assertEqual(self.reason(PRINTED, "Which base?\nNext: waiting for your answer, then step 1"), "")

    def test_the_menu_does_not_lift_the_branch_check(self):
        self.assertIn("deny", KeptBranchTest.gate(self, KeptBranchTest.DELETE, [OPENED, *PRINTED, say(MENU_REPLY), user("1")]))

    def test_finishing_that_ends_without_its_menu_is_sent_on(self):
        nested = [use("s2", "Skill", {"skill": "clear-coding:verification-before-completion"}),
                  use("s3", "Skill", {"skill": "brain:update-docs"})]
        for lines in ([OPENED, nested[0]], [OPENED, SKILL_BODY, *nested]):
            with self.subTest(lines=lines):
                self.assertIn("finishing menu is missing", self.reason(lines, "Step 2 is done and I am moving on to its step 3."))

    def test_a_question_after_a_failed_kb_publish_passes(self):
        error = "ERROR: publish: git fetch failed: no route. Fix: check the network, then run brain publish again."
        lines = [OPENED, *PRINTED, say(MENU_REPLY), user("1"),
                 use("p1", "Bash", {"command": 'work.py brain publish; echo "EXIT CODE: $?"'}),
                 result("p1", f"{error}\nEXIT CODE: 1\n")]
        reply = (f"The KB publish failed, so nothing was merged.\n\n{error}\n\nWhat should I do?\n"
                 "- Fix the error, then reply `1` and I try again (recommended).\n"
                 "- Reply `go on` and I merge without these docs.\n\nNext: waiting for your answer, then step 6")
        self.assertEqual(self.reason(lines, reply), "")

    def test_finishing_may_end_with_a_menu_a_question_a_report_or_another_skill(self):
        other = use("s2", "Skill", {"skill": "clear-coding:requesting-code-review"})
        no_menu = [use("m2", "Bash", {"command": "work.py menu"}), result("m2", "ERROR: nothing to finish, so there is no menu. ...")]
        for lines, last in (([OPENED], "feature/x has nothing that main does not have."),  # its step 1 stops here
                            ([OPENED], MENU_REPLY), ([OPENED], "The branch is on main. Which branch do you mean?"),
                            ([OPENED], "Tests: UNKNOWN\nNext: waiting for your answer, then step 2"),
                            ([OPENED, *FINISHED], "Result: x"), ([OPENED, other], "Not ready: 1 critical finding."),
                            ([OPENED, *no_menu], "The branch has nothing that main does not have."),
                            ([OPENED, say(MENU_REPLY), user("4"), OPENED], "This deletes 2 commits. Type discard to confirm."),
                            ([OPENED, say("Which one?"), user("never mind")], "OK, I stopped."), ([], "Done.")):
            with self.subTest(lines=lines, last=last):
                self.assertNotIn("finishing menu", self.reason(lines, last))


class ReportFormTest(unittest.TestCase):
    """gate.py stop: when `work.py report` was this turn's last command, the reply must be its skeleton filled in."""
    run_stop = StopNudgeTest.run_stop

    def assert_form_block(self, out, skeleton=SKELETON):
        reason = json.loads(out)["reason"]
        self.assertIn("not the report skeleton", reason)
        self.assertIn(skeleton.splitlines()[-1], reason)  # the reason repeats the skeleton
        return reason

    def test_due_and_the_reply_fills_the_skeleton(self):
        self.assertEqual(self.run_stop([user("add a discount")] + report(), last=FILLED), "")
        self.assertEqual(self.run_stop([user("go")] + report() + [say(FILLED)]), "")  # falls back to the transcript
        self.assertEqual(self.run_stop(report(), last="```\n" + FILLED + "\n```"), "")

    def test_fails_on_a_preamble_a_missing_label_or_a_slot_left(self):
        reason = self.assert_form_block(self.run_stop(report(), last="Done!\n\n" + FILLED))
        self.assertIn("must start with 'Result:'", reason)
        reason = self.assert_form_block(self.run_stop(report(), last=FILLED.replace("Notes: none\n", "")))
        self.assertIn("missing or out of order: 'Notes:'", reason)
        reason = self.assert_form_block(self.run_stop(report(), last=FILLED.replace("Next: nothing", "Next: <step | nothing>")))
        self.assertIn("<step | nothing>", reason)
        self.assert_form_block(self.run_stop(report(), last="**Result:** ok\n" + FILLED[FILLED.index("\n") + 1:]))

    def test_nothing_may_follow_the_last_line_and_spaces_are_collapsed(self):
        reason = self.assert_form_block(self.run_stop(report(), last=FILLED + "\n\nNotes on this run:\n- x"))
        self.assertIn("nothing may follow the line 'Next: <step | nothing>'", reason)
        self.assertEqual(self.run_stop(report(), last="Result:  The discount works.\n" + FILLED.split("\n", 1)[1]), "")
        self.assertEqual(self.run_stop(report(), last="```\n" + FILLED + "\n```"), "")

    def test_no_marker_or_another_plugins_marker_is_not_checked(self):
        self.assertEqual(self.run_stop([user("hi"), say("Hello.")], last="Hello."), "")
        self.assertEqual(self.run_stop(report(plugin="brain"), last="Done."), "")

    def test_a_question_turn_after_an_earlier_report_is_not_checked(self):
        question = "Which rounding? A) up B) down\nNext: waiting for your answer, then step 3"
        lines = report() + [say(FILLED), user("now make it 20%"), use("t5", "Bash", {"command": "ls"}), result("t5", "a.py")]
        self.assertEqual(self.run_stop(lines, last=question), "")
        same_turn = [user("go")] + report() + [use("t5", "Bash", {"command": "ls"}), result("t5", "a.py")]
        self.assertEqual(self.run_stop(same_turn, last=question), "")
        pasted = user([{"type": "text", "text": "and this screenshot?"}, {"type": "image", "source": {}}])
        self.assertEqual(self.run_stop(report() + [pasted], last=question), "")
        skill_text = {"type": "user", "isMeta": True, "message": {"content": [{"type": "text", "text": "Base directory"}]}}
        self.assert_form_block(self.run_stop(report() + [skill_text], last="Done."))

    def test_a_question_turn_is_never_blocked(self):
        self.assertEqual(self.run_stop(report(), last="1. Merge\n2. PR\n\nReply with 1, 2, 3 or 4."), "")
        self.assertEqual(self.run_stop(report(), last="Which base?\nNext: waiting for your answer, then step 1"), "")
        self.assert_form_block(self.run_stop(report(), last="Done. Reply with care."))

    def test_output_after_the_end_line_is_not_skeleton(self):
        end = "== end of clear-coding report: your reply ends with the line above =="
        lines = [use("r1", "Bash", {"command": "work.py report x; make"}),
                 result("r1", f"{MARKER}\n{SKELETON}\n{end}\nmake: x\n")]
        reason = self.assert_form_block(self.run_stop(lines, last="Done."))
        self.assertNotIn("make: x", reason)
        self.assertNotIn("== end of", reason)
        self.assertEqual(self.run_stop(lines, last=FILLED), "")

    def test_a_tool_call_after_the_report_means_the_run_went_on(self):
        lines = report() + [use("t6", "Skill", {"skill": "clear-coding:finishing-a-development-branch"})]
        self.assertEqual(self.run_stop(lines, last="1. Merge\n\nReply with 1, 2, 3 or 4."), "")

    def test_a_checklist_update_after_the_report_does_not_turn_the_check_off(self):
        for tool in ("TodoWrite", "TaskUpdate"):
            lines = report() + [use("t7", tool, {"todos": []}), result("t7", "ok")]
            self.assert_form_block(self.run_stop(lines, last="Done."))

    def test_real_work_py_report_output_is_found(self):
        work = PLUGINS / "clear-coding" / "scripts" / "work.py"
        with tempfile.TemporaryDirectory() as tmp:
            out = subprocess.run([sys.executable, str(work), "report", "systematic-debugging"], capture_output=True,
                                 text=True, check=True, cwd=tmp).stdout
        lines = [use("r9", "Bash", {"command": f'python3 "{work}" report systematic-debugging'}), result("r9", out)]
        reason = self.assert_form_block(self.run_stop(lines, last="Fixed it."), skeleton=out.split("\n== end of")[0])
        self.assertIn("clear-coding:systematic-debugging", reason)
        self.assertIn("Root cause: <path:line>", reason)

    def test_the_latest_marker_wins(self):
        other = "Result: <one sentence>\nVerdict: <ready | not ready>"
        lines = report("r1", skeleton=other) + report("r2")
        self.assertEqual(self.run_stop(lines, last=FILLED), "")

    def test_blocks_once_per_marker_and_never_when_stop_hook_active(self):
        self.assertEqual(self.run_stop(report(), active=True, last="Done."), "")
        feedback = {"type": "user", "isMeta": True,
                    "message": {"content": "Stop hook feedback:\nclear-coding: your reply is not the report skeleton filled in. ..."}}
        self.assertEqual(self.run_stop(report() + [say("Done."), feedback], last="Done again."), "")
        self.assert_form_block(self.run_stop(report() + [say("Done."), feedback] + report("r3"), last="Done again."))

    def test_the_form_block_leaves_the_plan_nudge_out(self):
        out = self.run_stop(plan_done() + report(), last="Done.")
        reason = self.assert_form_block(out)
        self.assertNotIn("plan run is not finished", reason)


del GateTest  # the base class has no script; only its subclasses run

if __name__ == "__main__":
    unittest.main()
