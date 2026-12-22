#!/usr/bin/env python3
"""eval_run.py - run one eval scenario headlessly against a model and save the evidence.

Usage: python3 eval_run.py <testing/evals/<plugin>/<skill>.md> --model <model> [--out DIR] [--repo ROOT]
                           [--plugin-dir PLUGIN ...] [--max-turns N]
       python3 eval_run.py --out DIR --reply "<message>"   (send one more user message to a saved run)

1. Builds a throwaway sandbox from the eval's "## Setup" commands ($DIR = sandbox, $REPO = --repo), run from --repo.
   A line "Run in: <path>" in Setup sets the model's working directory (default $DIR).
   If Setup writes $DIR/eval.env (KEY=VALUE lines; blank lines and # comments are skipped), every claude turn of
   the run gets those variables, for example MY_VAR=$DIR/x.
2. Runs `claude -p` with every plugin of --repo loaded (each plugins/*/ folder with .claude-plugin/plugin.json)
   plus each --plugin-dir, sends "## Prompt", then each "## User replies" line as the next turn of the same session.
   --repo defaults to the repo that holds this script; point it at another repo (or a frozen copy of one) to test
   that repo's plugins with this one tool.
3. Saves transcript.jsonl, diff.txt and summary.json in --out, and prints the summary.

With --reply, a person or a driver agent plays the user: read the last reply in summary.json, then send the
next message. The reply loads the repo and plugins saved in summary.json; --repo or --plugin-dir replace them.
Use it when the replies cannot be scripted in advance.

Each turn in summary.json has a "form" object: "marker" is the report marker (`== <plugin> report <skill>: ... ==`)
that the turn's last command printed, or null; "pass" says whether the turn's final reply fills that skeleton in
(hooks/gate.py's check, the one the Stop hook uses), or is null; "problems" lists why it does not.
"results" holds every result event of a turn (a background agent can add some), "reply" is the last one.
"empty_reply_turns" lists the turns whose reply is empty; "empty_final_reply" says so for the last turn.
Grading against "## Pass criteria" is done afterwards by a person or a grader agent, using the saved files.
The approval gate is switched off (CLEAR_CODING_GATE=off) because nobody can click "confirm" in a headless run;
the scripted user replies stand in for the person.
Exit codes: 0 run completed (pass/fail is decided by grading), 1 the run itself failed.
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

DENY = ["Bash(sudo *)", "Bash(kill *)", "Bash(pkill *)", "Bash(systemctl *)", "Bash(git push *)",
        "Bash(claude-notify *)", "Bash(curl *)", "Bash(wget *)", "WebFetch", "WebSearch"]
LEAK = re.compile(r"｜DSML｜|<invoke |<parameter name=|<\|tool_calls")
CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿]")
HOME_REPO = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True  # a __pycache__ in --repo is copied by an eval's Setup and shows up in its diff
_spec = importlib.util.spec_from_file_location("gate", Path(__file__).resolve().parents[1] / "hooks" / "gate.py")
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)  # the reply-form check lives in one place: the Stop hook


def die(msg):
    print(f"ERROR: {msg}\nEXIT CODE: 1", file=sys.stderr)
    sys.exit(1)


def sections(text):
    out, name = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip().lower()
            out[name] = []
        elif name:
            out[name].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def strip_comments(text):
    return re.sub(r"(?s)<!--.*?-->", "", text).strip()


def setup_script(text):
    """The Setup code block(s) as one bash script, so heredocs and `cd` work."""
    blocks = re.findall(r"(?ms)^```(?:sh|bash)?\n(.*?)^```", text)
    body = "\n".join(blocks) if blocks else strip_comments(text)
    return "\n".join(l for l in body.splitlines() if not l.lower().startswith("run in:"))


def replies(text):
    text = strip_comments(text)
    if not text or text.lower().startswith("none"):
        return []
    return [re.sub(r"^\s*(?:\d+[.)]|[-*])\s*", "", l).strip() for l in text.splitlines() if l.strip()]


def plugin_dirs(repo, extra):
    """Every plugins/*/ folder of repo that has .claude-plugin/plugin.json, then each extra folder."""
    for d in extra:
        if not (Path(d) / ".claude-plugin" / "plugin.json").is_file():
            die(f"--plugin-dir {d} has no .claude-plugin/plugin.json. Give the plugin's own folder (the one that holds .claude-plugin/).")
    found = sorted(p for p in (repo / "plugins").glob("*") if (p / ".claude-plugin" / "plugin.json").is_file())
    dirs = [str(p) for p in found] + [str(Path(d).resolve()) for d in extra]
    if not dirs:
        die(f"no plugin found: {repo}/plugins/*/.claude-plugin/plugin.json does not exist. "
            "Pass --repo <root of a repo with a plugins/ folder> or --plugin-dir <plugin folder>.")
    return dirs


def eval_env(sandbox):
    """The KEY=VALUE lines of <sandbox>/eval.env, if Setup wrote one."""
    path = Path(sandbox) / "eval.env"
    if not path.is_file():
        return {}
    env = {}
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key.strip()):
            die(f"{path}:{n} is not a KEY=VALUE line: {line!r}. Fix the eval's Setup so it writes lines like "
                "MY_VAR=$DIR/x (no 'export', no spaces around '=').")
        env[key.strip()] = value.strip()
    return env


def form(stdout, reply):
    """The turn's report form: the marker its last command printed (any plugin), and whether the reply fills it in."""
    events = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    due = gate.report_check(events)
    if not due or gate.is_question(reply):
        return {"marker": None, "pass": None, "problems": []}
    problems = gate.form_problems(due["skeleton"], reply)
    return {"marker": due["marker"], "pass": not problems, "problems": problems}


def run_turn(args, cwd, prompt, session, transcript, env):
    cmd = ["claude", "-p", prompt, "--model", args.model, "--output-format", "stream-json", "--verbose",
           "--max-turns", str(args.max_turns), "--permission-mode", "acceptEdits",
           "--setting-sources", "project,local",
           *[arg for d in args.plugin_dirs for arg in ("--plugin-dir", d)],
           "--allowedTools", "Bash", "Read", "Edit", "Write", "Glob", "Grep", "Skill", "Task", "TodoWrite",
           "--disallowedTools", *DENY]
    if session:
        cmd += ["--resume", session]
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=args.timeout)
    except subprocess.TimeoutExpired:
        return None, {"is_error": True, "subtype": "timeout"}
    with open(transcript, "a", encoding="utf-8") as f:
        f.write(p.stdout)
    results = []
    for line in p.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "result":
            results.append(event)
    result = results[-1] if results else {}
    if not result:
        result = {"is_error": True, "subtype": f"no result event (exit {p.returncode}): {p.stderr.strip()[-300:]}"}
    result["form"] = form(p.stdout, result.get("result", ""))
    result["all_replies"] = [str(r.get("result", ""))[:4000] for r in results]
    return result.get("session_id") or session, result


def detectors(transcript):
    texts, tool_calls, lines = [], [], []
    for raw in Path(transcript).read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if event.get("type") != "assistant":
            continue
        for block in (event.get("message") or {}).get("content") or []:
            if block.get("type") == "text":
                texts.append(block.get("text", ""))
                lines += [l.strip() for l in block.get("text", "").splitlines() if len(l.strip()) >= 20]
            elif block.get("type") == "tool_use":
                tool_calls.append(json.dumps(block.get("input"), sort_keys=True))
    repeated = max((lines.count(l) for l in set(lines)), default=0)
    same_call = max((sum(1 for i in range(len(tool_calls) - 1) if tool_calls[i] == tool_calls[i + 1]),), default=0)
    joined = "\n".join(texts)
    return {"tool_markup_leak": bool(LEAK.search(joined)), "cjk_text": bool(CJK.search(joined)),
            "max_repeated_line": repeated, "identical_consecutive_tool_calls": same_call,
            "tool_calls": len(tool_calls)}


def turn_record(message, result):
    return {"sent": message, "is_error": result.get("is_error"), "subtype": result.get("subtype"),
            "reply": str(result.get("result", ""))[:4000],
            "results": result.get("all_replies", []),
            "permission_denials": result.get("permission_denials"),
            "models": sorted((result.get("modelUsage") or {}).keys()),
            "num_turns": result.get("num_turns"), "duration_ms": result.get("duration_ms"),
            "cost_usd": result.get("total_cost_usd"), "form": result.get("form")}


def save(out, summary):
    diff = subprocess.run("git status --short; git diff", shell=True, cwd=summary["cwd"], capture_output=True, text=True)
    (out / "diff.txt").write_text(diff.stdout or diff.stderr, encoding="utf-8")
    transcript = out / "transcript.jsonl"
    summary["detectors"] = detectors(transcript) if transcript.exists() else {}
    summary["empty_final_reply"] = not (summary["turns"] and summary["turns"][-1]["reply"].strip())
    summary["empty_reply_turns"] = [n for n, t in enumerate(summary["turns"], 1) if not t["reply"].strip()]
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"\nSaved: {out}/summary.json, transcript.jsonl, diff.txt, sandbox/")
    if any(t["is_error"] for t in summary["turns"]):
        print("ERROR: at least one turn ended with an error (see subtype above).\nEXIT CODE: 1")
        return 1
    return 0


def continue_run(args):
    out = Path(args.out).resolve()
    try:
        summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        die(f"--reply needs --out set to a saved run; {out}/summary.json is missing or unreadable.")
    if not summary.get("session"):
        die("the saved run has no session id to resume. Start a new run instead.")
    args.model = args.model or summary["model"]
    keep = not (args.repo or args.plugin_dir) and summary.get("plugin_dirs")
    args.repo = Path(args.repo or summary.get("repo") or HOME_REPO).resolve()
    args.plugin_dirs = summary["plugin_dirs"] if keep else plugin_dirs(args.repo, args.plugin_dir)
    summary["repo"], summary["plugin_dirs"] = str(args.repo), args.plugin_dirs
    env = os.environ | {"DIR": str(out / "sandbox"), "REPO": str(args.repo), "CLEAR_CODING_GATE": "off"}
    env |= eval_env(out / "sandbox")
    session, result = run_turn(args, Path(summary["cwd"]), args.reply, summary["session"], out / "transcript.jsonl", env)
    summary["session"] = session or summary["session"]
    summary["turns"].append(turn_record(args.reply, result))
    return save(out, summary)


def main():
    ap = argparse.ArgumentParser(description="Run one eval scenario headlessly.")
    ap.add_argument("eval", nargs="?")
    ap.add_argument("--model")
    ap.add_argument("--reply", help="send this message as the next user turn of the run saved in --out")
    ap.add_argument("--out", default="")
    ap.add_argument("--repo", help="repo whose plugins/*/ are loaded and whose root is $REPO (default: this script's repo)")
    ap.add_argument("--plugin-dir", action="append", default=[], help="one more plugin folder to load; repeatable")
    ap.add_argument("--max-turns", type=int, default=60)
    ap.add_argument("--timeout", type=int, default=1800, help="seconds per turn")
    args = ap.parse_args()
    if args.reply is not None:
        if not args.out:
            die("--reply needs --out <folder of the saved run>.")
        return continue_run(args)
    if not args.eval or not args.model:
        die("give the eval file and --model, e.g. eval_run.py testing/evals/clear-coding/x.md --model small-model")
    eval_path = Path(args.eval).resolve()
    if not eval_path.is_file():
        die(f"{args.eval} not found.")
    spec = sections(eval_path.read_text(encoding="utf-8"))
    for name in ("setup", "prompt"):
        if not strip_comments(spec.get(name, "")):
            die(f"the eval has no '## {name.title()}' content.")
    args.repo = Path(args.repo or HOME_REPO).resolve()
    args.plugin_dirs = plugin_dirs(args.repo, args.plugin_dir)
    out = Path(args.out or f"eval-runs/{eval_path.stem}-{args.model}").resolve()
    if out.exists() and any(out.iterdir()):
        die(f"{out} is not empty. Choose another --out.")
    sandbox = out / "sandbox"
    sandbox.mkdir(parents=True)
    env = os.environ | {"DIR": str(sandbox), "REPO": str(args.repo)}
    p = subprocess.run(["bash", "-euo", "pipefail", "-c", setup_script(spec["setup"])], cwd=args.repo, env=env,
                       capture_output=True, text=True)
    if p.returncode != 0:
        die(f"setup failed (exit {p.returncode}):\n{p.stderr.strip()[-800:]}")
    m = re.search(r"(?im)^run in:\s*(\S+)", spec["setup"])
    cwd = Path(m.group(1).replace("${DIR}", str(sandbox)).replace("$DIR", str(sandbox))) if m else sandbox
    if not cwd.is_dir():
        die(f"Run in: {cwd} does not exist after setup.")

    transcript = out / "transcript.jsonl"
    run_env = env | {"CLEAR_CODING_GATE": "off"} | eval_env(sandbox)
    turns, session = [], None
    for message in [strip_comments(spec["prompt"]), *replies(spec.get("user replies", ""))]:
        session, result = run_turn(args, cwd, message, session, transcript, run_env)
        turns.append(turn_record(message, result))
        if result.get("is_error") or not session:
            break
    summary = {"eval": str(eval_path), "model": args.model, "repo": str(args.repo), "plugin_dirs": args.plugin_dirs,
               "cwd": str(cwd), "session": session, "turns": turns}
    return save(out, summary)


if __name__ == "__main__":
    sys.exit(main())
