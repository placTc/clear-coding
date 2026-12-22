"""global-0012: without Brain, the docs steps follow the project's own docs instructions."""
import json
import shutil
import tempfile
import unittest

import test_no_brain as nb

DOCS = "docs: follow this project's own docs instructions; if it has none, skip this step\n"


class DocsStepTest(unittest.TestCase):
    setUp, brain, work = nb.NoBrainTest.setUp, nb.NoBrainTest.brain, nb.NoBrainTest.work

    def test_off_line_of_brain_and_brain_publish(self):
        for args in (("brain",), ("brain", "publish"), ("brain", "publish", "--check")):
            with self.subTest(args=args):
                self.assertEqual(self.work(*args), (0, DOCS))
                self.assertIsNone(nb.BRAIN_WORDS.search(self.work(*args)[1]))

    def stop(self, report, reply):
        entries = [nb.use("t1", "work.py report"), nb.result("t1", report)]
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl") as f:
            f.write("".join(json.dumps(e) + "\n" for e in entries))
            f.flush()
            return nb.gate.form_reason(f.name, reply)

    def test_docs_slot_only_with_option_and_the_stop_hook_follows_it(self):
        plain = self.work("report", nb.FINISH)[1]
        docs = self.work("report", nb.FINISH, "--docs")[1]
        self.assertNotIn("\nDocs:", plain)
        self.assertIn("\nDocs: <", docs)
        self.assertIsNone(nb.BRAIN_WORDS.search(docs), docs)
        skeleton = nb.gate.report_check([nb.use("t1", "x"), nb.result("t1", plain)])["skeleton"]
        reply = "\n".join(nb.gate.SLOT.sub("x", line) for line in skeleton)
        self.assertIsNone(self.stop(plain, reply))
        self.assertIn("'Docs:'", self.stop(docs, reply))
        self.assertIsNone(self.stop(docs, reply.replace("\nCommands:", "\nDocs: docs/x.md\nCommands:")))

    def test_option_changes_nothing_with_brain(self):
        for code in (0, 7):
            with self.subTest(code=code):
                self.path = [p for p in self.path if "brainfake" not in p]
                shutil.rmtree(self.root / "brainfake", ignore_errors=True)
                self.brain(code)
                self.assertEqual(self.work("report", nb.FINISH, "--docs"), self.work("report", nb.FINISH))

    def test_every_skill_that_asks_handles_the_docs_line(self):
        for path in sorted((nb.PLUGIN / "skills").glob("*/SKILL.md")):
            text = path.read_text(encoding="utf-8")
            with self.subTest(skill=path.parent.name):
                self.assertNotIn("brain: off", text)
                if 'work.py" brain`' in text:
                    self.assertIn("starts with `docs:`", text)


if __name__ == "__main__":
    unittest.main()
