"""The last faults before 1.0.0: work.py run from inside the plugin, a pinned test count, a skeleton with two blocks."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "clear-coding"
WORK_PY = PLUGIN / "scripts" / "work.py"
sys.path[:0] = [str(PLUGIN / "hooks")]
import gate  # noqa: E402

ENV = {**os.environ, "PATH": "/usr/bin:/bin", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}

PLAN = """---
status: active
auto_execute: true
spec: work/specs/s.md
---
### Task 1: discount
- Status: todo
- Depends on: none
- Files: a.py
- Requirement: R1
- Tests:
  - test_a - proves R1 - fails if it breaks
- Steps:
  1. write it
- Verify: {}
"""


def work(cwd, *args):
    return subprocess.run([sys.executable, str(WORK_PY), *args], cwd=cwd, env=ENV, capture_output=True, text=True)


class InsideThePlugin(unittest.TestCase):
    def test_new_spec_from_the_scripts_folder_writes_nothing(self):  # run fc1
        def files():  # fc1 wrote to <repo root>/work/, outside the plugin folder
            return sorted(PLUGIN.rglob("*.md")) + sorted((PLUGIN.parents[1] / "work").rglob("*"))
        before = files()
        for cwd in (PLUGIN, PLUGIN / "scripts"):
            r = work(cwd, "new-spec", "--title", "add a --json flag")
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("inside the clear-coding plugin", r.stderr)
            self.assertIn(str(WORK_PY), r.stderr)
        self.assertEqual(files(), before)

    def test_brain_and_report_refuse_too(self):
        for args in (("brain",), ("report", "writing-specs")):
            r = work(PLUGIN / "scripts", *args)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("inside the clear-coding plugin", r.stderr)

    def test_a_deleted_current_folder_is_not_a_crash(self):  # a removed worktree
        with tempfile.TemporaryDirectory() as home:
            gone = tempfile.mkdtemp()
            r = subprocess.run(["sh", "-c", 'cd "$0" && rmdir "$0" && exec "$@"', gone, sys.executable,
                                str(WORK_PY), "brain"], env={**ENV, "HOME": home, "CLAUDE_CONFIG_DIR": home},
                               capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_the_repo_root_of_the_plugin_still_works(self):
        r = work(PLUGIN.parents[1], "settings")
        self.assertEqual(r.returncode, 0, r.stderr)


class PinnedCount(unittest.TestCase):
    def check(self, verify):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True, env=ENV)
            (repo / "work" / "specs").mkdir(parents=True)
            (repo / "work" / "specs" / "s.md").write_text("---\nstatus: approved\n---\n## Requirements\nR1 x\n")
            (repo / "plan.md").write_text(PLAN.format(verify))
            r = work(repo, "check", "plan.md")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("Plan OK", r.stdout)
            return r.stdout

    def test_a_pinned_count_warns_and_the_plan_still_runs(self):  # run sdd1
        out = self.check("`python3 -m unittest tests.test_shipping -v` -> Ran 2 tests, OK")
        self.assertIn("WARNING: Task 1: '- Verify:' pins a test count", out)
        self.assertIn("Only the plan's writer fixes this; when you execute a plan, go on.", out)
        self.assertIn("pins a test count", self.check("`python3 -m unittest -v` -> all 4 new tests pass"))

    def test_no_count_no_warning(self):
        for verify in ("`python3 -m unittest tests.test_slug -v` -> last line is `OK`",
                       "`pytest tests/test_2.py` -> exit code 0, 0 failed",
                       "`python3 -m unittest -v` -> exit code 0 and tests pass"):
            self.assertNotIn("WARNING", self.check(verify))


class TwoBlocks(unittest.TestCase):
    def test_a_label_the_skeleton_holds_twice_may_repeat(self):  # nested run of ws2
        skeleton = ["Name: <name>  (<variable | function | file>)", "Why: <...>", "Also: <...>",
                    "Name: <name>  (<variable | function | file>)", "Why: <...>", "Also: <...>",
                    "Notes: <one line the user must know | none>"]
        reply = "\n".join(["Name: total  (function)", "Why: x", "Also: none",
                           "Name: RATE  (variable)", "Why: y", "Also: none", "Notes: none"])
        self.assertEqual(gate.form_problems(skeleton, reply), [])


if __name__ == "__main__":
    unittest.main()
