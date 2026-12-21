"""Tests for plugins/clear-coding/scripts/work.py.

Run: cd <repo> && python3 -m unittest discover -s testing/tests -v
Each test gets a fresh temp git repo with an approved spec (R1, R2) and runs work.py as a subprocess
from inside it, the way skills call it. stderr is merged into stdout, as the model sees it.
"""
import datetime as dt
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_brain_gate import make_fake_plugin

WORK_PY = Path(__file__).resolve().parents[2] / "plugins" / "clear-coding" / "scripts" / "work.py"
TODAY = dt.date.today().isoformat()
SPEC_REL = "work/specs/2026-01-01-demo.md"
DEFAULTS = '{"auto_execute": true, "spec_review": "parallel", "spec_review_rounds": 2}'
PLAN_REL = "work/plans/2026-01-01-demo.md"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

SPEC = """\
---
title: Demo
status: approved
date: 2026-01-01
---
# Spec: Demo

## Goal

Users can export a report as a CSV file.

## Requirements

- R1: Export writes a CSV file with one row per report line.
- R2: Export refuses an empty report.

## Out of scope

Nothing excluded.

## Design

Add export() to src/report.py.

## Decisions

- Chose CSV over JSON because users open the file in spreadsheets.

## Open questions

None.

## Acceptance checks

- R1: `python3 -m unittest tests.test_report`
- R2: `python3 -m unittest tests.test_report`
"""


def task(n, status="todo", deps="none", files="src/a.py", req="R1",
         tests="\n  - test_export_rows - proves R1 - fails if a report line is dropped",
         verify="`python3 -m unittest tests.test_report` -> OK"):
    """One plan task block. `tests` is the raw text after '- Tests:'."""
    return (f"### Task {n}: Step {n}\n- Status: {status}\n- Depends on: {deps}\n- Files: {files}\n"
            f"- Requirement: {req}\n- Tests:{tests}\n- Steps:\n  1. Write the test.\n  2. Make it pass.\n"
            f"- Verify: {verify}\n")


def plan(*tasks, auto="true"):
    return (f"---\ntitle: Demo\nspec: {SPEC_REL}\nstatus: active\nauto_execute: {auto}\ndate: 2026-01-01\n---\n"
            f"# Plan: Demo\n\nSpec: `{SPEC_REL}`\n\n## Global constraints\n\nNone.\n\n## Tasks\n\n" + "\n".join(tasks))


def valid_tasks():
    return [task(1), task(2, files="src/b.py", req="R2",
                         tests="\n  - test_empty_refused - proves R2 - fails if an empty report is written")]


class WorkTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True, env=ENV)
        self.spec = self.repo / SPEC_REL
        self.spec.parent.mkdir(parents=True)
        self.spec.write_text(SPEC)
        self.plan = self.repo / PLAN_REL

    def work(self, *args):
        return subprocess.run([sys.executable, str(WORK_PY), *args], cwd=self.repo, env=ENV,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def ok(self, *args):
        p = self.work(*args)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertNotIn("EXIT CODE", p.stdout)
        return p.stdout

    def fails(self, msg, *args, code=1):
        p = self.work(*args)
        self.assertEqual(p.returncode, code, p.stdout)
        self.assertIn(msg, p.stdout)
        self.assertNotIn("Traceback", p.stdout)
        self.assertEqual(p.stdout.strip().splitlines()[-1], f"EXIT CODE: {code}", p.stdout)
        return p.stdout

    def write_plan(self, *tasks, auto="true"):
        self.plan.parent.mkdir(parents=True, exist_ok=True)
        self.plan.write_text(plan(*tasks, auto=auto))

    def edit_spec(self, old, new):
        text = self.spec.read_text()
        self.assertIn(old, text)
        self.spec.write_text(text.replace(old, new, 1))


class NewSpecTest(WorkTest):
    def test_creates_dated_file_from_template(self):
        out = self.ok("new-spec", "--title", "Export Reports!")
        path = self.repo / "work" / "specs" / f"{TODAY}-export-reports.md"
        self.assertIn("Created", out)
        self.assertIn("follow clear-coding:writing-specs", out)
        text = path.read_text()
        for line in ("title: Export Reports!", "status: draft", f"date: {TODAY}", "## Requirements", "<!-- guide:"):
            self.assertIn(line, text)
        self.assertNotIn("{{", text)

    def test_refuses_existing_file(self):
        self.ok("new-spec", "--title", "Export")
        self.fails("already exists", "new-spec", "--title", "Export")


class ApproveSpecTest(WorkTest):
    def setUp(self):
        super().setUp()
        self.edit_spec("status: approved", "status: draft")

    def assert_still_draft(self):
        self.assertIn("status: draft", self.spec.read_text())

    def test_approves_complete_spec(self):
        self.assertIn("status = approved", self.ok("approve-spec", SPEC_REL))
        self.assertIn("status: approved", self.spec.read_text())

    def test_refuses_leftover_guide_comment(self):
        self.edit_spec("Nothing excluded.", "<!-- guide: What this work will NOT do. -->")
        self.fails("template text is left", "approve-spec", SPEC_REL)
        self.assert_still_draft()

    def test_refuses_unnumbered_requirements(self):
        self.edit_spec("- R1: Export", "- Export")
        self.edit_spec("- R2: Export", "- Export")
        self.fails("requirements must be numbered R1, R2", "approve-spec", SPEC_REL)
        self.assert_still_draft()

    def test_refuses_open_questions(self):
        self.edit_spec("None.\n\n## Acceptance", "- Should we also support XLSX?\n\n## Acceptance")
        self.fails("'Open questions' is not 'None.'", "approve-spec", SPEC_REL)
        self.assert_still_draft()

    def test_missing_spec(self):
        self.fails("not found", "approve-spec", "work/specs/nope.md")


class CheckSpecTest(WorkTest):
    def test_passes_good_spec_and_reports_problems_without_changing_it(self):
        self.edit_spec("status: approved", "status: draft")
        before = self.spec.read_bytes()
        self.assertIn(f"Spec OK: {self.spec.resolve()}", self.ok("check-spec", SPEC_REL))
        self.assertEqual(self.spec.read_bytes(), before)
        self.edit_spec("Nothing excluded.", "<!-- guide: What this work will NOT do. -->")
        self.edit_spec("None.\n\n## Acceptance", "- Should we also support XLSX?\n\n## Acceptance")
        before = self.spec.read_bytes()
        out = self.fails("ERROR: the spec cannot be approved yet:", "check-spec", SPEC_REL)
        self.assertIn("template text is left", out)
        self.assertIn("'Open questions' is not 'None.'", out)
        self.assertEqual(self.spec.read_bytes(), before)
        self.assertEqual(self.work("approve-spec", SPEC_REL).stdout, out)  # same lines as approve-spec


class NewPlanTest(WorkTest):
    def plan_text(self):
        return (self.repo / "work" / "plans" / f"{TODAY}-demo.md").read_text()

    def test_refuses_unapproved_spec(self):
        self.edit_spec("status: approved", "status: draft")
        self.fails("the spec is not approved", "new-plan", "--spec", SPEC_REL)
        self.assertFalse((self.repo / "work" / "plans").exists())

    def test_auto_execute_on_by_default(self):
        self.assertIn("auto_execute: true (default, not set in work/settings.json)", self.ok("new-plan", "--spec", SPEC_REL))
        self.assertIn(f"spec: {SPEC_REL}", self.plan_text())
        self.assertIn("auto_execute: true", self.plan_text())

    def test_plan_only_turns_auto_execute_off(self):
        self.assertIn("auto_execute: false", self.ok("new-plan", "--spec", SPEC_REL, "--plan-only"))
        self.assertIn("auto_execute: false", self.plan_text())

    def test_auto_execute_comes_from_settings_unless_plan_only(self):
        self.ok("settings", "set", "auto_execute", "false")
        self.assertIn("auto_execute: false (from work/settings.json)", self.ok("new-plan", "--spec", SPEC_REL))
        self.assertIn("auto_execute: false", self.plan_text())
        (self.repo / "work" / "plans" / f"{TODAY}-demo.md").unlink()
        self.ok("settings", "set", "auto_execute", "true")
        self.assertIn("auto_execute: false (from --plan-only)", self.ok("new-plan", "--spec", SPEC_REL, "--plan-only"))
        self.assertIn("auto_execute: false", self.plan_text())


class SettingsTest(WorkTest):
    def setUp(self):
        super().setUp()
        self.file = self.repo / "work" / "settings.json"

    def test_defaults_without_file(self):
        self.assertEqual(self.ok("settings").splitlines(), [DEFAULTS, "source: defaults (no work/settings.json)"])

    def test_set_writes_all_keys_and_round_trips(self):
        self.assertEqual(self.ok("settings", "set", "auto_execute", "OFF").strip(),
                         '{"auto_execute": false, "spec_review": "parallel", "spec_review_rounds": 2}')
        self.ok("settings", "set", "spec_review_rounds", "3")
        want = {"auto_execute": False, "spec_review": "parallel", "spec_review_rounds": 3}
        self.assertEqual(self.file.read_text(), json.dumps(want, indent=2, sort_keys=True) + "\n")
        self.assertEqual(self.ok("settings").splitlines(),
                         [json.dumps(want, sort_keys=True), "source: work/settings.json"])

    def test_bad_values_are_rejected_and_change_nothing(self):
        self.ok("settings", "set", "spec_review", "off")
        before = self.file.read_bytes()
        for key, value, allowed in (("spec_review", "fast", "parallel, sequential or off"),
                                    ("spec_review_rounds", "4", "1, 2 or 3"), ("spec_review_rounds", "two", "1, 2 or 3"),
                                    ("auto_execute", "maybe", "true or false")):
            out = self.fails(f"'{key}' cannot be \"{value}\"; allowed: {allowed}", "settings", "set", key, value)
            self.assertIn(f"Fix: run: work.py settings set {key} ", out)
            self.assertEqual(self.file.read_bytes(), before)

    def test_unknown_key_is_rejected(self):
        self.fails("unknown setting 'colour'. Allowed keys and values: auto_execute", "settings", "set", "colour", "x")
        self.assertFalse(self.file.exists())
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text('{"colour": "x"}')
        self.fails("unknown key 'colour'. Allowed keys and values: auto_execute", "settings")

    def test_invalid_file_is_reported_and_not_overwritten(self):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        for text, msg in (("{bad", "work/settings.json is not valid JSON"),
                          ('{"spec_review": "parallel", "spec_review_rounds": true}', "'spec_review_rounds' cannot be true")):
            self.file.write_text(text)
            for args in (["settings"], ["settings", "set", "spec_review", "off"], ["new-plan", "--spec", SPEC_REL]):
                self.fails(msg, *args)
                self.assertEqual(self.file.read_text(), text)
        self.assertFalse((self.repo / "work" / "plans").exists())
        self.ok("settings", "set", "spec_review_rounds", "2")  # the fix the error names repairs the bad key
        self.assertIn('"spec_review_rounds": 2', self.file.read_text())


class CheckTest(WorkTest):
    def check_fails(self, msg, *tasks):
        self.write_plan(*tasks)
        return self.fails(msg, "check", PLAN_REL)

    def test_valid_plan_passes(self):
        self.write_plan(*valid_tasks())
        out = self.ok("check", PLAN_REL)
        self.assertIn("Plan OK: 2 task(s).", out)
        self.assertIn("Wave 1 (run these in parallel): Task 1 (Step 1), Task 2 (Step 2)", out)

    def test_missing_tests(self):
        self.check_fails("Task 1: '- Tests:' is empty", task(1, tests=""), valid_tasks()[1])

    def test_test_without_requirement(self):
        self.check_fails("Task 1: test 'test_export_rows - fails if a line is dropped' must say which requirement",
                         task(1, tests="\n  - test_export_rows - fails if a line is dropped"), valid_tasks()[1])

    def test_test_without_fails_if(self):
        self.check_fails("Task 1: test 'test_export_rows - proves R1' must say which requirement",
                         task(1, tests="\n  - test_export_rows - proves R1"), valid_tasks()[1])

    def test_none_with_reason_is_accepted(self):
        self.write_plan(task(1), task(2, files="README.md", req="R2", tests=" none: only the README changes"))
        self.assertIn("Plan OK", self.ok("check", PLAN_REL))
        self.check_fails("Task 2: test 'none:' must say which requirement",
                         task(1), task(2, files="README.md", req="R2", tests=" none:"))

    def test_verify_without_backticks(self):
        self.check_fails("Task 2: '- Verify:' needs an exact command in backticks",
                         valid_tasks()[0], task(2, files="src/b.py", req="R2", verify="python3 -m unittest"))

    def test_bad_depends_on(self):
        self.check_fails("Task 2: 'Depends on' has '7', which is not another task number",
                         valid_tasks()[0], task(2, files="src/b.py", req="R2", deps="7"))
        self.check_fails("Task 2: 'Depends on' has '2', which is not another task number",
                         valid_tasks()[0], task(2, files="src/b.py", req="R2", deps="2"))

    def test_cycle(self):
        self.check_fails("dependency cycle between tasks 1, 2",
                         task(1, deps="2"), task(2, files="src/b.py", req="R2", deps="1"))

    def test_cycle_through_done_task(self):
        self.check_fails("dependency cycle between tasks 1, 2",
                         task(1, status="done", deps="2"), task(2, files="src/b.py", req="R2", deps="1"))

    def test_requirement_not_covered(self):
        out = self.check_fails("R2 is not covered by any task. Add R2 to the '- Requirement:' line",
                               task(1), task(2, files="src/b.py"))
        self.assertNotIn("R1 is not covered", out)

    def test_requirement_not_in_spec(self):
        # A passing mention does not define a requirement; only an R-number at the start of a line does.
        self.edit_spec("refuses an empty report.", "refuses an empty report, like R9 will.")
        self.check_fails("Task 2: '- Requirement:' names R9, which the spec does not define (the spec has R1, R2)",
                         task(1), task(2, files="src/b.py", req="R2, R9"))


class WavesTest(WorkTest):
    def test_tasks_sharing_a_file_never_share_a_wave(self):
        self.write_plan(task(1, files="src/a.py"), task(2, files="src/b.py, src/a.py", req="R2"),
                        task(3, files="docs/x.md"), task(4, files="src/"))
        out = self.ok("waves", PLAN_REL)
        waves = [re.findall(r"Task (\d+)", line) for line in out.splitlines() if line.startswith("Wave ")]
        self.assertEqual(waves, [["1", "3"], ["2"], ["4"]], out)

    def test_cycle_is_an_error_in_waves_and_next(self):
        self.write_plan(task(1, deps="2"), task(2, files="src/b.py", req="R2", deps="1"))
        for cmd in ("waves", "next"):
            out = self.fails("dependency cycle between tasks 1, 2", cmd, PLAN_REL)
            self.assertIn("ERROR:", out)

    def test_missing_plan(self):
        for args in (["check"], ["waves"], ["next"], ["set", "1", "done"]):
            self.fails("work/plans/nope.md not found", args[0], "work/plans/nope.md", *args[1:])


class NextTest(WorkTest):
    def test_starts_only_tasks_whose_dependencies_are_done(self):
        self.write_plan(task(1), task(2, files="src/b.py", req="R2", deps="1"))
        out = self.ok("next", PLAN_REL)
        self.assertIn("- Task 1: Step 1", out)
        self.assertNotIn("Task 2", out)

    def test_honours_auto_execute_false_and_force(self):
        self.write_plan(*valid_tasks(), auto="false")
        out = self.ok("next", PLAN_REL)
        self.assertIn("auto_execute is false (plan only, or auto-run is off in work/settings.json)", out)
        self.assertNotIn("Start now", out)
        out = self.ok("next", PLAN_REL, "--force")
        self.assertIn("Start now", out)
        self.assertIn("- Task 1: Step 1", out)
        self.assertIn("- Task 2: Step 2", out)


class SetTest(WorkTest):
    def test_updates_status_and_marks_plan_done(self):
        self.write_plan(*valid_tasks())
        self.ok("set", PLAN_REL, "1", "done")
        text = self.plan.read_text()
        self.assertRegex(text, r"### Task 1: Step 1\n- Status: done\n")
        self.assertRegex(text, r"### Task 2: Step 2\n- Status: todo\n")
        self.assertRegex(text, r"(?m)^status: active$")
        self.assertIn("All tasks done: plan status = done.", self.ok("set", PLAN_REL, "2", "done"))
        self.assertRegex(self.plan.read_text(), r"(?m)^status: done$")
        self.assertIn("then requesting-code-review, then finishing", self.ok("waves", PLAN_REL))

    def test_unknown_task(self):
        self.write_plan(*valid_tasks())
        self.fails("no 'Task 9'", "set", PLAN_REL, "9", "done")

    def test_bad_status_is_a_usage_error(self):
        self.write_plan(*valid_tasks())
        self.fails("invalid choice: 'finished'", "set", PLAN_REL, "1", "finished", code=2)


class ReportTest(WorkTest):
    """work.py report <skill>: a marker line, then the skill's Output block with the script slots filled."""

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=self.repo, env=ENV,
                              check=True, capture_output=True, text=True).stdout.strip()

    def report(self, *args):
        p = self.work("report", *args)
        self.assertEqual(p.returncode, 0, p.stdout)  # not self.ok: templates hold "EXIT CODE <n>" slots
        return p.stdout

    def test_prints_the_marker_then_the_block_with_git_slots_filled(self):
        (self.repo / "a.py").write_text("x = 1\n")
        out = self.report("verification-before-completion").splitlines()
        self.assertEqual(out[0], "== clear-coding report verification-before-completion: your reply is exactly "
                                 "the lines below, with every <...> filled in ==")
        self.assertTrue(out[1].startswith("Result: <"), out)
        self.assertIn("?? a.py", out)
        self.assertIn("?? work/", out)
        self.assertNotIn("<git status --short>", "\n".join(out))
        self.assertEqual(out[-1], "== end of clear-coding report: your reply ends with the line above ==")

    def test_plan_and_start_fill_their_slots(self):
        self.write_plan(task(1, status="done"), task(2, files="src/b.py", req="R2"))
        self.git("add", "-A")
        self.git("commit", "-qm", "start")
        start = self.git("rev-parse", "--short", "HEAD")
        (self.repo / "work" / "notes.md").write_text("n\n")
        self.spec.write_text(SPEC + "\n")
        out = self.report("subagent-driven-development", "--plan", PLAN_REL, "--start", start)
        self.assertIn(f"Plan: {PLAN_REL}  (1/2 tasks done)", out)
        self.assertIn(f"Start commit: {start}", out)
        self.assertIn(f"{SPEC_REL}\n?? work/notes.md", out)

    def test_every_wired_skeleton_fails_unfilled_and_passes_filled(self):
        """A template mistake (an optional label line, a label the check cannot see) fails here, not in an eval."""
        spec = importlib.util.spec_from_file_location("gate", WORK_PY.parents[1] / "hooks" / "gate.py")
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        skills = sorted(p.parent.name for p in (WORK_PY.parents[1] / "skills").glob("*/SKILL.md")
                        if f" report {p.parent.name}" in p.read_text())
        self.assertGreaterEqual(len(skills), 12, skills)
        for skill in skills:
            with self.subTest(skill=skill):
                skeleton = self.report(skill).splitlines()[1:-1]
                filled = "\n".join(skeleton)
                while gate.SLOT.search(filled):
                    filled = gate.SLOT.sub("x", filled)
                self.assertEqual(gate.form_problems(skeleton, filled), [])
                self.assertNotEqual(gate.form_problems(skeleton, "\n".join(skeleton)), [])
                self.assertIn("Notes", [m.group(1) for line in skeleton if (m := gate.LABEL.match(line))])

    def test_wrong_skill_plan_or_start_says_the_fix(self):
        self.fails("Use one of: brainstorming,", "report", "nosuch")
        self.fails("work/plans/nope.md not found", "report", "executing-plans", "--plan", "work/plans/nope.md")
        self.fails("--start abc123 is not a commit here", "report", "subagent-driven-development", "--start", "abc123")


if __name__ == "__main__":
    unittest.main()


FEATURE_REL = ".brain/kb/kb/products/p/features/2026-01-01-demo.md"
FEATURE = "---\nid: 2026-01-01-demo\ntitle: Header Title\nstatus: proposed\n---\n" + SPEC.split("---\n", 2)[2].replace("# Spec: Demo", "# Spec: Feature Demo")


class BrainSpecTest(WorkTest):
    """The spec bridge (C2): work.py with a fake Brain plugin on PATH."""

    def brain(self, code=0, out="", replies=None):
        self.bin, self.log = make_fake_plugin(self.repo.parent / (self.repo.name + "-fake"), code, out, replies=replies)
        self.path = [str(self.bin)]

    def setUp(self):
        super().setUp()
        self.path = []
        self.log = None

    def work(self, *args, cwd=None):
        env = {**ENV, "PATH": os.pathsep.join(self.path + ["/usr/bin", "/bin"]), "HOME": str(self.repo)}
        return subprocess.run([sys.executable, str(WORK_PY), *args], cwd=cwd or self.repo, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def calls(self):
        return self.log.read_text().splitlines() if self.log and self.log.exists() else []

    def feature(self):
        f = self.repo / FEATURE_REL
        f.parent.mkdir(parents=True)
        f.write_text(FEATURE)
        return f

    def test_new_spec_on_calls_new_feature_and_relays_path(self):
        self.brain(replies={"new-feature": (0, "Created /kb/features/2026-01-01-t.md\n")})
        out = self.ok("new-spec", "--title", "T")
        self.assertIn("Created /kb/features/2026-01-01-t.md", out)
        self.assertRegex("\n".join(self.calls()), r"new-feature --title T --body-file \S+\.md")
        self.assertFalse((self.repo / "work" / "specs" / f"{TODAY}-t.md").exists())

    def test_new_spec_unavailable_writes_work_specs_and_import_line(self):
        self.brain(7, "this repo is linked to no KB. Fix: brain link.")
        path = self.repo / "work" / "specs" / f"{TODAY}-t.md"
        out = self.ok("new-spec", "--title", "T")
        self.assertTrue(path.is_file())
        self.assertIn("brain: unavailable.", out)
        self.assertIn(f'brain new-feature --title "T" --body-file {path}, then rm {path}', out)
        subprocess.run(["git", "add", str(path)], cwd=self.repo, check=True, env=ENV)
        path.unlink()
        self.assertIn(f"then git rm {path}", self.ok("new-spec", "--title", "T"))

    def test_new_spec_off_unchanged(self):
        out = self.ok("new-spec", "--title", "T")
        self.assertTrue(out.startswith(f"Created {self.repo}/work/specs/{TODAY}-t.md\n"))
        self.assertNotIn("brain", out.replace("clear-coding", ""))

    def test_check_spec_publishes(self):
        self.brain()
        out = self.ok("check-spec", SPEC_REL)
        self.assertEqual(self.calls()[-1], "publish")
        self.assertTrue(out.strip().splitlines()[-1].startswith("Spec OK: "))

    def test_check_spec_publish_failure_is_warning(self):
        self.brain(replies={"publish": (1, "boom\n")})
        out = self.ok("check-spec", SPEC_REL)
        self.assertIn("WARNING: brain publish failed (exit 1)", out)
        self.assertTrue(out.strip().splitlines()[-1].startswith("Spec OK: "))

    def test_approve_spec_refuses_feature_path_and_prints_accept_command(self):
        self.brain()
        self.feature()
        out = self.fails("is a Brain feature; work.py does not approve it", "approve-spec", FEATURE_REL)
        self.assertIn(f'"{self.bin / "brain"}" accept "{FEATURE_REL}"', out)
        self.assertIn("status: proposed", (self.repo / FEATURE_REL).read_text())

    def test_approve_spec_refuses_outside_work_specs_when_off_and_unavailable(self):
        other = self.repo / "docs" / "x.md"
        other.parent.mkdir()
        other.write_text(SPEC.replace("status: approved", "status: draft"))
        for setup in (lambda: None, lambda: self.brain(7, "this repo is linked to no KB. Fix: brain link.")):
            setup()
            self.fails("is not under work/specs/. Fix: pass the spec path that new-spec printed.", "approve-spec", "docs/x.md")
            self.assertIn("status: draft", other.read_text())

    def test_approve_spec_refuses_every_feature_arg(self):
        self.brain()
        real = self.repo / "work/specs/.brain/kb/x.md"  # a real, approvable spec: the gate skips its prompt for it
        real.parent.mkdir(parents=True)
        real.write_text(SPEC.replace("status: approved", "status: draft"))
        for setup in (lambda: None, lambda: self.brain(), lambda: self.brain(7, "this repo is linked to no KB. Fix: brain link.")):
            setup()
            for arg in (FEATURE_REL, "work/specs/.brain/kb/x.md", ".brain/kb/x.md"):
                p = self.work("approve-spec", arg)
                self.assertEqual(p.returncode, 1, p.stdout)
                self.assertRegex(p.stdout, "does not approve it|not under work/specs/")
            self.assertIn("status: draft", real.read_text())

    def test_approve_spec_never_runs_accept(self):
        self.brain()
        self.feature()
        self.work("approve-spec", FEATURE_REL)
        self.assertFalse([c for c in self.calls() if c.startswith("accept")])

    def test_new_plan_accepts_waiting_and_accepted(self):
        for word in ("waiting", "accepted"):
            self.brain(replies={"status": (0, word + "\n")})
            make_fake_plugin(self.repo.parent / (self.repo.name + "-fake"), 0, "", replies={"status": (0, word + "\n")}, err="WARNING: x\n")
            self.feature()
            self.ok("new-plan", "--spec", FEATURE_REL)
            (self.repo / "work" / "plans" / f"{TODAY}-feature-demo.md").unlink()
            (self.repo / FEATURE_REL).unlink()
            (self.repo / FEATURE_REL).parent.rmdir()

    def test_new_plan_refuses_proposed(self):
        self.brain(replies={"status": (0, "proposed\n")})
        self.feature()
        out = self.fails("the spec is not approved", "new-plan", "--spec", FEATURE_REL)
        self.assertIn(f'accept "{FEATURE_REL}"', out)

    def test_new_plan_title_from_spec_line(self):
        self.brain(replies={"status": (0, "waiting\n")})
        self.feature()
        self.ok("new-plan", "--spec", FEATURE_REL)
        self.assertIn("title: Feature Demo", (self.repo / "work" / "plans" / f"{TODAY}-feature-demo.md").read_text())

    def test_set_doing_marks_feature_once(self):
        self.brain(replies={"status": (0, "waiting\n")})
        self.feature()
        self.write_plan(*valid_tasks())
        self.plan.write_text(self.plan.read_text().replace(SPEC_REL, FEATURE_REL))
        self.ok("set", PLAN_REL, "1", "doing")
        self.ok("set", PLAN_REL, "1", "done")
        self.assertEqual([c for c in self.calls() if c.startswith("mark-feature")], [f"mark-feature {self.repo / FEATURE_REL}"])
        self.write_plan(*valid_tasks())  # a spec in work/specs/ is never marked
        self.ok("set", PLAN_REL, "2", "doing")
        self.assertEqual(len([c for c in self.calls() if c.startswith("mark-feature")]), 1)

    def test_plan_spec_path_is_relative_to_root(self):
        self.brain(replies={"status": (0, "waiting\n")})
        self.feature()
        sub = self.repo / "sub"
        sub.mkdir()
        p = self.work("new-plan", "--spec", "../" + FEATURE_REL, cwd=sub)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertIn(f"spec: {FEATURE_REL}\n", (self.repo / "work" / "plans" / f"{TODAY}-feature-demo.md").read_text())

    def test_check_plan_with_feature_spec(self):
        self.brain(replies={"status": (0, "waiting\n")})
        self.feature()
        self.write_plan(*valid_tasks())
        self.plan.write_text(self.plan.read_text().replace(SPEC_REL, FEATURE_REL))
        sub = self.repo / "sub"
        sub.mkdir()
        p = self.work("check", "../" + PLAN_REL, cwd=sub)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertIn("Plan OK", p.stdout)
        self.brain(replies={"status": (0, "proposed\n")})
        self.assertIn("the spec is not approved", self.work("check", "../" + PLAN_REL, cwd=sub).stdout)
