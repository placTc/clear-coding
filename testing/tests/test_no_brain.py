"""clear-coding for a team without Brain, and the Stop hook on session files with extra entry types."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "clear-coding"
sys.path.insert(0, str(PLUGIN / "hooks"))
import gate  # noqa: E402

FINISH = "finishing-a-development-branch"
BRAIN_WORDS = re.compile(r"(?i)\bbrain\b|\bKB\b")


class NoBrainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root / "repo")], check=True)
        self.path = [p for p in os.environ["PATH"].split(os.pathsep)
                     if not (Path(p).parent / ".claude-plugin" / "plugin.json").is_file()]

    def brain(self, code):
        """A fake Brain whose `enabled` exits `code`, put on PATH."""
        fake = self.root / "brainfake"
        (fake / "bin").mkdir(parents=True)
        (fake / ".claude-plugin").mkdir()
        (fake / ".claude-plugin" / "plugin.json").write_text('{"name": "brain"}')
        out = "no KB" if code else ""
        (fake / "bin" / "brain").write_text(f'#!/bin/sh\necho "{out}"\nexit {code}\n')
        (fake / "bin" / "brain").chmod(0o755)
        self.path.insert(0, str(fake / "bin"))

    def work(self, *args):
        p = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "work.py"), *args], cwd=self.root / "repo",
                           capture_output=True, text=True, env=os.environ | {"PATH": os.pathsep.join(self.path)})
        return p.returncode, (p.stdout + p.stderr).replace(str(PLUGIN), "<plugin>").replace(str(self.root), "<tmp>")

    def test_no_report_skeleton_names_brain(self):
        skills = sorted(p.parent.name for p in (PLUGIN / "skills").glob("*/SKILL.md"))
        self.assertIn(FINISH, skills)
        for skill in skills:
            with self.subTest(skill=skill):
                code, out = self.work("report", skill)
                self.assertEqual(code, 0, out)
                self.assertIsNone(BRAIN_WORDS.search(out), out)

    def test_docs_line_only_with_brain(self):
        self.assertIn("\nDocs: <what you updated", self.work("report", FINISH)[1])
        for code, line in ((0, "Docs: <one line from brain:update-docs>"), (7, "Docs: brain: unavailable")):
            with self.subTest(code=code):
                self.path = [p for p in self.path if "brainfake" not in p]
                subprocess.run(["rm", "-rf", str(self.root / "brainfake")], check=True)
                self.brain(code)
                lines = self.work("report", FINISH)[1].splitlines()
                self.assertEqual(lines[lines.index(line) - 1].split(":")[0], "Tests")

    def test_core_md_does_not_name_brain(self):
        self.assertIsNone(BRAIN_WORDS.search((PLUGIN / "core.md").read_text(encoding="utf-8")))

    def test_brain_spec_with_brain_off_says_what_to_do(self):
        spec = ".brain/kb/kb/products/p/features/f.md"
        for present in (False, True):
            with self.subTest(present=present):
                if present:
                    (self.root / "repo" / spec).parent.mkdir(parents=True)
                    (self.root / "repo" / spec).write_text("# Spec: f\n")
                code, out = self.work("new-plan", "--spec", spec)
                self.assertEqual(code, 1)
                self.assertIn("written with the Brain plugin, which is not loaded here. Fix: install Brain", out)


def use(tool_id, command, kind="assistant"):
    return {"type": kind, "message": {"content": [
        {"type": "tool_use", "id": tool_id, "name": "Bash", "input": {"command": command}}]}}


def result(tool_id, text):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tool_id, "content": text}]}}


class OtherEntryTypesTest(unittest.TestCase):
    """Claude Code writes `api-request-blob` entries that repeat a tool_use."""

    def test_report_stays_due(self):
        marker = ("== clear-coding report writing-plans: your reply is exactly the lines below, "
                  "with every <...> filled in ==\nResult: <x>")
        entries = [use("t1", "work.py report writing-plans"), result("t1", marker),
                   use("t1", "work.py report writing-plans", "api-request-blob")]
        self.assertEqual(gate.report_check(entries)["skill"], "writing-plans")

    def test_nudge_ignores_other_entries(self):
        menu = {"type": "api-request-blob", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1",
                                                                    "content": gate.PLAN_DONE}]}}
        entries = [use("t1", "python3 work.py set work/plans/a.md 1 done", "api-request-blob"), menu]
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl") as f:
            f.write("".join(json.dumps(e) + "\n" for e in entries))
            f.flush()
            self.assertFalse(gate.needs_nudge(f.name))
            f.write("".join(json.dumps(e) + "\n" for e in (use("t2", "work.py set p 1 done"), result("t2", gate.PLAN_DONE),
                    use("t2", "work.py set p 1 done", "api-request-blob"))))
            f.flush()
            self.assertTrue(gate.needs_nudge(f.name))


class LintNothingTest(unittest.TestCase):
    def test_no_skill_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "skill_lint.py"), tmp],
                               capture_output=True, text=True)
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("no skill found", p.stdout)


if __name__ == "__main__":
    unittest.main()
