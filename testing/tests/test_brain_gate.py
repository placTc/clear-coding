"""Tests for work.py's Brain gate: `work.py brain` and `work.py brain publish [--check]` (C1).

make_fake_plugin() builds <tmp>/brainfake/{.claude-plugin/plugin.json,bin/brain}; bin/brain logs its argv to
<tmp>/<dirname>.log and replies from <tmp>/<dirname>.reply (exit code on line 1, output after;
<dirname>.reply.<cmd> for a command other than enabled, <dirname>.reply.err is printed to stderr first). PATH is built from scratch so a
Brain plugin loaded in the running session never leaks in.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WORK_PY = Path(__file__).resolve().parents[2] / "plugins" / "clear-coding" / "scripts" / "work.py"
DOCS = "docs: follow this project's own docs instructions; if it has none, skip this step and do not mention the skipped step in your reply\n"

FAKE = """#!/bin/sh
echo "$@" >> "{log}"
f="{reply}"
[ -f "$f.$1" ] && f="$f.$1"
[ -f "{reply}.err" ] && cat "{reply}.err" >&2
tail -n +2 "$f"
exit "$(head -n1 "$f")"
"""


def make_fake_plugin(tmp, code=0, out="", name="brain", dirname="brainfake", replies=None, err=None):
    """Returns (plugin bin dir, log file). `enabled` replies `out` and exits `code`; `replies` maps another
    command to (code, out); `err` is printed to stderr first."""
    tmp = Path(tmp).resolve()
    plug = tmp / dirname
    (plug / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (plug / "bin").mkdir(exist_ok=True)
    (plug / ".claude-plugin" / "plugin.json").write_text('{"name": "%s"}' % name)
    log, reply = tmp / f"{dirname}.log", tmp / f"{dirname}.reply"
    reply.write_text(f"{code}\n{out}")
    for cmd, (c, o) in (replies or {}).items():
        Path(f"{reply}.{cmd}").write_text(f"{c}\n{o}")
    if err:
        Path(f"{reply}.err").write_text(err)
    b = plug / "bin" / "brain"
    b.write_text(FAKE.format(log=log, reply=reply))
    b.chmod(0o755)
    return plug / "bin", log


def work(cwd, path_dirs, *args):
    env = {"PATH": os.pathsep.join([str(d) for d in path_dirs] + ["/usr/bin", "/bin"]), "HOME": str(cwd)}
    r = subprocess.run([sys.executable, str(WORK_PY), *args], cwd=cwd, env=env, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return r.returncode, r.stdout


class BrainGateTest(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name).resolve()
        self.addCleanup(self._t.cleanup)

    def test_off_without_plugin_on_path(self):
        self.assertEqual(work(self.tmp, [], "brain"), (0, DOCS))

    def test_plugin_on_path_but_enabled_exit_1_silent_is_off(self):
        bin_, _ = make_fake_plugin(self.tmp, 1)
        self.assertEqual(work(self.tmp, [bin_], "brain"), (0, DOCS))

    def test_symlink_first_on_path_is_off(self):
        bin_, log = make_fake_plugin(self.tmp)
        link = self.tmp / "local" / "bin"
        link.mkdir(parents=True)
        (link / "brain").symlink_to(bin_ / "brain")  # a bare symlink dir: not a plugin's bin/
        self.assertEqual(work(self.tmp, [link], "brain"), (0, DOCS))
        self.assertFalse(log.exists())

    def test_plugin_named_otherwise_is_off(self):
        bin_, log = make_fake_plugin(self.tmp, name="other")
        self.assertEqual(work(self.tmp, [bin_], "brain"), (0, DOCS))
        self.assertFalse(log.exists())

    def test_on_prints_bin_path_on_line_2(self):
        bin_, log = make_fake_plugin(self.tmp)
        self.assertEqual(work(self.tmp, [bin_], "brain"), (0, f"brain: on\nbrain bin: {bin_ / 'brain'}\n"))
        self.assertEqual(log.read_text(), "enabled\n")

    def test_enabled_exit_1_with_output_is_unavailable(self):
        bin_, _ = make_fake_plugin(self.tmp, 1, "odd")
        self.assertIn("unavailable", work(self.tmp, [bin_], "brain")[1])

    def test_unavailable_line_shows_reason_and_fix(self):
        bin_, _ = make_fake_plugin(self.tmp, 7, "this repo is linked to no KB. Fix: brain link.")
        code, out = work(self.tmp, [bin_], "brain")
        self.assertEqual(code, 0)
        self.assertEqual(out, "brain: unavailable. Brain is on for this project but cannot be used: this repo is "
                              "linked to no KB. Fix: brain link. Brain steps are skipped; the rest of the work goes on.\n")

    def test_stderr_noise_does_not_replace_the_stdout_reason(self):
        bin_, _ = make_fake_plugin(self.tmp, 7, "the KB worktree could not be created. Fix: brain where.",
                                   err="Cloned https://kb.example/kb.git to /x/kbs/kb\n")
        out = work(self.tmp, [bin_], "brain")[1]
        self.assertIn("the KB worktree could not be created. Fix: brain where.", out)
        self.assertNotIn("Cloned", out)

    def test_enabled_exit_1_only_stderr_is_unavailable(self):
        bin_, _ = make_fake_plugin(self.tmp, 1, "", err="Traceback (most recent call last)\n")
        self.assertIn("unavailable", work(self.tmp, [bin_], "brain")[1])

    def test_old_brain_without_enabled_says_update(self):
        bin_, _ = make_fake_plugin(self.tmp, 2, "usage: brain [-h] ...")
        self.assertIn("Fix: update the Brain plugin", work(self.tmp, [bin_], "brain")[1])

    def test_runs_the_found_bin_not_first_on_path(self):
        bin_, log = make_fake_plugin(self.tmp)
        bare = self.tmp / "bare"
        bare.mkdir()
        bare_log = self.tmp / "bare.log"
        (bare / "brain").write_text(f'#!/bin/sh\necho "$@" >> "{bare_log}"\nexit 0\n')
        (bare / "brain").chmod(0o755)
        log.unlink(missing_ok=True)
        self.assertEqual(work(self.tmp, [bare, bin_], "brain")[1].splitlines()[0], "brain: on")
        self.assertFalse(bare_log.exists())
        self.assertEqual(log.read_text(), "enabled\n")

    def test_brain_publish_relays_output_and_exit(self):
        bin_, log = make_fake_plugin(self.tmp, replies={"publish": (6, "rebase conflicted\nEXIT CODE: 6\n")})
        self.assertEqual(work(self.tmp, [bin_], "brain", "publish", "--check"), (6, "rebase conflicted\nEXIT CODE: 6\n"))
        self.assertEqual(log.read_text().splitlines(), ["enabled", "publish --check"])

    def test_brain_publish_off_prints_state_and_exits_0(self):
        self.assertEqual(work(self.tmp, [], "brain", "publish"), (0, DOCS))

    def test_non_utf8_reason_still_exit_0(self):
        bin_, _ = make_fake_plugin(self.tmp, 7)
        (self.tmp / "brainfake.reply").write_bytes(b"7\nclone failed: \xff. Fix: x.\n")
        code, out = work(self.tmp, [bin_], "brain")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("brain: unavailable."))

    def test_symlinked_path_dir_is_on(self):
        bin_, _ = make_fake_plugin(self.tmp)
        (self.tmp / "lnk").symlink_to(bin_)
        self.assertEqual(work(self.tmp, [self.tmp / "lnk"], "brain"), (0, f"brain: on\nbrain bin: {bin_ / 'brain'}\n"))

    def test_brain_publish_without_check_relays(self):
        bin_, log = make_fake_plugin(self.tmp, replies={"publish": (0, "Published: x\n")})
        self.assertEqual(work(self.tmp, [bin_], "brain", "publish"), (0, "Published: x\n"))
        self.assertEqual(log.read_text().splitlines(), ["enabled", "publish"])

    def test_brain_publish_unavailable_prints_state_and_exits_0(self):
        bin_, log = make_fake_plugin(self.tmp, 7, "this repo is linked to no KB. Fix: brain link.")
        code, out = work(self.tmp, [bin_], "brain", "publish")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("brain: unavailable."))
        self.assertEqual(log.read_text().splitlines(), ["enabled"])

    def test_state_always_exit_0(self):
        for code in (0, 1, 2, 7, 9):
            bin_, _ = make_fake_plugin(self.tmp, code, "x")
            self.assertEqual(work(self.tmp, [bin_], "brain")[0], 0)


if __name__ == "__main__":
    unittest.main()
