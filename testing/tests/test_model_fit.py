"""Guards against the target model's known weak spots: gate.py's reply checks and subagent preface, work.py's
old-test slot and start_commit header.

Run: cd <repo> && python3 -m unittest discover -s testing/tests -v
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_hooks import CC_GATE, CORE, PLAN_DONE_OUT, SET_CMD, plan_done, report, result, run_hook, use
from test_work import ENV, PLAN_REL, WorkTest, task

WORK = "/p/clear-coding/scripts/work.py"


def said(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


class StopCase(unittest.TestCase):
    def stop(self, lines=(), last="Done.", sub=None, **extra):
        """The block reason, or "". `sub` is the transcript of one subagent of this session."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.jsonl"
            path.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
            if sub:
                (Path(tmp) / "s" / "subagents").mkdir(parents=True)
                (Path(tmp) / "s" / "subagents" / "agent-1.jsonl").write_text(
                    "".join(json.dumps(x) + "\n" for x in sub), encoding="utf-8")
            event = {"hook_event_name": "Stop", "transcript_path": str(path), "stop_hook_active": False,
                     "last_assistant_message": last, "background_tasks": [], **extra}
            out = run_hook(CC_GATE, "stop", event=event)
        return json.loads(out)["reason"] if out else ""


class UnfinishedTest(StopCase):
    CASES = {"": "no visible reply", "Running tests:": "announces", "**Next:**": "announces",
             "\u4e0b\u4e00\u6b65\uff1a": "announces", '<\uff5cDSML\uff5c invoke name="Bash">': "tool call written",
             "<invoke name=\"Bash\">": "tool call written", "\u597d" * 25: "not in English"}

    def test_blocks_each_unfinished_reply(self):
        for last, why in self.CASES.items():
            with self.subTest(last=last):
                reason = self.stop(last=last)
                self.assertIn(why, reason)
                self.assertIn("not a message from the user", reason)

    def test_an_empty_last_message_reads_the_transcript(self):
        self.assertEqual(self.stop([said("All done.")], last=""), "")
        asked = said("Pick one:\n\nNext: waiting for your answer, then step 2:")
        self.assertEqual(self.stop([asked], last=""), "")
        self.assertIn("no visible reply", self.stop([said("x"), use("t", "Bash", {}), result("t", "ok")], last=""))

    def test_silent_cases(self):
        quoted = "The file holds:\n```\n" + "\u597d" * 30 + "\n<invoke name=\"x\">\n```\nDone."
        for name, kwargs in {
            "plain reply": {},
            "quoted in code": {"last": quoted},
            "question turn": {"last": "Pick one:\n\nNext: waiting for your answer, then step 2"},
            "menu": {"last": "Reply with 1, 2, 3 or 4."},
            "background task": {"last": "Waiting:", "background_tasks": [{"type": "shell"}]},
            "subagent running": {"last": "Waiting:", "background_tasks": [{"type": "subagent"}]},
            "second stop": {"last": "Running:", "stop_hook_active": True},
        }.items():
            with self.subTest(name):
                self.assertEqual(self.stop(**kwargs), "")

    def test_a_broken_transcript_never_traps(self):
        broken = [{"type": "assistant", "message": "not a dict"}]
        self.assertEqual(self.stop(broken, last=""), "")

    def sub(self, last, agent_type="general-purpose", tasks=(), active=False):
        return run_hook(CC_GATE, "stop", event={
            "hook_event_name": "SubagentStop", "agent_type": agent_type, "agent_id": "a1", "stop_hook_active": active,
            "last_assistant_message": last, "background_tasks": list(tasks)})

    def test_subagent_stop_judges_only_a_text(self):
        siblings = [{"id": "a1", "type": "subagent"}, {"id": "w", "type": "workflow"}]  # itself and others
        self.assertIn('"block"', self.sub("Running tests:", tasks=siblings))
        for out in (self.sub(""), self.sub("Done."), self.sub("Running:", agent_type=""), self.sub("Running:", active=True),
                    self.sub("Waiting:", tasks=[{"type": "shell"}])):
            self.assertEqual(out, "")

    def test_hooks_json_wires_subagent_stop(self):
        hooks = json.loads((CC_GATE.parent / "hooks.json").read_text())["hooks"]
        self.assertEqual(hooks["SubagentStop"][0]["hooks"], hooks["Stop"][0]["hooks"])


FILLED = "Result: ok\n- `{}` -> OK\nFiles changed (git status --short):\n M a.py\nNotes: none\nNext: nothing"


class NotRunTest(StopCase):
    def turn(self, ran, claimed, **kwargs):
        lines = [use("c1", "Bash", {"command": ran}), result("c1", "OK")] + report()
        return self.stop(lines, last=FILLED.format(claimed), **kwargs)

    def test_blocks_a_command_that_never_ran(self):
        reason = self.turn("ls", "npm test")
        self.assertIn("Not run: `npm test`", reason)
        self.assertIn("not a message from the user", reason)

    def test_honest_reports_pass(self):
        for name, ran, claimed in (
            ("same", "npm test", "npm test"),
            ("env prefix", "CI=1 npm test", "npm test"),
            ("line continuation", "npm \\\n test", "npm test"),
            ("in a pipe", "npm test 2>&1 | tail -5", "npm test"),
            ("pipe in a table cell", "a | b", "a \\| b"),
            ("other path form", f'python3 "{WORK}" check p.md', "python3 work.py check p.md"),
        ):
            with self.subTest(name):
                self.assertEqual(self.turn(ran, claimed), "")

    def test_a_command_of_a_subagent_passes(self):
        sub = [use("s1", "Bash", {"command": "npm test"})]
        self.assertEqual(self.turn("ls", "npm test", sub=sub), "")

    def test_silent_cases(self):
        lines = [use("c1", "Bash", {"command": "ls"})] + report()
        claimed = FILLED.format("npm test")
        for name, last in (("not run", claimed.replace("-> OK", "-> not run: needs network")),
                           ("question", claimed + "\nNext: waiting for your answer, then step 1"),
                           ("capitals", claimed.replace("-> OK", "-> Not run: no net")),
                           ("bold", claimed.replace("-> OK", "-> **not run**")),
                           ("in backticks", claimed.replace("-> OK", "-> `not run`"))):
            with self.subTest(name):
                self.assertNotIn("Not run:", self.stop(lines, last=last))
        self.assertEqual(self.stop(lines, last=claimed, background_tasks=[{"type": "shell"}]), "")
        self.assertEqual(self.stop([], last=claimed), "")  # no report due

    def test_old_nudges_say_a_script_sent_them(self):
        self.assertIn("not a message from the user", self.stop(plan_done()))
        self.assertIn("not a message from the user", self.stop(report(), last="I did it."))

    def test_one_block_holds_every_reason(self):
        out = self.stop(plan_done() + report(), last=FILLED.format("npm test"))
        self.assertIn("Not run:", out)
        self.assertNotIn("the plan run is not finished", out)  # one block, one instruction


class PrefaceTest(unittest.TestCase):
    def test_subagents_get_their_preface_before_core_md(self):
        out = run_hook(CC_GATE, "subagent", event={"hook_event_name": "SubagentStart"})
        context = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertTrue(context.startswith("You are a subagent."))
        self.assertIn("never to do without the user's OK", context[:-len(CORE.read_text(encoding="utf-8"))])


class StartCommitTest(WorkTest):
    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=self.repo, env=ENV,
                              check=True, capture_output=True, text=True).stdout.strip()

    def commit(self):
        (self.repo / "tests").mkdir(exist_ok=True)
        (self.repo / "tests" / "test_a.py").write_text("assertIn('<b>', x)\nassert 1\n")
        (self.repo / "tests" / "test_b.py").write_text("assert 2\n")
        (self.repo / "a.py").write_text("x = 1\n")
        self.write_plan(task(1, req="R1, R2"))
        self.git("add", "-A")
        self.git("commit", "-qm", "start")
        return self.git("rev-parse", "--short", "HEAD")

    def test_first_doing_writes_start_commit_and_the_report_uses_it(self):
        start = self.commit()
        self.assertEqual(self.work("set", PLAN_REL, "1", "doing").returncode, 0)
        plan = self.repo / PLAN_REL
        self.assertIn(f"\nstart_commit: {start}\n", plan.read_text())
        self.assertIn("Plan OK", self.work("check", PLAN_REL).stdout)
        (self.repo / "tests" / "test_a.py").write_text("assert 1\n")  # old line removed
        (self.repo / "tests" / "test_b.py").write_text("assert 2\nassert 3\n")  # only appended
        (self.repo / "a.py").write_text("x = 2\n")  # not a test
        self.git("add", "-A")
        self.git("commit", "-qm", "task")
        self.work("set", PLAN_REL, "1", "doing")
        self.assertEqual(plan.read_text().count("start_commit:"), 1)
        self.assertIn(f"start_commit: {start}", plan.read_text())
        out = self.work("report", "subagent-driven-development", "--plan", PLAN_REL).stdout
        self.assertIn(f"Start commit: {start}", out)
        self.assertIn("Old test lines changed:\ntests/test_a.py (1 old lines changed or removed)\nOpen:", out)

    def test_no_changed_old_test_says_none(self):
        self.commit()
        self.assertIn("Old test lines changed:\nnone", self.work("report", "test-driven-development").stdout)

    def test_a_stale_start_commit_is_an_error_not_an_all_clear(self):
        self.commit()
        plan = self.repo / PLAN_REL
        plan.write_text(plan.read_text().replace("status: active", "status: active\nstart_commit: abc1234", 1))
        p = self.work("report", "subagent-driven-development", "--plan", PLAN_REL)
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("start_commit in the plan header: abc1234 is not a commit here", p.stdout)


class CheckSpecMissingTest(WorkTest):
    def test_a_missing_feature_gets_the_brain_message(self):
        p = self.work("check-spec", ".brain/kb/kb/products/p/features/x.md")
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("written with the Brain plugin, which is not loaded here", p.stdout)


if __name__ == "__main__":
    unittest.main()
