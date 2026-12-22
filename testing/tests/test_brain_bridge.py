"""The work.py bridge against the real Brain (C5). Skipped unless BRAIN_PLUGIN_DIR is <brain checkout>/plugins/brain.

Use a frozen clone as that checkout: the fixture comes from its testing/tests/make_fixture.py.
"""
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # for test_work, also when run by file path
from test_work import SPEC, WORK_PY

PLUGIN = os.environ.get("BRAIN_PLUGIN_DIR")


@unittest.skipUnless(PLUGIN, "set BRAIN_PLUGIN_DIR=<brain>/plugins/brain")
class RealBrainTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name).resolve()
        plugin = Path(PLUGIN).resolve()
        # Built from nothing: no KB, gate or CI variable of this session may reach Brain.
        self.env = {"PATH": f"{plugin / 'bin'}:/usr/bin:/bin", "HOME": str(self.tmp), "BRAIN_KB_ROOT": str(self.tmp / "kbs"),
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
        self.product = self.tmp / "billing"
        self.run_(sys.executable, str(plugin.parents[1] / "testing" / "tests" / "make_fixture.py"), str(self.tmp), "--no-drift", cwd=self.tmp)

    def run_(self, *cmd, code=0, cwd=None):
        p = subprocess.run(cmd, cwd=cwd or self.product, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertEqual(p.returncode, code, f"{cmd}:\n{p.stdout}")
        return p.stdout

    def work(self, *args, code=0):
        return self.run_(sys.executable, str(WORK_PY), *args, code=code)

    def remote(self, path):
        return self.run_("git", "--git-dir", str(self.tmp / "remotes" / "brain.git"), "show", f"main:{path}")

    def created(self, out):
        return Path(re.search(r"(?m)^Created (\S+\.md)", out).group(1))

    def test_spec_to_marker(self):
        self.run_("git", "checkout", "-q", "-b", "feature/invoice-export")  # mark-feature marks no default branch
        feature = self.created(self.work("new-spec", "--title", "Invoice export"))
        rel = f"kb/products/billing/features/{feature.name}"
        self.assertTrue(str(feature).endswith(f"/.brain/kb/{rel}"), feature)
        self.assertIn("status: proposed", self.remote(rel))

        header = feature.read_text().split("---\n", 2)[1]
        feature.write_text(f"---\n{header}---\n" + SPEC.split("---\n", 2)[2])
        out = self.work("check-spec", str(feature))
        self.assertIn("Published:", out)
        self.assertTrue(out.rstrip().endswith(f"Spec OK: {feature}"), out)
        self.assertIn("Export refuses an empty report.", self.remote(rel))
        kb = feature.parents[4]  # a model that did `cd` into the KB folder still publishes
        feature.write_text(feature.read_text().replace("Export refuses an empty report.", "Export refuses an empty list."))
        inside = subprocess.run([sys.executable, str(WORK_PY), "check-spec", rel], cwd=kb, env=self.env, text=True, capture_output=True)
        self.assertIn("Published:", inside.stdout, inside.stderr)
        self.assertIn("Export refuses an empty list.", self.remote(rel))

        out = self.work("approve-spec", str(feature), code=1)
        accept = shlex.split(re.search(r"Fix: run (.+) \(a person confirms it\)", out).group(1))
        self.assertEqual(accept[1:], ["accept", str(feature)])
        self.assertIn("status = waiting", self.run_(*accept))
        self.assertIn("status: waiting", self.remote(rel))

        plan = self.created(self.work("new-plan", "--spec", str(feature)))
        self.work("set", str(plan), "1", "doing")
        marker = self.run_("git", "show", f"HEAD:.brain/features/{feature.stem}")
        self.assertEqual(marker.splitlines()[0], "Invoice export")  # Brain 0.3.0 adds a second line

    def test_kb_that_cannot_be_cloned(self):
        for name in ("billing/.brain", "kbs", "remotes"):
            shutil.rmtree(self.tmp / name)
        toml = self.product / "brain.toml"
        toml.write_text(re.sub(r'(?m)^kb = .*$', f'kb = "{self.tmp}/gone.git"', toml.read_text()))
        self.assertTrue(self.work("brain").startswith("brain: unavailable. "))
        out = self.work("new-spec", "--title", "Invoice export")
        spec = self.created(out)
        self.assertEqual(spec.parent, self.product / "work" / "specs")
        spec.write_text(SPEC)
        self.assertRegex(self.work("check-spec", str(spec)), r"\nReview: .+\nbrain: unavailable\. .+\nWhen Brain works again: brain new-feature ")


if __name__ == "__main__":
    unittest.main()
