"""Tests for plugins/clear-coding/scripts/eval_run.py: which plugins a run loads.

Run: cd <repo> && python3 -m unittest discover -s testing/tests -v
A stub `claude` on PATH records its arguments and prints one result event, so no model runs.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EVAL_RUN = Path(__file__).resolve().parents[2] / "plugins" / "clear-coding" / "scripts" / "eval_run.py"
STUB = """#!/bin/sh
printf '%s\\n' "$@" > "$STUB_ARGS"
echo '{"type":"result","session_id":"s1","result":"ok"}'
"""
EVAL = '## Setup\n\n```sh\ntouch "$DIR/file"\n```\n\n## Prompt\n\nhi\n'


def plugin(folder):
    (folder / ".claude-plugin").mkdir(parents=True)
    (folder / ".claude-plugin" / "plugin.json").write_text("{}")
    return str(folder.resolve())


class PluginDirsTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.repo = tmp / "repo"
        self.want = [plugin(self.repo / "plugins" / "a"), plugin(self.repo / "plugins" / "b"), plugin(tmp / "extra")]
        (self.repo / "plugins" / "notes").mkdir()  # no manifest: not a plugin
        stub = tmp / "bin" / "claude"
        stub.parent.mkdir()
        stub.write_text(STUB)
        stub.chmod(0o755)
        self.args_file = tmp / "args.txt"
        self.env = os.environ | {"PATH": f"{stub.parent}:{os.environ['PATH']}", "STUB_ARGS": str(self.args_file)}
        self.eval, self.out = tmp / "e.md", tmp / "out"
        self.eval.write_text(EVAL)

    def run_eval(self, *args):
        return subprocess.run([sys.executable, str(EVAL_RUN), *args], capture_output=True, text=True, env=self.env)

    def loaded(self):
        argv = self.args_file.read_text().splitlines()
        return [argv[i + 1] for i, arg in enumerate(argv) if arg == "--plugin-dir"]

    def test_loads_every_plugin_of_the_repo_plus_extras_and_a_reply_keeps_them(self):
        p = self.run_eval(str(self.eval), "--model", "m", "--repo", str(self.repo), "--plugin-dir", self.want[2],
                          "--out", str(self.out))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(self.loaded(), self.want)
        p = self.run_eval("--out", str(self.out), "--reply", "next")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(self.loaded(), self.want)

    def test_a_plugin_dir_without_a_manifest_is_refused_with_the_fix(self):
        p = self.run_eval(str(self.eval), "--model", "m", "--repo", str(self.repo),
                          "--plugin-dir", str(self.repo / "plugins" / "notes"), "--out", str(self.out))
        self.assertEqual(p.returncode, 1)
        self.assertIn("has no .claude-plugin/plugin.json. Give the plugin's own folder", p.stderr)


if __name__ == "__main__":
    unittest.main()
