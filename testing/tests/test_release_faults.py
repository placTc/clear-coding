"""Faults seen in the release eval runs, with the runs' own texts: the plan nudge (ep1), the not-run check (rule2,
rule3), the finishing report without Brain (rule1), a report written twice (f1), a report in the middle of a run.

Run: cd <repo> && python3 -m unittest discover -s testing/tests -v
"""
import sys
import unittest

import test_no_brain as nb
from test_hooks import PLAN_DONE_OUT, SET_CMD, plan_done, report, result, say, use
from test_model_fit import FILLED, StopCase
from test_work import PLAN_REL, WorkTest, task

gate = nb.gate
NUDGE = "the plan run is not finished"
# ep1 turn 2: a question the skill asks for, fenced.
EP1_QUESTION = ('Item 2\'s new test passes against the current code. Nothing was committed.\n\n```\n'
                'Result: Fixed 1 item, disagreed with 1 with evidence, and asked 1 question. All 7 tests pass.\n'
                'Questions:\n- #3: What should unique_slug return for a title with no a-z or 0-9 characters?\n'
                'Notes: The new test is not committed yet.\nNext: waiting for your answer, then step 8\n```')
# ep1 turn 3: the user had chosen to keep the branch.
EP1_REPORT = ("Result: Kept feature/slugify as it is. Nothing was merged, pushed or deleted.\nOption: 3 keep\n"
              "Branch: feature/slugify -> main\nNotes: none")
PRINTED = ("== clear-coding report finishing-a-development-branch: your reply is exactly the lines below, with every "
           "<...> filled in ==\nResult: <one sentence>\nOption: <n>\nBranch: <b>\nNotes: <none>")
COMMIT = ('cd "/tmp/sandbox" && git add manual/behaviour.md && git commit -q -m "Document truncate_words in behaviour '
          'manual\n\nCo-Authored-By: Claude <noreply@anthropic.com>" ; echo "EXIT CODE: $?"; git status --short')


class NudgeTest(StopCase):
    def test_never_after_a_question(self):
        self.assertNotIn(NUDGE, self.stop(plan_done(), last=EP1_QUESTION))

    def test_never_once_the_user_chose(self):
        finished = plan_done() + [use("f1", "Bash", {"command": "work.py report"}), result("f1", PRINTED)]
        self.assertEqual(self.stop(finished, last=EP1_REPORT), "")  # ep1 turn 3 after the rewrite
        self.assertNotIn(NUDGE, self.stop(finished, last="Done."))
        self.assertEqual(self.stop(plan_done(), last=EP1_REPORT), "")  # written by hand: still the report
        later = finished + [use("t9", "Bash", {"command": SET_CMD}), result("t9", PLAN_DONE_OUT)]
        self.assertIn(NUDGE, self.stop(later))  # a second plan run

    def test_a_reply_only_the_transcript_holds(self):
        for reply in (EP1_QUESTION, EP1_REPORT):
            with self.subTest(reply=reply):
                self.assertEqual(self.stop(plan_done() + [say(reply)], last=""), "")

    def test_an_empty_reply_after_a_finished_plan_gets_one_instruction(self):
        reason = self.stop(plan_done(), last="")
        self.assertIn(NUDGE, reason)
        self.assertNotIn("turn is not finished", reason)

    def test_one_block_one_instruction(self):
        reason = self.stop(plan_done() + report(), last="Done. Here is the report.")
        self.assertIn("not the report skeleton", reason)
        self.assertNotIn(NUDGE, reason)

    def test_no_text_asks_for_an_empty_reply(self):
        for text in (gate.REASON, gate.FORM, gate.AUTO):
            self.assertNotRegex(text, "(?i)add nothing|end your turn")
        self.assertIn("send that message again", self.stop(plan_done()))


class NotRunTest(StopCase):
    def claim(self, claimed, ran=COMMIT):
        lines = [use("c1", "Bash", {"command": ran}), result("c1", "OK")] + report()
        return self.stop(lines, last=FILLED.format(claimed))

    def test_what_the_report_left_out_does_not_block(self):
        for claimed in ('git add manual/behaviour.md && git commit',  # rule2
                        'git add manual/behaviour.md && git commit -m "Document truncate_words in behaviour manual"',  # rule3
                        "git add manual/behaviour.md && git commit -q -m \"Document truncate_words in behaviour manual",
                        "git commit -am 'docs'", "git status", "git -C /repo add manual/behaviour.md 2>&1"):
            with self.subTest(claimed=claimed):
                self.assertEqual(self.claim(claimed), "")
        for claimed, ran in (("pytest tests/test_a.py", "pytest -k foo tests/test_a.py"),
                             ("pytest tests/test_a.py", "pytest -n 4 -q tests/test_a.py"),
                             ("make test", "make -C web test"), ("npm test", "npm --prefix web test"),
                             ("python3 run.py", "python3 -u run.py"), ("python3 run.py", "python3 -W ignore run.py"),
                             ("pytest -v tests/test_a.py", "# don't forget\npytest tests/test_a.py"),
                             ("pytest -v tests/test_a.py", "cat > n <<'EOF'\nit's done\nEOF\npytest tests/test_a.py"),
                             ("brain publish", 'python3 "/x/brain.py" publish'),
                             ("brain publish", 'python3 "/x/brain.py" publish --check'),
                             ("brain publish", 'B="/x/scripts/brain.py"; python3 "$B" publish; echo "$?"'),
                             ("brain publish", 'B="/my dir/brain.py"; python3 "$B" publish'),
                             ("brain publish", 'B="/my dir/bin/brain"; "$B" publish'),
                             ("python3 /x/scripts/brain.py publish", '"/x/bin/brain" publish --check'),
                             ("work.py set plan.md 1 done", 'W=/x/work.py; python3 "$W" set work/plans/plan.md 1 done'),
                             ("work.py brain publish", 'W="python3 /x/work.py"; $W brain publish'),
                             ("python3 /x/work.py report foo", "W=/x/work.py\npython3 ${W} report foo"),
                             ('python3 "<work.py>" brain publish --check', "python3 /x/work.py brain publish --check; echo $?"),
                             ("python3 <work.py> brain publish", 'python3 "/x/work.py" brain publish'),
                             ('python3 "$WORK" brain publish --check', 'cd /r && python3 "/x/work.py" brain publish --check; echo $?'),
                             ("git -C ${MAIN} merge $BRANCH", 'git -C "/r" merge feature/x')):
            with self.subTest(claimed=claimed, ran=ran):
                self.assertTrue(gate.was_run(claimed, [ran]))  # the hook hides an exception as "no block"
                self.assertEqual(self.claim(claimed, ran), "")

    def test_an_invented_command_or_another_subcommand_blocks(self):
        for claimed, ran in (("npm test", COMMIT), ("git push -u origin feature/x", COMMIT),
                             ("git push", 'git commit -m "push later"'), ("npm test", "npm run build"),
                             ("git add other.py", COMMIT), ("git add manual/behaviour.md && git push", COMMIT),
                             ("python3 -m unittest discover", "python3 -m pytest"),
                             ("npm test", "# don't forget\npytest tests/test_a.py"),
                             ("python3 run.py", "python3 -u other.py"), ("python3 --version", "ls"),
                             ("pytest tests/test_b.py", "pytest -k foo tests/test_a.py"),
                             ("brain publish", "python3 /x/brain.py lint"), ("brain publish", "python3 /x/work.py brain"),
                             ("brain accept f.md", "B=/x/brain.py; python3 $B publish"),
                             ('python3 "<work.py>" brain accept f.md', "python3 /x/work.py brain publish"),
                             ('python3 "$WORK" brain accept f.md', "python3 /x/work.py brain publish"),
                             ("git push -u origin $BRANCH", COMMIT),
                             ("pytest -q", "python3 x.py"), ("npm test", "python3 test.py")):
            with self.subTest(claimed=claimed):
                self.assertIn("Not run:", self.claim(claimed, ran))


class DocsLineTest(StopCase):
    def setUp(self):
        self.nb = nb.NoBrainTest()
        self.nb.setUp()
        self.addCleanup(self.nb.doCleanups)
        out = self.nb.work("report", nb.FINISH)[1]
        self.skeleton = gate.report_check([nb.use("t", "x"), nb.result("t", out)])["skeleton"]

    def problems(self, docs):
        reply = [gate.SLOT.sub("x", l) for l in self.skeleton if l != gate.DOCS_OPTIONAL]
        at = next(i for i, l in enumerate(reply) if l.startswith("Tests:")) + 1
        return gate.form_problems(self.skeleton, "\n".join(reply[:at] + docs + reply[at:]))

    def test_absent_or_filled_is_fine(self):
        self.assertIn(gate.DOCS_OPTIONAL, self.skeleton)  # work.py and gate.py hold the same line
        self.assertEqual(self.problems([]), [])
        self.assertEqual(self.problems(["Docs: manual/behaviour.md (one line added)"]), [])

    def test_left_slot_or_none_is_sent_back(self):
        self.assertIn("not filled in", "".join(self.problems([gate.DOCS_OPTIONAL])))
        for docs in ("Docs: none", "Docs: None.", "Docs: nothing to update"):
            with self.subTest(docs=docs):
                self.assertIn("delete the Docs line", "".join(self.problems([docs])))


class DuplicateReportTest(unittest.TestCase):
    def test_f1_report_written_twice(self):
        skeleton = ["Result: <one sentence>", "Option: <n>", "Notes: <none>"]
        body = "Result: The push was denied.\nOption: 2 push and merge request\nNotes: none"
        self.assertEqual(gate.form_problems(skeleton, body), [])
        twice = f"Result: The push was denied.\n\n```\n{body}\n```"
        self.assertIn("'Result:' appears twice", "".join(gate.form_problems(skeleton, twice)))


class MidRunReportTest(WorkTest):
    def first_line(self, skill):
        return self.work("report", skill, "--plan", PLAN_REL).stdout.splitlines()[0]

    def test_a_report_the_run_goes_on_after(self):
        for status, goes_on in (("active", False), ("done", True)):
            self.write_plan(task(1))
            plan = self.repo / PLAN_REL
            plan.write_text(plan.read_text().replace("status: active", f"status: {status}"))
            for skill in ("subagent-driven-development", "executing-plans"):
                with self.subTest(skill=skill, status=status):
                    line = self.first_line(skill)
                    self.assertEqual("your reply is exactly" not in line, goes_on, line)
                    self.assertEqual(gate.MARKER.search(line) is None, goes_on)

    def test_writing_plans_follows_auto_execute(self):
        for auto, goes_on in (("false", False), ("true", True)):
            self.write_plan(task(1))
            plan = self.repo / PLAN_REL
            text = plan.read_text()
            self.assertIn("auto_execute: ", text)
            plan.write_text(text.replace("auto_execute: true", f"auto_execute: {auto}")
                            .replace("auto_execute: false", f"auto_execute: {auto}"))
            with self.subTest(auto=auto):
                self.assertEqual("your reply is exactly" not in self.first_line("writing-plans"), goes_on)


if __name__ == "__main__":
    unittest.main()
