"""Tests for plugins/clear-coding/scripts/skill_lint.py: script names without their full path, resume steps.

Run: cd <repo> && python3 -m unittest discover -s testing/tests -v
"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

LINT = Path(__file__).resolve().parents[2] / "plugins" / "clear-coding" / "scripts" / "skill_lint.py"
spec = importlib.util.spec_from_file_location("skill_lint", LINT)
skill_lint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(skill_lint)


class ScriptPathTest(unittest.TestCase):
    def errors(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "plugins/p/scripts").mkdir(parents=True)
            (repo / "plugins/p/scripts/tool.py").write_text("")
            (repo / "plugins/p/skills/s").mkdir(parents=True)
            (repo / "plugins/p/skills/s/SKILL.md").write_text(text)
            errors, _ = skill_lint.lint(repo)
        return [e for e in errors if "full path" in e]

    def test_bare_name_without_full_path_is_an_error(self):
        errors = self.errors("Intro.\nDone when: `tool.py run` ran.\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("plugins/p/skills/s/SKILL.md:2: names `tool.py`", errors[0])

    def test_bare_name_after_full_path_is_fine(self):
        self.assertEqual(self.errors('Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/tool.py" run`.\nThen read `tool.py run` output.\n'), [])

    def test_other_python_files_are_not_scripts(self):
        self.assertEqual(self.errors("Edit `app/tool.py` and `setup.py`.\n"), [])



HEAD = "---\nname: s\ndescription: Use when testing.\n---\n"


class ResumeTest(unittest.TestCase):
    """A skill with '## Stop and ask' must say how the user's answer resumes the run."""

    def errors(self, stop, steps="1. Do it. Done when: done.\n"):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "plugins/p/skills/s").mkdir(parents=True)
            text = f"{HEAD}## Steps\n\n{steps}\n## Stop and ask\n\n{stop}\n## Output\n\n```\nResult: <x>\n```\n"
            (repo / "plugins/p/skills/s/SKILL.md").write_text(text)
            errors, _ = skill_lint.lint(repo)
        return [e for e in errors if "resumes the run" in e]

    def test_a_question_without_a_resume_step_is_an_error(self):
        self.assertEqual(len(self.errors("- No test command: ask for it.\n")), 1)

    def test_a_next_line_or_a_step_about_the_answer_is_enough(self):
        self.assertEqual(self.errors("- No test command: ask for it. `Next: waiting for your answer, then step 1`\n"), [])
        self.assertEqual(self.errors("- Ask.\n", steps="1. Read the user's answer. Done when: read.\n"), [])

    def test_a_stop_and_ask_heading_inside_a_fence_does_not_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "plugins/p/skills/s").mkdir(parents=True)
            (repo / "plugins/p/skills/s/SKILL.md").write_text(HEAD + "## Steps\n\n```markdown\n## Stop and ask\n- x\n```\n")
            errors, _ = skill_lint.lint(repo)
        self.assertEqual([e for e in errors if "resumes the run" in e], [])


if __name__ == "__main__":
    unittest.main()
