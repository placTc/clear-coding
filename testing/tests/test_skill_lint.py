"""Tests for plugins/clear-coding/scripts/skill_lint.py: script names without their full path.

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


if __name__ == "__main__":
    unittest.main()
