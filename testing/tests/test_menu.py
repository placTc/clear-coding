"""Tests for `work.py menu`: the finishing menu, printed with its facts filled in."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import test_hooks as th
from test_brain_gate import make_fake_plugin, work

PUBLISH = ("Options 1 and 2 first publish the KB edits in this folder to the shared KB, also edits from earlier sessions. "
           "That may add a small commit to the branch. If it fails, nothing is merged or pushed and I ask you. "
           "Option 4 deletes nothing until the KB edits are published or discarded.")
BRAIN_WORDS = re.compile(r"(?i)brain|\bKB\b")


def menu(*facts, base="main", n=2):
    its = f"its {n} commit{'' if n == 1 else 's'}"
    return "\n".join([
        f"Branch feature: {n} commit{'' if n == 1 else 's'} ahead of {base}. Tests: `<test command>` -> <summary line>.",
        *facts,
        "",
        "What should I do with this branch?",
        f"1. Merge it into {base} here, on this machine. The branch is kept.",
        f"2. Push it to origin and prepare a merge request into {base}.",
        "3. Keep it as it is. Nothing changes.",
        f"4. Discard it: delete the branch and {its} for good. You must type the word discard.",
        "",
        "Reply with 1, 2, 3 or 4.", ""])


class MenuTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name).resolve()
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        (self.repo / "a.txt").write_text("a\n")
        (self.repo / "b.txt").write_text("b\n")
        self.git("add", "a.txt", "b.txt")
        self.commit("base")

    def git(self, *args, cwd=None):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       cwd=cwd or self.repo, check=True, capture_output=True)

    def commit(self, msg, cwd=None):
        self.git("commit", "-q", "--allow-empty", "-m", msg, cwd=cwd)

    def feature(self, commits=2):
        self.git("checkout", "-q", "-b", "feature")
        for i in range(commits):
            self.commit(f"c{i}")

    def worktree(self):
        wt = self.tmp / "wt"
        self.git("worktree", "add", "-q", "-b", "feature", str(wt))
        for i in range(2):
            self.commit(f"c{i}", cwd=wt)
        return wt

    def run_menu(self, *args, cwd=None, path=()):
        return work(cwd or self.repo, list(path), "menu", *args)

    def assert_menu(self, expected, **kw):
        code, out = self.run_menu(**kw)
        self.assertEqual((code, out), (0, expected))
        return out

    def assert_no_brain_words(self, out):
        self.assertIsNone(BRAIN_WORDS.search(out), out)

    def assert_error(self, *words, args=(), cwd=None):
        code, out = self.run_menu(*args, cwd=cwd)
        self.assertEqual(code, 1, out)
        self.assertTrue(out.startswith("ERROR: "), out)
        self.assertNotIn("Reply with", out)
        for word in words:
            self.assertIn(word, out)
        self.assert_no_brain_words(out)

    def test_plain_branch(self):
        self.feature()
        self.assert_no_brain_words(self.assert_menu(menu()))

    def test_one_commit(self):
        self.feature(1)
        self.assert_menu(menu(n=1))

    def test_uncommitted_files_also_from_a_subfolder(self):
        self.feature()
        (self.repo / "a.txt").write_text("changed\n")
        (self.repo / "b.txt").unlink()
        (self.repo / "new.txt").write_text("n\n")
        (self.repo / "added.txt").write_text("n\n")
        self.git("add", "added.txt")
        line = ("Not committed: a.txt (modified); added.txt (new file); b.txt (deleted); new.txt (new file). "
                "Options 1 and 2 do not include these.")
        self.assert_no_brain_words(self.assert_menu(menu(line)))
        (self.repo / "sub").mkdir()
        self.assert_menu(menu(line), cwd=self.repo / "sub")

    def test_more_than_10_paths(self):
        self.feature()
        for i in range(12):
            (self.repo / f"f{i:02}").write_text("x")
        paths = "; ".join(f"f{i:02} (new file)" for i in range(10))
        self.assert_menu(menu(f"Not committed: {paths}; and 2 more. Options 1 and 2 do not include these."))

    def test_nothing_committed_but_uncommitted_work_shows_the_menu(self):
        self.feature(0)
        (self.repo / "new.txt").write_text("n\n")
        self.assert_menu(menu("Not committed: new.txt (new file). Options 1 and 2 do not include these.", n=0))

    def test_worktree_without_brain(self):
        wt = self.worktree()
        line = f"Worktree: {wt}. Options 1 and 4 also remove this folder, and option 2 does if the push works."
        self.assert_no_brain_words(self.assert_menu(menu(line), cwd=wt))

    def test_worktree_with_kb_and_brain_off_is_kept(self):
        wt = self.worktree()
        (wt / ".brain" / "kb").mkdir(parents=True)
        line = f"Worktree: {wt}. It is kept, and option 4 deletes nothing, because {wt}/.brain/kb may hold unpublished edits."
        out = self.assert_menu(menu(line), cwd=wt)
        self.assert_no_brain_words(out.replace(f"{wt}/.brain/kb", ""))

    def test_brain_on_in_a_worktree(self):
        wt = self.worktree()
        (wt / ".brain" / "kb").mkdir(parents=True)
        removed = f"Worktree: {wt}. Options 1 and 4 also remove this folder, and option 2 does if the push works."
        by_1 = f"Worktree: {wt}. Option 1 also removes this folder, and option 2 does if the push works."
        for reply, facts in (((1, "Not published:\n  f.md\n"), [by_1, PUBLISH]),
                             ((0, "Nothing to publish.\n"), [removed]),
                             ((6, "ERROR: rebase conflicted\n"), [by_1, PUBLISH]),
                             ((0, ""), [removed])):  # the exit code decides, not the words
            with self.subTest(reply=reply):
                bin_, log = make_fake_plugin(self.tmp, replies={"publish": reply})
                log.unlink(missing_ok=True)
                self.assert_menu(menu(*facts), cwd=wt, path=[bin_])
                self.assertEqual(log.read_text().splitlines(), ["enabled", "publish --check"])

    def test_a_worktree_with_uncommitted_files_is_kept(self):
        wt = self.worktree()
        (wt / "new.txt").write_text("n\n")
        self.assert_menu(menu("Not committed: new.txt (new file). Options 1 and 2 do not include these.",
                              f"Worktree: {wt}. It is kept, and option 4 deletes nothing, because files are not committed."), cwd=wt)

    def test_the_stop_hook_reads_the_real_output(self):
        run_stop = lambda out, last: th.StopNudgeTest.run_stop(self, [
            th.user("finish"), th.OPENED, th.use("m", "Bash", {"command": "work.py menu"}), th.result("m", out), th.say(last)], last=last)
        wt = self.worktree()
        printed = self.run_menu(cwd=wt)[1]
        reply = printed.replace("<test command>", "make test").replace("<summary line>", "OK")
        self.assertEqual(run_stop(printed, reply), "")
        self.assertIn(f"Worktree: {wt}", run_stop(printed, reply.replace("Worktree: ", "Folder: ")))
        self.git("worktree", "remove", str(wt))
        self.git("checkout", "-q", "-b", "empty")
        self.assertEqual(run_stop(self.run_menu()[1], "The branch empty has nothing that main does not have."), "")

    def test_brain_on_in_a_plain_checkout(self):
        self.feature()
        for code, facts in ((1, [PUBLISH]), (0, [])):
            with self.subTest(code=code):
                bin_, log = make_fake_plugin(self.tmp, replies={"publish": (code, "")})
                log.unlink(missing_ok=True)
                self.assert_menu(menu(*facts), path=[bin_])
                self.assertEqual(log.read_text().splitlines(), ["enabled", "publish --check"])

    def test_brain_unavailable_in_a_plain_checkout(self):
        self.feature()
        bin_, _ = make_fake_plugin(self.tmp, 7, "no KB. Fix: brain link.")
        self.assert_no_brain_words(self.assert_menu(menu(), path=[bin_]))

    def test_base_option(self):
        self.git("branch", "develop")
        self.feature()
        self.assertEqual(self.run_menu("--base", "develop"), (0, menu(base="develop")))

    def test_on_a_branch_that_is_not_finished(self):
        self.assert_error("Ask the user which branch to finish")  # main
        self.git("checkout", "-q", "-b", "master")
        self.assert_error("Ask the user which branch to finish")
        self.git("checkout", "-q", "-b", "develop")
        self.assert_error("Ask the user which branch to finish", args=("--base", "develop"))
        self.git("checkout", "-q", "--detach")
        self.assert_error("Ask the user which branch to finish")

    def test_base_unclear(self):
        self.git("branch", "master")
        self.feature()
        fix = ("Ask the user which branch to merge into", "--base <branch>")
        self.assert_error(*fix)  # both
        self.git("branch", "-D", "master")
        self.git("branch", "-m", "main", "trunk")
        self.assert_error(*fix)  # neither

    def test_unknown_base_lists_local_branches(self):
        self.feature()
        self.assert_error("nope", "feature, main", "--base <branch>", args=("--base", "nope"))
        for i in range(12):
            self.git("branch", f"z{i:02}")
        out = self.run_menu("--base", "nope")[1]
        self.assertIn("z07", out)
        self.assertNotIn("z08", out)

    def test_nothing_to_finish(self):
        self.feature(0)
        self.assert_error("nothing", "main does not have", "Tell the user")

    def test_not_a_repo(self):
        other = self.tmp / "other"
        other.mkdir()
        self.assert_error("git", cwd=other)


if __name__ == "__main__":
    unittest.main()
