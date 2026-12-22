"""global-0012: without Brain, the docs steps follow the project's own docs instructions."""
import json
import tempfile
import unittest

import test_no_brain as nb
from test_hooks import CC_GATE, run_hook

DOCS = "docs: follow this project's own docs instructions; if it has none, skip this step and do not mention the skipped step in your reply\n"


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
            return run_hook(CC_GATE, "stop", event={"hook_event_name": "Stop", "transcript_path": f.name,
                                                    "stop_hook_active": False, "last_assistant_message": reply})

    def test_docs_slot_may_be_deleted_and_the_stop_hook_follows_it(self):
        docs = self.work("report", nb.FINISH)[1]
        self.assertIn("\nDocs: <", docs)
        self.assertIsNone(nb.BRAIN_WORDS.search(docs), docs)
        skeleton = nb.gate.report_check([nb.use("t1", "x"), nb.result("t1", docs)])["skeleton"]
        # Every slot holds the one command in the transcript, or the not-run check blocks the reply.
        reply = "\n".join(nb.gate.SLOT.sub("work.py report", line) for line in skeleton if line != nb.gate.DOCS_OPTIONAL)
        self.assertEqual(self.stop(docs, reply), "")
        self.assertEqual(self.stop(docs, reply.replace("\nCommands:", "\nDocs: docs/x.md\nCommands:")), "")
        blocked = json.loads(self.stop(docs, reply.replace("\nCommands:", "\nDocs: none\nCommands:")))
        self.assertIn("delete the Docs line", blocked["reason"])

    def test_every_skill_that_asks_handles_the_docs_line(self):
        for path in sorted((nb.PLUGIN / "skills").glob("*/SKILL.md")):
            text = path.read_text(encoding="utf-8")
            with self.subTest(skill=path.parent.name):
                self.assertNotIn("brain: off", text)
                if 'work.py" brain`' in text:
                    self.assertIn("starts with `docs:`", text)


if __name__ == "__main__":
    unittest.main()
