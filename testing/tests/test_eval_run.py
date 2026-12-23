"""Tests for plugins/clear-coding/scripts/eval_run.py: which plugins a run loads, eval.env, and the reply form.

Run: cd <repo> && python3 -m unittest discover -s testing/tests -v
A stub `claude` on PATH records its arguments and $KB, prints the events in $STUB_EVENTS (if set), then one result
event whose reply is $STUB_REPLY (default "ok"), so no model runs.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EVAL_RUN = Path(__file__).resolve().parents[2] / "plugins" / "clear-coding" / "scripts" / "eval_run.py"
STUB = """#!/bin/sh
printf '%s\\n' "$@" > "$STUB_ARGS"
printf '%s\\n' "${KB:-unset}" > "$STUB_ARGS.kb"
[ -n "$STUB_EVENTS" ] && cat "$STUB_EVENTS"
python3 -c 'import json, os; print(json.dumps({"type": "result", "session_id": "s1", "result": os.environ.get("STUB_REPLY", "ok")}))'
[ -z "$STUB_RM" ] || rm -r "$PWD"
"""
MARKER = "== brain report update-docs: your reply is exactly the lines below, with every <...> filled in =="
EVENTS = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b1", "name": "Bash",
                                                         "input": {"command": "brain.py report update-docs"}}]}},
          {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1",
                                                    "content": MARKER + "\nResult: <one sentence>\nNotes: <none>"}]}}]
END = "== end of brain report: your reply ends with the line above =="
EVENTS_END = [EVENTS[0], {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1",
              "content": MARKER + "\nResult: <one sentence>\nNotes: <none>\n" + END + "\nmake: x"}]}}]

EVAL = '## Setup\n\n```sh\ntouch "$DIR/file"\n```\n\n## Prompt\n\nhi\n'


def plugin(folder):
    (folder / ".claude-plugin").mkdir(parents=True)
    (folder / ".claude-plugin" / "plugin.json").write_text("{}")
    return str(folder.resolve())


class StubTest(unittest.TestCase):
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


class PluginDirsTest(StubTest):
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



class EnvAndFormTest(StubTest):
    """eval.env from Setup reaches every turn; summary.json has each turn's report form."""

    def summary(self):
        return json.loads((self.out / "summary.json").read_text())

    def test_a_run_that_removed_its_folder_is_saved(self):
        self.eval.write_text(EVAL.replace('touch "$DIR/file"', 'mkdir "$DIR/wt"').replace("## Prompt", "Run in: $DIR/wt\n\n## Prompt"))
        self.env["STUB_RM"] = "1"
        r = self.run_eval(str(self.eval), "--model", "m", "--repo", str(self.repo), "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((self.out / "sandbox" / "wt").exists())
        self.assertEqual(json.loads((self.out / "summary.json").read_text())["turns"][0]["reply"], "ok")
        self.assertIn("The run removed the folder", (self.out / "diff.txt").read_text())

    def test_eval_env_is_exported_to_every_turn(self):
        self.eval.write_text(EVAL.replace('touch "$DIR/file"', 'printf "# kb\\nKB=$DIR/kb\\n" > "$DIR/eval.env"'))
        kb = self.args_file.with_name("args.txt.kb")
        for args in ([str(self.eval), "--model", "m", "--repo", str(self.repo), "--out", str(self.out)],
                     ["--out", str(self.out), "--reply", "next"]):
            kb.unlink(missing_ok=True)
            p = self.run_eval(*args)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertEqual(kb.read_text().strip(), str(self.out / "sandbox" / "kb"))

    def test_a_bad_eval_env_line_is_refused_with_the_fix(self):
        self.eval.write_text(EVAL.replace('touch "$DIR/file"', 'echo "export KB = x" > "$DIR/eval.env"'))
        p = self.run_eval(str(self.eval), "--model", "m", "--repo", str(self.repo), "--out", str(self.out))
        self.assertEqual(p.returncode, 1)
        self.assertIn("is not a KEY=VALUE line", p.stderr)

    def test_the_end_line_ends_the_skeleton_and_a_question_is_not_checked(self):
        events = self.out.with_name("events.jsonl")
        events.write_text("".join(json.dumps(e) + "\n" for e in EVENTS_END))
        self.env |= {"STUB_EVENTS": str(events), "STUB_REPLY": "Result: done\nNotes: none"}
        self.run_eval(str(self.eval), "--model", "m", "--repo", str(self.repo), "--out", str(self.out))
        self.assertEqual(self.summary()["turns"][0]["form"], {"marker": MARKER, "pass": True, "problems": []})
        self.env["STUB_REPLY"] = "1. Merge\n\nReply with 1, 2, 3 or 4."
        self.run_eval("--out", str(self.out), "--reply", "again")
        self.assertEqual(self.summary()["turns"][1]["form"], {"marker": None, "pass": None, "problems": []})

    def test_form_records_the_marker_and_whether_the_reply_fills_it(self):
        events = self.out.with_name("events.jsonl")
        events.write_text("".join(json.dumps(e) + "\n" for e in EVENTS))
        self.env |= {"STUB_EVENTS": str(events), "STUB_REPLY": "Sure! Result: done\nNotes: none"}
        self.assertEqual(self.run_eval(str(self.eval), "--model", "m", "--repo", str(self.repo),
                                       "--out", str(self.out)).returncode, 0)
        form = self.summary()["turns"][0]["form"]
        self.assertEqual((form["marker"], form["pass"]), (MARKER, False))
        self.assertIn("must start with 'Result:'", form["problems"][0])
        self.env["STUB_REPLY"] = "Result: done\nNotes: none"
        self.run_eval("--out", str(self.out), "--reply", "again")
        self.assertEqual(self.summary()["turns"][1]["form"], {"marker": MARKER, "pass": True, "problems": []})
        del self.env["STUB_EVENTS"]
        self.run_eval("--out", str(self.out), "--reply", "hi")
        self.assertEqual(self.summary()["turns"][2]["form"], {"marker": None, "pass": None, "problems": []})


class TurnsTest(StubTest):
    def test_keeps_every_result_and_flags_an_empty_reply_in_any_turn(self):  # ep1's turn 2 was empty
        early = Path(self.args_file).with_name("events.jsonl")
        early.write_text(json.dumps({"type": "result", "session_id": "s1", "result": "waiting"}) + "\n")
        self.env |= {"STUB_EVENTS": str(early), "STUB_REPLY": ""}
        p = self.run_eval(str(self.eval), "--model", "m", "--repo", str(self.repo), "--out", str(self.out))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.env |= {"STUB_EVENTS": "", "STUB_REPLY": "done"}
        self.run_eval("--out", str(self.out), "--reply", "next")
        summary = json.loads((self.out / "summary.json").read_text())
        self.assertEqual(summary["turns"][0]["results"], ["waiting", ""])
        self.assertEqual(summary["empty_reply_turns"], [1])
        self.assertFalse(summary["empty_final_reply"])


if __name__ == "__main__":
    unittest.main()
