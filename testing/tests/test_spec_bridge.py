"""Tests for the work.py spec bridge to Brain features (C2), with a fake Brain plugin on PATH."""
import os
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path

from test_work import WorkTest, ENV, WORK_PY, SPEC, SPEC_REL, PLAN_REL, TODAY, valid_tasks
from test_brain_gate import make_fake_plugin

FEATURE_REL = ".brain/kb/kb/products/p/features/2026-01-01-demo.md"
FEATURE = "---\nid: 2026-01-01-demo\ntitle: Header Title\nstatus: proposed\n---\n" + SPEC.split("---\n", 2)[2].replace("# Spec: Demo", "# Spec: Feature Demo")


class BrainSpecTest(WorkTest):
    """The spec bridge (C2): work.py with a fake Brain plugin on PATH."""

    def brain(self, code=0, out="", replies=None):
        self.bin, self.log = make_fake_plugin(self.tmp, code, out, replies=replies)
        self.path = [str(self.bin)]

    def setUp(self):
        super().setUp()
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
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

    def test_new_spec_passes_template_body(self):
        self.brain()
        copy = self.tmp / "body-copy.md"
        (self.bin / "brain").write_text(f'#!/bin/sh\n[ "$1" = enabled ] && exit 0\ncp "$5" "{copy}"\n')
        self.ok("new-spec", "--title", "T")
        body = copy.read_text()
        self.assertTrue(body.startswith("# Spec: T"), body[:40])
        self.assertNotIn("---", body.splitlines()[0])
        self.assertNotIn("{{title}}", body)

    def message(self, spec):
        """The lines of check-spec's approval message: what the user sees."""
        out = self.ok("check-spec", spec)
        return out.split("filled in ==\n", 1)[1].split("\n== end of approval message ==", 1)[0].splitlines()

    def test_unavailable_brain_is_told_in_the_approval_message(self):
        self.brain(7, "this repo is linked to no KB. Fix: brain link.")
        path = self.repo / "work" / "specs" / f"{TODAY}-t.md"
        out = self.ok("new-spec", "--title", "T")
        self.assertTrue(path.is_file())
        self.assertNotIn("rain", out.replace(str(self.repo), ""))  # told once, in the message the user approves
        path.write_text(SPEC.replace("# Spec: Demo", "# Spec: T"))
        lines = self.message(str(path))
        at = next(i for i, l in enumerate(lines) if l.startswith("Review: "))
        self.assertTrue(lines[at + 1].startswith("brain: unavailable. "), lines)
        self.assertEqual(lines[at + 2], f'When Brain works again: brain new-feature --title "T" --body-file {path}, then rm {path}')
        subprocess.run(["git", "add", str(path)], cwd=self.repo, check=True, env=ENV)
        self.assertIn(f"then git rm {path}", "\n".join(self.message(str(path))))

    def test_approval_message_names_no_brain_when_it_is_on_or_off(self):
        for setup in (lambda: None, self.brain):
            setup()
            self.assertNotIn("rain", "\n".join(self.message(SPEC_REL)).replace(str(self.repo), ""))

    def test_a_feature_that_is_not_published_is_told_in_the_approval_message(self):
        self.feature()
        cases = ((lambda: None, "the Brain plugin is not loaded here"),
                 (lambda: self.brain(7, "the KB is gone. Fix: brain clone."), "the KB is gone. Fix: brain clone"),
                 (lambda: self.brain(replies={"publish": (1, "one\nERROR: fetch failed. Fix: try later.\n")}),
                  "fetch failed. Fix: try later"))
        for setup, why in cases:
            setup()
            told = [l for l in self.message(FEATURE_REL) if l.startswith("Not published: ")]
            self.assertEqual(len(told), 1, why)
            self.assertIn(why, told[0])
        self.brain(replies={"publish": (0, "")})
        self.assertNotIn("Not published", "\n".join(self.message(FEATURE_REL)))

    def test_a_partial_publish_says_the_feature_is_published(self):
        self.feature()
        error = ("NOT published: glossary.md. They are back in /x/.brain/kb as uncommitted edits; the feature and decision "
                 "files of this publish are published. These docs describe code that is not on origin/main yet. "
                 "Fix: push main, then run brain publish again.")
        self.brain(replies={"publish": (1, f"Published: published abc1234 to origin/main\nERROR: {error}\n")})
        out = self.ok("check-spec", FEATURE_REL)
        self.assertIn("WARNING: brain publish failed (exit 1)", out)
        self.assertTrue(out.strip().splitlines()[-1].startswith("Spec OK: "))
        self.assertEqual([l for l in self.message(FEATURE_REL) if l.startswith("Not published: ")],
                         [f"Not published: other doc edits in .brain/kb. The spec itself is published. {error}"])
        self.brain(replies={"publish": (1, "Published: published abc1234, waits for the merge of feat: <link>\n"
                                           "ERROR: publish: git push failed: x. Fix: y.\n")})
        self.assertIn("Not published: the shared KB may not have this version of the spec, because `brain publish` failed: "
                      "publish: git push failed: x. Fix: y.", self.message(FEATURE_REL))

    def test_from_inside_the_kb_folder_commands_run_in_the_product(self):
        self.brain()
        kb = self.repo / ".brain" / "kb"
        feature = self.feature()
        subprocess.run(["git", "init", "-q", str(kb)], check=True, env=ENV)  # the KB worktree is a git repo of its own
        where = self.tmp / "where"
        (self.bin / "brain").write_text(f'#!/bin/sh\necho "$1 $PWD" >> "{where}"\n')
        for spec in (feature.relative_to(kb), feature, FEATURE_REL):
            p = self.work("check-spec", str(spec), cwd=kb)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertTrue(p.stdout.rstrip().endswith(f"Spec OK: {feature}"), p.stdout)
        self.work("brain", "publish", cwd=kb / "kb")
        self.assertEqual(set(where.read_text().splitlines()), {f"enabled {self.repo}", f"publish {self.repo}"})
        self.work("settings", "set", "spec_review", "off", cwd=kb)
        self.assertFalse((kb / "work").exists())
        self.assertTrue((self.repo / "work" / "settings.json").is_file())

    def test_new_spec_off_unchanged(self):
        out = self.ok("new-spec", "--title", "T")
        self.assertTrue(out.startswith(f"Created {self.repo}/work/specs/{TODAY}-t.md\n"))
        self.assertNotIn("brain", out.replace(str(self.repo), ""))

    def test_check_spec_publishes(self):
        self.brain()
        out = self.ok("check-spec", SPEC_REL)
        self.assertEqual(self.calls()[-1], "publish")
        self.assertTrue(out.strip().splitlines()[-1].startswith("Spec OK: "))
        self.feature()
        self.assertTrue(self.ok("check-spec", FEATURE_REL).strip().splitlines()[-1].startswith("Spec OK: "))
        self.assertEqual(self.calls()[-1], "publish")

    def test_check_spec_publish_failure_is_warning(self):
        self.brain(replies={"publish": (1, "boom\n")})
        out = self.ok("check-spec", SPEC_REL)
        self.assertIn("WARNING: brain publish failed (exit 1)", out)
        self.assertTrue(out.strip().splitlines()[-1].startswith("Spec OK: "))

    def test_check_spec_message_comes_after_publish_warning(self):
        self.brain(replies={"publish": (1, "boom\n")})
        out = self.ok("check-spec", SPEC_REL)
        self.assertLess(out.index("WARNING: brain publish failed"), out.index(f"Spec: {SPEC_REL}"))

    def test_check_spec_broken_settings_publishes_nothing(self):
        self.brain()
        (self.repo / "work" / "settings.json").write_text("{bad")
        self.fails("work/settings.json is not valid JSON", "check-spec", SPEC_REL)
        self.assertNotIn("publish", self.calls())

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
        real = self.repo / "work/specs/.brain/kb/x.md"  # a real, approvable spec: the gate skips its prompt for it
        real.parent.mkdir(parents=True)
        real.write_text(SPEC.replace("status: approved", "status: draft"))
        states = ((lambda: None, "is not under work/specs/"), (self.brain, "is a Brain feature"),
                  (lambda: self.brain(7, "this repo is linked to no KB. Fix: brain link."), "is not under work/specs/"))
        for setup, msg in states:
            setup()
            for arg in (FEATURE_REL, "work/specs/.brain/kb/x.md", ".brain/kb/x.md"):
                p = self.work("approve-spec", arg)
                self.assertEqual(p.returncode, 1, p.stdout)
                self.assertIn(msg, p.stdout)
            self.assertIn("status: draft", real.read_text())

    def test_approve_spec_never_runs_accept(self):
        self.brain()
        self.feature()
        self.work("approve-spec", FEATURE_REL)
        self.assertIn("enabled", self.calls())
        self.assertFalse([c for c in self.calls() if c.startswith("accept")])

    def test_new_plan_accepts_waiting_and_accepted(self):
        for word in ("waiting", "accepted"):
            self.brain(replies={"status": (0, word + "\n")})
            make_fake_plugin(self.tmp, 0, "", replies={"status": (0, word + "\n")}, err="WARNING: x\n")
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

    def test_new_plan_refuses_with_real_cause(self):
        self.feature()
        self.fails("written with the Brain plugin, which is not loaded here", "new-plan", "--spec", FEATURE_REL)
        self.brain(replies={"status": (1, "ERROR: No feature at x. If it was written in another worktree, run brain publish there.\n")})
        out = self.fails("brain status failed: No feature at x", "new-plan", "--spec", FEATURE_REL)
        self.assertNotIn("there.. Fix", out)
        self.assertEqual(len([c for c in self.calls() if c == "enabled"]), 1, "brain enabled asked once")
        self.brain(replies={"status": (0, "dropped\n")})
        out = self.fails("the feature is dropped. Fix: write a new spec with work.py new-spec", "new-plan", "--spec", FEATURE_REL)
        self.assertNotIn("accept", out)

    def test_new_plan_refuses_with_real_cause_outside_work_specs(self):
        doc = self.repo / "docs" / "x.md"
        doc.parent.mkdir()
        doc.write_text(FEATURE)
        self.fails("is not under work/specs/", "new-plan", "--spec", "docs/x.md")
        self.brain(replies={"status": (0, "waiting\n")})
        self.fails("is not under work/specs/", "new-plan", "--spec", "docs/x.md")
        self.assertFalse([c for c in self.calls() if c.startswith("status")], self.calls())

    def test_check_with_feature_spec_names_real_cause(self):
        self.feature()
        self.write_plan(*valid_tasks())
        self.plan.write_text(self.plan.read_text().replace(SPEC_REL, FEATURE_REL))
        self.assertIn("written with the Brain plugin, which is not loaded here", self.work("check", PLAN_REL).stdout)
        self.brain(7, "this repo is linked to no KB. Fix: brain link.")
        self.assertIn("Brain is unavailable: this repo is linked to no KB. Fix: brain link, so work.py cannot ask Brain", self.work("check", PLAN_REL).stdout)
        self.brain(replies={"status": (1, "ERROR: bad\n")})
        self.assertIn("brain status failed: bad", self.work("check", PLAN_REL).stdout)
        self.brain(replies={"status": (0, "\n")})
        self.assertIn("work.py does not know", self.work("check", PLAN_REL).stdout)
        self.brain(replies={"status": (0, "dropped\n")})
        self.assertIn("the feature is dropped", self.work("check", PLAN_REL).stdout)

    def test_new_plan_title_falls_back_to_file_stem(self):
        self.brain(replies={"status": (0, "waiting\n")})
        f = self.feature()
        f.write_text(FEATURE.replace("# Spec: Feature Demo\n", ""))
        self.ok("new-plan", "--spec", FEATURE_REL)
        self.assertIn("title: 2026-01-01-demo\n", (self.repo / "work" / "plans" / f"{TODAY}-2026-01-01-demo.md").read_text())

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

    def test_set_doing_mark_failure_is_warning(self):
        self.brain(replies={"status": (0, "waiting\n"), "mark-feature": (1, "x\n")})
        self.feature()
        self.write_plan(*valid_tasks())
        self.plan.write_text(self.plan.read_text().replace(SPEC_REL, FEATURE_REL))
        out = self.ok("set", PLAN_REL, "1", "doing")
        self.assertIn("WARNING: brain mark-feature failed", out)
        self.assertIn("- Status: doing", self.plan.read_text())

    def test_set_doing_marks_when_feature_file_missing(self):
        self.brain(replies={"mark-feature": (0, "")})
        self.write_plan(*valid_tasks())
        self.plan.write_text(self.plan.read_text().replace(SPEC_REL, FEATURE_REL))
        self.ok("set", PLAN_REL, "1", "doing")
        self.assertIn(f"mark-feature {self.repo / FEATURE_REL}", self.calls())
        self.brain(replies={"mark-feature": (1, "ERROR: no such feature\nEXIT CODE: 1\n")})
        out = self.ok("set", PLAN_REL, "2", "doing")
        self.assertIn("WARNING: brain mark-feature failed", out)
        self.assertNotIn("EXIT CODE", out)
        self.assertIn("- Status: doing", self.plan.read_text())

    def test_missing_feature_file_names_kb_worktree(self):
        self.brain(replies={"status": (0, "waiting\n")})
        self.fails("is not in this worktree's .brain/kb. Fix: run brain publish", "new-plan", "--spec", FEATURE_REL)
        self.write_plan(*valid_tasks())
        self.plan.write_text(self.plan.read_text().replace(SPEC_REL, FEATURE_REL))
        self.assertIn("is not in this worktree's .brain/kb", self.work("check", PLAN_REL).stdout)

    def test_missing_feature_file_when_brain_off_or_unavailable(self):
        self.fails("is not in this worktree: this spec was written with the Brain plugin", "new-plan", "--spec", FEATURE_REL)
        self.brain(7, "the KB worktree .brain/kb could not be created: offline")
        self.write_plan(*valid_tasks())
        self.plan.write_text(self.plan.read_text().replace(SPEC_REL, FEATURE_REL))
        for out in (self.fails("Brain is unavailable", "new-plan", "--spec", FEATURE_REL), self.work("check", PLAN_REL).stdout):
            self.assertIn("Brain is unavailable", out)
            self.assertIn("could not be created: offline", out)
            self.assertNotIn("run brain publish", out)

    def test_missing_feature_file_pulls_with_status(self):
        self.brain()
        (self.bin / "brain").write_text(f'#!/bin/sh\n[ "$1" = enabled ] && exit 0\nmkdir -p "$(dirname "$2")" && cat > "$2" <<\'EOF\'\n{FEATURE}EOF\necho waiting\n')
        self.ok("new-plan", "--spec", FEATURE_REL)

    def test_status_failure_names_error_line_not_pull_line(self):
        self.brain()
        (self.bin / "brain").write_text('#!/bin/sh\n[ "$1" = enabled ] && exit 0\necho "KB may be behind: x" >&2\necho "ERROR: No feature at x. If it was written in another worktree, run brain publish there." >&2\nexit 1\n')
        self.feature()
        out = self.fails("brain status failed: No feature at x", "new-plan", "--spec", FEATURE_REL)
        self.assertNotIn("there.. Fix", out)

    def test_exit_code_line_once_when_brain_fails(self):
        self.brain(replies={"new-feature": (1, "ERROR: x\nEXIT CODE: 1\n")})
        self.assertEqual(self.fails("ERROR: x", "new-spec", "--title", "T").count("EXIT CODE"), 1)

    def test_import_line_is_shell_safe(self):
        self.brain(7, "no KB")
        spec = self.repo / SPEC_REL
        spec.write_text(spec.read_text().replace("# Spec: Demo", '# Spec: Say "hi" $HOME'))
        out = self.ok("check-spec", SPEC_REL)
        line = next(l for l in out.splitlines() if l.startswith("When Brain works again"))
        arg = line.split("--title ", 1)[1].split(" --body-file", 1)[0]
        got = subprocess.run(["sh", "-c", f"printf %s {arg}"], stdout=subprocess.PIPE, text=True, env={"HOME": "/x"}).stdout
        self.assertEqual(got, 'Say "hi" $HOME')

    def test_check_spec_on_headerless_feature(self):
        self.brain()
        f = self.feature()
        f.write_text(FEATURE.split("---\n", 2)[2])
        self.assertTrue(self.ok("check-spec", FEATURE_REL).strip().splitlines()[-1].startswith("Spec OK: "))
        spec = self.repo / SPEC_REL
        spec.write_text(spec.read_text().split("---\n", 2)[2])
        self.fails("no header block", "check-spec", SPEC_REL)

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


if __name__ == "__main__":
    unittest.main()
