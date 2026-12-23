#!/usr/bin/env python3
"""work.py - deterministic helpers for specs and plans.

Specs live in work/specs/ (with Brain on, new-spec makes a Brain feature instead; approve-spec only handles work/specs/), plans in work/plans/ (relative to the git root).
The script owns everything a model could get wrong: dates, file names, the
spec-approval gate, plan validation, and which tasks can run in parallel.

Settings live in work/settings.json (missing file or key = default):
  spec_review         parallel | sequential | off  (default parallel): how agents review a spec draft
  spec_review_rounds  1 | 2 | 3                    (default 2): max review rounds
  auto_execute        true | false                 (default true): "approve" runs the plan once written
"work.py settings" prints them as one JSON line; "work.py settings set <key> <value>" changes one.

"work.py check-spec <spec>" runs approve-spec's checks without changing the file and prints the approval message of
writing-specs (run it after a review).

"work.py brain" prints whether the Brain plugin is on or unavailable, else one "docs:" line (exit 0, except when run from inside the plugin folder, which every command refuses);
"work.py brain publish [--check]" runs the found Brain's publish and relays its output and exit code.

"work.py report <skill> [--plan <plan>] [--start <commit>]" (--start defaults to the plan's start_commit) prints a marker line, then the first fenced block under
"## Output" in skills/<skill>/SKILL.md with the slots of SLOTS (below) filled from git, the plan and skill_lint.py,
then an end line (REPORT_END). The model's reply is the lines between the marker and the end line with every other
<...> filled in; hooks/gate.py checks that at Stop. When the run goes on after the report (writing-plans with
auto_execute true; a finished plan's run report) the marker line is MARKER_ON, which the Stop hook does not check.
The finishing report always has a "Docs:" line; without Brain it is DOCS_OPTIONAL, which the reply may delete.

"work.py menu [--base <branch>]" prints the finishing menu with its facts filled from git and, in a worktree, Brain; the
reply fills only <test command> and <summary line>. It prints no marker lines: small models copy them to the user.
hooks/gate.py knows the menu by its first and last line.

Exit codes: 0 ok, 1 error (read the message: it says what to fix), 2 wrong arguments.
Every failure ends with the line "EXIT CODE: <n>".
Python 3.11+, standard library only.
"""
import argparse
import datetime as dt
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
# Agreed with Brain: its publish prints this when it holds back other doc edits but published the feature.
PARTLY_PUBLISHED = "the feature and decision files of this publish are published"
TEMPLATES = PLUGIN_ROOT / "templates"
TASK_STATUSES = ("todo", "doing", "done", "blocked")
PLAN_STATUSES = ("active", "done", "abandoned")
FIELD = re.compile(r"^- (Status|Depends on|Files|Requirement|Tests|Steps|Verify):[ \t]*(.*)$")
LIST_FIELDS = ("Tests", "Steps")  # fields whose content is the indented lines below them
TASK_HEAD = re.compile(r"^### Task (\d+):[ \t]*(.*)$", re.M)
REQ = re.compile(r"(?m)^\s*(?:[-*]\s*)?\**R(\d+)\b")  # a requirement is defined where its R-number starts a line
SETTINGS_FILE = "work/settings.json"
SETTINGS = {  # key: (default, allowed values, allowed values as the user writes them)
    "auto_execute": (True, (True, False), "true or false"),
    "spec_review": ("parallel", ("parallel", "sequential", "off"), "parallel, sequential or off"),
    "spec_review_rounds": (2, (1, 2, 3), "1, 2 or 3"),
}
PINNED_COUNT = re.compile(r"(?i)\bran \d+ tests?\b|\b\d+ (?!and )(\w+ )?tests?\b|\b\d+ (passed|passing)\b")
ALLOWED = "Allowed keys and values: " + "; ".join(f"{key}: {spec[2]}" for key, spec in SETTINGS.items())


def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def root():
    p = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(p.stdout.strip()) if p.returncode == 0 else Path.cwd()


def slugify(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50].strip("-") or "work"


def split_header(text):
    if not text.startswith("---\n") or (end := text.find("\n---\n", 3)) == -1:
        return None, text
    meta = {}
    for line in text[4:end].splitlines():
        key, sep, val = line.partition(":")
        if sep:
            meta[key.strip()] = val.split(" #", 1)[0].strip()
    return meta, text[end + 5:]


def set_header(path, key, value):
    text = path.read_text(encoding="utf-8")
    end = text.find("\n---\n", 3)
    head, n = re.subn(rf"(?m)^{re.escape(key)}:.*$", f"{key}: {value}", text[:end], count=1)
    path.write_text((head if n else text[:end] + f"\n{key}: {value}") + text[end:], encoding="utf-8")


def new_file(kind, title, extra):
    folder = root() / "work" / f"{kind}s"
    path = folder / f"{dt.date.today().isoformat()}-{slugify(title)}.md"
    if path.exists():
        die(f"{path} already exists. Edit it, or choose a different title.")
    text = (TEMPLATES / f"{kind}.md").read_text(encoding="utf-8")
    for key, value in {"title": title, "date": dt.date.today().isoformat(), **extra}.items():
        text = text.replace("{{" + key + "}}", value)
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def section(body, name):
    m = re.search(rf"(?ms)^## {re.escape(name)}\s*$(.*?)(?=^## |\Z)", body)
    return m.group(1).strip() if m else None


# ---------------------------------------------------------------- specs

FILL = "Fill every '<!-- guide: ... -->' section, then follow clear-coding:writing-specs (review, check-spec) before you show it to the user."


def feature_arg(arg):
    """True for a Brain feature path as written. hooks/gate.py skips its approval prompt for exactly these, so approve-spec must refuse them."""
    return re.search(r"(^|/)\.brain/kb/", arg) is not None and ".." not in Path(arg).parts


def in_work_specs(arg):
    return not feature_arg(arg) and Path(arg).resolve().is_relative_to((root() / "work" / "specs").resolve())


def run_brain(bin_, *argv):
    """(exit code, stdout, stderr) of `brain <argv>`; a command that did not run is (1, '', why)."""
    try:
        r = subprocess.run([str(bin_), *argv], capture_output=True, text=True, errors="replace", timeout=120)
    except subprocess.TimeoutExpired:
        return 1, "", f'`brain {argv[0]}` did not finish within 120 s and was stopped; it may have done part of its work. Fix: run "{bin_}" {argv[0]} by hand, or check with "{bin_}" features\n'
    except OSError as e:
        return 1, "", f"`brain {argv[0]}` did not run ({type(e).__name__}).\n"
    strip = lambda s: "".join(l for l in s.splitlines(True) if not re.match(r"EXIT CODE: \d+$", l))  # main prints the one EXIT CODE line
    return r.returncode, strip(r.stdout), strip(r.stderr)


def first_error(out, err=""):
    """The one line of a failed command's output to quote: its first ERROR line, else its first line."""
    lines = (out + err).strip().splitlines()
    return next((l.removeprefix("ERROR: ") for l in lines if l.startswith("ERROR:")), lines[0] if lines else "no output").rstrip(".")


def spec_in_kb(arg):
    """die-free check for a spec outside work/specs/: a Brain call makes .brain/kb first, since a fresh worktree has none. Returns the problem text or None."""
    p = Path(arg).resolve()
    if p.is_file():
        return None
    if not in_work_specs(arg) and feature_arg(p.as_posix()):
        state, bin_, reason = brain_state()
        if state == "on":
            run_brain(bin_, "status", str(p))  # every Brain command but enabled and publish pulls first, so a behind .brain/kb catches up
        if p.is_file():
            return None
        if state == "off":
            return f"{arg} is not in this worktree: this spec was written with the Brain plugin, which is not loaded here. Fix: install Brain, or ask the author for the text and make your own spec with work.py new-spec."
        if state != "on":
            return f"{arg} is not in this worktree and Brain is {state}{': ' + reason.rstrip('.') if reason else ''}, so work.py cannot get it. Fix: make Brain work (work.py brain), then run the same command again."
        return f"{arg} is not in this worktree's .brain/kb. Fix: run brain publish in the worktree where it was written, then run the same command again."
    return f"{arg} not found."


def spec_approved(arg):
    """(approved, why). In work/specs/: the header says approved. Elsewhere (a Brain feature): `brain status` says waiting or accepted. Never reads a feature's header."""
    path = Path(arg).resolve()
    if in_work_specs(arg):
        return (split_header(path.read_text(encoding="utf-8"))[0] or {}).get("status") == "approved", None
    if not feature_arg(path.as_posix()):
        return False, f"{arg} is not under work/specs/. Fix: pass the spec path that new-spec printed."
    state, bin_, reason = brain_state()
    if state == "off":
        return False, "this spec was written with the Brain plugin, which is not loaded here. Fix: install Brain, or ask the author for the text and make your own spec with work.py new-spec."
    if state != "on":
        return False, f"the spec is not under work/specs/ and Brain is {state}{': ' + reason.rstrip('.') if reason else ''}, so work.py cannot ask Brain whether it is approved. Fix: make Brain work (work.py brain), then run the same command again."
    code, out, err = run_brain(bin_, "status", str(path))  # stdout only: a stderr warning must not hide the word
    word = out.strip()
    if code != 0:
        return False, f'brain status failed: {first_error(err or out)}. Fix: run "{bin_}" status "{path}" and follow its fix'
    if word in ("waiting", "accepted"):
        return True, None
    if word in ("dropped", "replaced"):
        return False, f"the feature is {word}. Fix: write a new spec with work.py new-spec"
    if word != "proposed":
        return False, f'brain status printed "{word}", which work.py does not know. Fix: run "{bin_}" status "{path}" by hand and follow its fix'
    return False, f'the spec is not approved. Fix: show it to the user and wait for an explicit approval, then run "{bin_}" accept "{arg}" (a person confirms it).'


def cmd_new_spec(args):
    title = args.title.strip() or die("--title is empty.")
    state, bin_, _ = brain_state()
    if state == "on":
        body = split_header((TEMPLATES / "spec.md").read_text(encoding="utf-8"))[1].replace("{{title}}", title)
        with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8") as f:
            f.write(body)
            f.flush()
            code, out, err = run_brain(bin_, "new-feature", "--title", title, "--body-file", f.name)
        print(out + err, end="")
        if code == 0:
            print(FILL)
        return code
    print(f"Created {new_file('spec', title, {})}\n{FILL}")


def spec_problems(path):
    text = path.read_text(encoding="utf-8")
    meta, body = split_header(text) if in_work_specs(str(path)) else (None, text)  # a feature's header is never parsed
    if meta is None and in_work_specs(str(path)):
        return ["the file has no header block (--- ... ---)."]
    problems = []
    if "<!-- guide:" in body or "{{" in body:
        problems.append("template text is left. Replace every '<!-- guide: ... -->' and {{...}} with real content.")
    for name in ("Goal", "Requirements", "Out of scope", "Design", "Decisions", "Open questions", "Acceptance checks"):
        if not section(body, name):
            problems.append(f"section '## {name}' is missing or empty.")
    if "1" not in REQ.findall(section(body, "Requirements") or ""):
        problems.append("requirements must be numbered R1, R2, ...")
    questions = section(body, "Open questions") or ""
    if questions and questions.rstrip(".").strip().lower() not in ("none", "- none"):
        problems.append("'Open questions' is not 'None.'. Resolve every question with the user first.")
    return problems


def approvable_spec(arg):
    """The spec's path, or die with every reason it cannot be approved yet. Never changes the file."""
    path = Path(arg).resolve()
    if not path.is_file():
        die(f"{arg} not found.")
    problems = spec_problems(path)
    if problems:
        die("the spec cannot be approved yet:\n  - " + "\n  - ".join(problems))
    return path


APPROVE_RUN = ('Reply "approve" (I will write the plan and run it), "approve, plan only" (I will write the plan and stop), '
               "or tell me what to change.")
APPROVE_NO_RUN = 'Reply "approve" (I will write the plan and stop, because auto-run is off), or tell me what to change.'


def approval_message(spec, notes=()):
    """writing-specs' "## Output" block with the script's slots filled and `notes`, what the user must know about Brain,
    under its Review line. Its `==` lines must not match MARKER or END in hooks/gate.py: the Stop hook does not check
    this message."""
    settings, _ = load_settings()
    text = "\n".join(output_block("writing-specs"))
    for slot, value in (("<the approval question>", APPROVE_RUN if settings["auto_execute"] else APPROVE_NO_RUN),
                        ("<spec_review value>", "\n".join([settings["spec_review"], *notes])), ("<spec>", spec)):
        text = text.replace(slot, value)
    return ("== clear-coding approval message: your reply is the lines below with every <...> filled in ==\n"
            f"{text}\n== end of approval message ==")


def import_line(path):
    """How a spec that was written without Brain gets into the KB later."""
    m = re.search(r"(?m)^# Spec: (.+)$", path.read_text(encoding="utf-8"))
    title = re.sub(r'(["$`\\])', r'\\\1', m[1].strip() if m else path.stem)
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", str(path)], capture_output=True, cwd=root()).returncode == 0
    q = shlex.quote(str(path))
    return f'When Brain works again: brain new-feature --title "{title}" --body-file {q}, then {"git rm" if tracked else "rm"} {q}'


def cmd_check_spec(args):
    if missing := spec_in_kb(args.spec):
        die(missing)
    path = approvable_spec(args.spec)
    load_settings()  # before the publish: broken settings must publish nothing
    state, bin_, reason = brain_state()
    problem, partly, notes = "", False, []
    if state == "on":  # a failed publish must not fail the check; "Spec OK" stays the last line
        code, out, err = run_brain(bin_, "publish")
        print(out + err, end="")
        if code:
            print(f"WARNING: brain publish failed (exit {code}). Fix: read the lines above, then run: work.py brain publish")
            problem = f"`brain publish` failed: {first_error(out, err)}"
            partly = PARTLY_PUBLISHED in out + err
    else:
        problem = f"Brain is unavailable: {reason.rstrip('.')}" if state == "unavailable" else "the Brain plugin is not loaded here"
    if feature_arg(path.as_posix()):
        if partly:
            notes = [f"Not published: other doc edits in .brain/kb. The spec itself is published. {first_error(out, err)}."]
        elif problem:
            notes = [f"Not published: the shared KB may not have this version of the spec, because {problem}."]
    elif state == "unavailable":
        notes = [*brain_state_lines(state, bin_, reason), import_line(path)]
    print(approval_message(args.spec, notes))
    print(f"Spec OK: {path}")


def cmd_approve_spec(args):
    if not in_work_specs(args.spec):
        state, bin_, _ = brain_state()
        if state == "on":
            die(f'{args.spec} is a Brain feature; work.py does not approve it. Fix: run "{bin_}" accept "{args.spec}" (a person confirms it)')
        die(f"{args.spec} is not under work/specs/. Fix: pass the spec path that new-spec printed.")
    path = approvable_spec(args.spec)
    set_header(path, "status", "approved")
    print(f"{path}: status = approved. Next: create the plan with new-plan --spec {args.spec}")


# ---------------------------------------------------------------- settings

def cli_text(value):
    return json.dumps(value).strip('"')


def bad_setting(key, value):
    """Why `value` is not allowed for `key`, or None. Type is checked exactly: in Python True == 1."""
    default, allowed, words = SETTINGS[key]
    if type(value) is not type(default) or value not in allowed:
        return (f"'{key}' cannot be {json.dumps(value)}; allowed: {words}. "
                f"Fix: run: work.py settings set {key} {cli_text(default)}")
    return None


def load_settings(replacing=None):
    """(effective settings, the file's own dict or None if there is no file). Dies if the file is invalid,
    except for the value of `replacing`, which 'settings set' is about to overwrite."""
    path = root() / SETTINGS_FILE
    settings = {key: spec[0] for key, spec in SETTINGS.items()}
    if not path.is_file():
        return settings, None
    fix = (f"{ALLOWED}. Fix: correct {SETTINGS_FILE} by hand, or delete it (defaults apply) "
           "and run: work.py settings set spec_review parallel")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        die(f"{SETTINGS_FILE} is not valid JSON ({e}). {fix}")
    if not isinstance(data, dict):
        die(f"{SETTINGS_FILE} must be a JSON object {{...}}, not {json.dumps(data)}. {fix}")
    problems = [f"unknown key '{key}'. {ALLOWED}. Fix: delete '{key}' from {SETTINGS_FILE}."
                for key in data if key not in SETTINGS]
    problems += [p for key, value in data.items() if key in SETTINGS and key != replacing
                 and (p := bad_setting(key, value))]
    if problems:
        die(f"{SETTINGS_FILE} is invalid (it was not changed):\n  - " + "\n  - ".join(problems))
    return {**settings, **data}, data


def cmd_settings(args):
    if args.action != "set":
        settings, data = load_settings()
        print(json.dumps(settings, sort_keys=True))
        print(f"source: {SETTINGS_FILE}" if data is not None else f"source: defaults (no {SETTINGS_FILE})")
        return 0
    key, raw = args.key, args.value
    if key not in SETTINGS:
        die(f"unknown setting '{key}'. {ALLOWED}. Example: work.py settings set spec_review parallel")
    if key == "auto_execute":
        value = {"true": True, "on": True, "yes": True, "false": False, "off": False, "no": False}.get(raw.lower(), raw)
    else:
        value = {str(a): a for a in SETTINGS[key][1]}.get(raw, raw)
    if problem := bad_setting(key, value):
        die(problem)
    settings, _ = load_settings(replacing=key)  # dies before writing if the existing file is invalid
    settings[key] = value
    path = root() / SETTINGS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(settings, sort_keys=True))
    return 0


# ---------------------------------------------------------------- plans

class Task:
    def __init__(self, num, title, fields, lists):
        self.num, self.title, self.fields, self.lists = num, title.strip(), fields, lists

    @property
    def steps(self):
        return self.lists.get("Steps", [])

    @property
    def tests(self):
        inline = self.fields.get("Tests", "").strip()
        return ([inline] if inline else []) + self.lists.get("Tests", [])

    @property
    def status(self):
        return self.fields.get("Status", "").strip().lower()

    @property
    def deps(self):
        raw = self.fields.get("Depends on", "").strip().lower()
        return [] if raw in ("", "none", "-") else [d.strip().removeprefix("task").strip() for d in raw.split(",")]

    @property
    def files(self):
        # A spec marks a file to create `path (new)`; models copy that here, and the suffix is not part of the path.
        paths = (re.sub(r"\(new\)(?=`?$)", "", f.strip()).strip().strip("`").strip()
                 for f in self.fields.get("Files", "").split(","))
        return [p for p in paths if p]


def plan_file(arg):
    path = Path(arg).resolve()
    if not path.is_file():
        die(f"{arg} not found. Pass the path of the plan file, e.g. work/plans/<date>-<slug>.md (see: ls work/plans).")
    return path


def parse_plan(path):
    meta, body = split_header(path.read_text(encoding="utf-8"))
    if meta is None:
        die(f"{path} has no header block (--- ... ---). Create plans with: work.py new-plan --spec <spec>")
    heads = list(TASK_HEAD.finditer(body))
    tasks = []
    for i, h in enumerate(heads):
        chunk = body[h.end():heads[i + 1].start() if i + 1 < len(heads) else len(body)]
        fields, lists, current = {}, {}, None
        for line in chunk.splitlines():
            m = FIELD.match(line)
            if m:
                fields[m.group(1)] = m.group(2)
                current = m.group(1) if m.group(1) in LIST_FIELDS else None
            elif current and line.strip():
                lists.setdefault(current, []).append(line.strip().lstrip("-*0123456789. ").strip())
        tasks.append(Task(h.group(1), h.group(2), fields, lists))
    return meta, body, tasks


def overlap(a, b):
    """Two file lists touch the same path (a path ending in / covers everything under it)."""
    for x in a:
        for y in b:
            if x == y or (x.endswith("/") and y.startswith(x)) or (y.endswith("/") and x.startswith(y)):
                return True
    return False


def plan_problems(path):
    meta, body, tasks = parse_plan(path)
    problems = []
    if meta.get("status") not in PLAN_STATUSES:
        problems.append(f"header 'status' must be one of {', '.join(PLAN_STATUSES)}.")
    if meta.get("auto_execute") not in ("true", "false"):
        problems.append("header 'auto_execute' must be true or false.")
    spec, reqs = root() / meta.get("spec", ""), None
    missing = spec_in_kb(str(spec)) if meta.get("spec") else None
    if not meta.get("spec") or missing:
        problems.append(missing if missing and not missing.endswith(" not found.") else f"header 'spec' must point to the approved spec file (got '{meta.get('spec', '')}').")
    else:
        spec_body = spec.read_text(encoding="utf-8")  # section() skips a header block, so a feature's header is never parsed
        ok, why = spec_approved(str(spec))
        if not ok:
            problems.append(why or "the spec is not approved. The user must approve the spec before a plan exists.")
        reqs = {int(n) for n in REQ.findall(section(spec_body, "Requirements") or "")}
    covered = set()
    if "{{" in body or "<!-- guide:" in body:
        problems.append("template text is left. Replace every '<!-- guide: ... -->' and {{...}}.")
    if not tasks:
        problems.append("no tasks. Add '### Task 1: <title>' blocks.")
    nums = [t.num for t in tasks]
    if nums != [str(i) for i in range(1, len(tasks) + 1)]:
        problems.append(f"tasks must be numbered 1, 2, 3 ... in order (found {', '.join(nums)}).")
    for t in tasks:
        where = f"Task {t.num}"
        if not t.title:
            problems.append(f"{where}: title is empty.")
        if t.status not in TASK_STATUSES:
            problems.append(f"{where}: '- Status:' must be one of {', '.join(TASK_STATUSES)}.")
        for d in t.deps:
            if d == t.num or d not in nums:
                problems.append(f"{where}: 'Depends on' has '{d}', which is not another task number. Use 'none' or e.g. '1, 3'.")
        if not t.files:
            problems.append(f"{where}: '- Files:' lists no files. List every file the task creates or edits.")
        if not t.steps:
            problems.append(f"{where}: '- Steps:' has no numbered steps under it.")
        tests = t.tests
        if not tests:
            problems.append(f"{where}: '- Tests:' is empty. List the planned tests, or write 'none: <reason>' "
                            "if the task changes no behaviour.")
        elif not (len(tests) == 1 and re.match(r"(?i)none:\s*\S", tests[0])):
            for line in tests:
                if not re.search(r"\bR\d+\b", line) or "fails if" not in line.lower():
                    problems.append(f"{where}: test '{line[:60]}' must say which requirement it proves (R1...) "
                                    "and 'fails if <how the code could break>'. Drop tests that cannot say both.")
        if "`" not in t.fields.get("Verify", ""):
            problems.append(f"{where}: '- Verify:' needs an exact command in backticks.")
        named = {int(n) for n in re.findall(r"\bR(\d+)\b", t.fields.get("Requirement", ""))}
        covered |= named
        if reqs is not None and (unknown := sorted(named - reqs)):
            problems.append(f"{where}: '- Requirement:' names {', '.join(f'R{n}' for n in unknown)}, which the spec "
                            f"does not define (the spec has {', '.join(f'R{n}' for n in sorted(reqs)) or 'none'}). "
                            "Use only R-numbers from the spec's '## Requirements'.")
    for n in sorted((reqs or set()) - covered):
        problems.append(f"R{n} is not covered by any task. Add R{n} to the '- Requirement:' line of the task "
                        "that implements it, or add a task for it.")
    if not problems:
        try:  # check the whole graph, as if nothing were done yet, so cycles through finished tasks are caught too
            waves([Task(t.num, t.title, {**t.fields, "Status": "todo"}, t.lists) for t in tasks])
        except ValueError as e:
            problems.append(str(e))
    return meta, tasks, problems


def waves(tasks):
    """Group unfinished tasks into waves: dependencies first, never two tasks on the same file in one wave."""
    by_num = {t.num: t for t in tasks}
    finished = {t.num for t in tasks if t.status == "done"}
    pending = [t for t in tasks if t.status != "done"]
    out, blocked = [], [t for t in pending if t.status == "blocked"]
    pending = [t for t in pending if t.status != "blocked"]
    while pending:
        ready = [t for t in pending if all(d in finished for d in t.deps)]
        if not ready:
            stuck = ", ".join(t.num for t in pending)
            if blocked or any(by_num[d].status == "blocked" for t in pending for d in t.deps if d in by_num):
                break
            raise ValueError(f"dependency cycle between tasks {stuck}. Fix their 'Depends on' lines.")
        wave, used = [], []
        for t in ready:
            if not overlap(t.files, used):
                wave.append(t)
                used += t.files
        out.append(wave)
        finished.update(t.num for t in wave)
        pending = [t for t in pending if t not in wave]
    return out, blocked


def waves_or_die(tasks):
    try:
        return waves(tasks)
    except ValueError as e:
        die(str(e))


def cmd_new_plan(args):
    spec = Path(args.spec).resolve()
    if missing := spec_in_kb(args.spec):
        die(missing)
    text = spec.read_text(encoding="utf-8")
    ok, why = spec_approved(args.spec)
    if not ok:
        die(why or "the spec is not approved. Show it to the user and wait for an explicit approval, then run approve-spec.")
    m = re.search(r"(?m)^# Spec: (.+?)\s*$", text)
    title = (split_header(text)[0] or {}).get("title") if in_work_specs(args.spec) else (m.group(1) if m else None)
    if args.plan_only:
        auto, source = False, "from --plan-only"
    else:  # read before new_file, so a broken settings file leaves no plan behind
        settings, data = load_settings()
        auto = settings["auto_execute"]
        source = f"from {SETTINGS_FILE}" if "auto_execute" in (data or {}) else f"default, not set in {SETTINGS_FILE}"
    rel = spec.relative_to(root()).as_posix()
    path = new_file("plan", title or spec.stem, {"spec": rel, "auto_execute": cli_text(auto)})
    print(f"Created {path} (auto_execute: {cli_text(auto)}).\n"
          f"auto_execute: {cli_text(auto)} ({source})\n"
          f"Fill it, then run: work.py check {path.relative_to(root()).as_posix()}")


def cmd_check(args):
    _, tasks, problems = plan_problems(plan_file(args.plan))
    if problems:
        print("Plan has problems. Fix each one, then run check again:")
        for p in problems:
            print(f"  - {p}")
        return 1
    for t in tasks:  # a warning, not a problem: plans that already pin a count must still run
        if t.status != "done" and PINNED_COUNT.search(t.fields.get("Verify", "").partition("->")[2]):
            print(f"WARNING: Task {t.num}: '- Verify:' pins a test count. Write no count after `->`: a review fix may "
                  "add a test, and more tests must still pass. Only the plan's writer fixes this; when you execute a plan, go on.")
    print(f"Plan OK: {len(tasks)} task(s).")
    return cmd_waves(args)


def cmd_waves(args):
    meta, _, tasks = parse_plan(plan_file(args.plan))
    plan, blocked = waves_or_die(tasks)
    done = sum(t.status == "done" for t in tasks)
    print(f"Progress: {done}/{len(tasks)} done. auto_execute: {meta.get('auto_execute')}")
    for i, wave in enumerate(plan, 1):
        label = "run these in parallel" if len(wave) > 1 else "single task"
        print(f"Wave {i} ({label}): " + ", ".join(f"Task {t.num} ({t.title})" for t in wave))
    for t in blocked:
        print(f"BLOCKED: Task {t.num} ({t.title}). A person must unblock it; tasks that depend on it wait.")
    if not plan and not blocked:
        print("All tasks are done. Next: verification-before-completion, then requesting-code-review, then finishing-a-development-branch.")
    return 0


def cmd_next(args):
    meta, _, tasks = parse_plan(plan_file(args.plan))
    if meta.get("auto_execute") == "false" and not args.force:
        print(f"auto_execute is false (plan only, or auto-run is off in {SETTINGS_FILE}). Do not start tasks. Ask the user before executing.")
        return 0
    doing = [t for t in tasks if t.status == "doing"]
    if doing:
        print("Finish or reset these first (status 'doing'): " + ", ".join(f"Task {t.num}" for t in doing))
        return 0
    plan, blocked = waves_or_die(tasks)
    if not plan:
        return cmd_waves(args)
    print("Start now (in parallel if more than one):")
    for t in plan[0]:
        print(f"- Task {t.num}: {t.title}  [files: {', '.join(t.files)}]")
    return 0


def cmd_set(args):
    path = plan_file(args.plan)
    if args.status not in TASK_STATUSES:
        die(f"status must be one of {', '.join(TASK_STATUSES)}.")
    text = path.read_text(encoding="utf-8")
    m = re.search(rf"(?ms)^### Task {re.escape(args.task)}:.*?(?=^### Task |\Z)", text)
    if not m:
        die(f"no 'Task {args.task}' in {args.plan}.")
    block, n = re.subn(r"(?m)^- Status:.*$", f"- Status: {args.status}", m.group(0), count=1)
    if not n:
        die(f"Task {args.task} has no '- Status:' line.")
    if args.status == "doing":
        spec = parse_plan(path)[0].get("spec", "")
        feature = root() / spec
        state, bin_, _ = brain_state() if spec and not in_work_specs(str(feature)) else ("off", None, "")
        if state == "on":  # idempotent in Brain, so it runs on every start
            code, out, err = run_brain(bin_, "mark-feature", str(feature))
            print(out + err, end="")
            if code:
                print(f"WARNING: brain mark-feature failed (exit {code}). Fix: read the lines above, then run: \"{bin_}\" mark-feature \"{feature}\"")
    path.write_text(text[:m.start()] + block + text[m.end():], encoding="utf-8")
    if args.status == "doing" and not parse_plan(path)[0].get("start_commit") and (head := git("rev-parse", "--short", "HEAD")):
        set_header(path, "start_commit", head[0])  # so the run can be resumed and reported in a new session
    print(f"Task {args.task}: status = {args.status}")
    _, _, tasks = parse_plan(path)
    if all(t.status == "done" for t in tasks):
        set_header(path, "status", "done")
        print("All tasks done: plan status = done.")
    return 0


# ---------------------------------------------------------------- report

MARKER = "== clear-coding report {}: your reply is exactly the lines below, with every <...> filled in =="
REPORT_END = "== end of clear-coding report: your reply ends with the line above =="
MARKER_ON = ("== clear-coding report {}: write the lines below, with every <...> filled in, as the first text of the message "
             "that opens the next skill ==")
DOCS_OPTIONAL = "Docs: <what you updated by the project's docs instructions; delete this line if nothing>"  # as in gate.py
SLOTS = {  # slot -> what fills it; a template uses these exact slots for what a script can know
    "<git status --short>": "the lines of `git status --short`, or 'clean'",
    "<git branch --show-current>": "the current branch",
    "<git diff --stat>": "the last line of `git diff --stat`, or 'no changes'",
    "<start commit>": "--start (default: start_commit in the --plan header), as a short hash",
    "<changed since start commit>": "`git diff --name-only <start commit>`, then the ?? lines of `git status --short`",
    "<old test lines changed>": "lines of tests that existed at the start commit (or HEAD) and are now changed or gone",
    "<plan>": "--plan, relative to the git root",
    "<plan progress>": "'<done>/<total> tasks done' from the plan file",
    "<skill_lint.py>": "the summary line of skill_lint.py on the git root, then its ERROR lines",
}


def git(*args):
    p = subprocess.run(["git", *args], capture_output=True, text=True)
    return p.stdout.rstrip("\n").splitlines() if p.returncode == 0 else None


TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|specs?|fixtures)/|(^|/)(test_|conftest)[^/]*$|[._-](test|spec)s?\.\w+$|Tests?\.\w+$")


def old_tests(start):
    """Test files that existed at `start` and since lost or changed lines. Counts only: a test line with <...> would read as an open slot."""
    rows = [l.split("\t") for l in git("-c", "core.quotepath=off", "diff", "--numstat", "--no-renames", "--diff-filter=MD", start) or []]
    return [f"{path} ({gone} old lines changed or removed)" for _, gone, path in rows
            if gone != "0" and TEST_FILE.search(path) and not path.startswith("work/")]


def output_block(skill):
    """The lines of the first fenced block under '## Output' (outside any fence) in the skill's SKILL.md."""
    path = PLUGIN_ROOT / "skills" / skill / "SKILL.md"
    if not path.is_file():
        names = sorted(p.parent.name for p in (PLUGIN_ROOT / "skills").glob("*/SKILL.md"))
        die(f"no skill '{skill}' in {PLUGIN_ROOT / 'skills'}. Use one of: {', '.join(names)}. "
            "Example: work.py report test-driven-development")
    fence, in_output, block = False, False, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("```"):
            if in_output and not fence:
                block = []
            elif block is not None:
                return [l.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN_ROOT)) for l in block]
            fence = not fence
        elif block is not None:
            block.append(line)
        elif not fence and line.startswith("## "):
            in_output = line.strip() == "## Output"
    die(f"{path} has no fenced block under '## Output'. Write the reply template there in a ``` block.")


def slot_value(slot, args):
    """The lines that fill `slot`, or None to leave it for the model."""
    if slot == "<git status --short>":
        return None if (lines := git("status", "--short")) is None else lines or ["clean"]
    if slot == "<git branch --show-current>":
        return git("branch", "--show-current") or None
    if slot == "<git diff --stat>":
        return None if (lines := git("diff", "--stat")) is None else lines[-1:] or ["no changes"]
    if slot == "<start commit>" and args.start:
        return [args.start]
    if slot == "<changed since start commit>" and args.start:
        new = [l for l in git("status", "--short") or [] if l.startswith("??")]
        return (git("diff", "--name-only", args.start) or []) + new or ["none"]
    if slot == "<old test lines changed>":
        return None if git("rev-parse", "HEAD") is None else old_tests(args.start or "HEAD") or ["none"]
    if slot == "<plan>" and args.plan:
        return [args.plan]
    if slot == "<plan progress>" and args.plan:
        _, _, tasks = parse_plan(plan_file(args.plan))
        return [f"{sum(t.status == 'done' for t in tasks)}/{len(tasks)} tasks done"]
    if slot == "<skill_lint.py>":
        p = subprocess.run([sys.executable, str(PLUGIN_ROOT / "scripts" / "skill_lint.py"), str(root())],
                           capture_output=True, text=True)
        lines = p.stdout.splitlines()
        summary = [l for l in lines if "skill(s) checked" in l]
        return summary + [l for l in lines if l.startswith("ERROR")] if summary else None
    return None


def cmd_report(args):
    source = "--start"
    if args.plan:
        path = plan_file(args.plan)
        args.plan = path.relative_to(root()).as_posix()
        if not args.start:
            args.start, source = parse_plan(path)[0].get("start_commit"), "start_commit in the plan header:"
    if args.start:
        start = git("rev-parse", "--short", "--verify", "--quiet", f"{args.start}^{{commit}}")
        if not start:
            die(f"{source} {args.start} is not a commit here. Pass the hash you noted at the start "
                "(find it with `git log --oneline`) as --start, or put it on the start_commit line of the plan.")
        args.start = start[0]
    out = []
    for line in output_block(args.skill):
        for slot in SLOTS:
            if slot in line and (value := slot_value(slot, args)) is not None:
                if line.strip() == slot:  # a slot on a line of its own becomes one line per value
                    line = "\n".join(value)
                else:
                    line = line.replace(slot, "; ".join(value))
        out.append(line)
    if args.skill == "finishing-a-development-branch":  # only here: brain_state() may clone the KB
        docs = {"on": "Docs: <one line from brain:update-docs>", "unavailable": "Docs: brain: unavailable",
                "off": DOCS_OPTIONAL}[brain_state()[0]]
        out.insert(next(i for i, l in enumerate(out) if l.startswith("Tests:")) + 1, docs)
    goes_on = False
    if args.plan and args.skill in ("writing-plans", "subagent-driven-development", "executing-plans"):
        meta = parse_plan(plan_file(args.plan))[0]
        goes_on = meta.get("auto_execute") == "true" if args.skill == "writing-plans" else meta.get("status") == "done"
    print((MARKER_ON if goes_on else MARKER).format(args.skill))
    print("\n".join(out))
    print("== end of clear-coding report ==" if goes_on else REPORT_END)
    return 0


def cmd_menu(args):
    current = git("branch", "--show-current")
    if current is None:
        die("this folder is not in a git repository. Fix: run the command from your project's folder.")
    branch = current[0] if current else ""
    if branch in ("", "main", "master", args.base):
        die(f"{'no branch is checked out (detached HEAD)' if not branch else f'the current branch is {branch}'}, so there is "
            "no menu. Fix: Ask the user which branch to finish, check it out, then run the command again.")
    local = git("for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads") or []
    listed = ", ".join(local[:10])
    base = args.base
    if base is None:
        found = [b for b in ("main", "master") if b in local]
        if len(found) != 1:
            die(f"the local branches hold {'both' if found else 'neither of'} main and master. Fix: Ask the user which branch "
                "to merge into, then run it again with --base <branch>.")
        base = found[0]
    elif base not in local:
        die(f"--base {base} is not a local branch. The local branches are: {listed}. Fix: run it again with --base <branch>, "
            "one of these.")
    top = (git("rev-parse", "--show-toplevel") or [""])[0]
    count = git("rev-list", "--count", f"refs/heads/{base}..refs/heads/{branch}")
    status = git("-C", top, "status", "--short")
    if count is None or status is None:
        die(f"git could not compare {branch} with {base} or read the status. Fix: run `git status` and "
            f"`git log {base}..{branch}` and follow what they say.")
    n = int(count[0])
    if not n and not status:
        die(f"nothing to finish, so there is no menu. Tell the user that {branch} has nothing {base} does not have.")
    commits = f"{n} commit{'' if n == 1 else 's'}"
    out = [f"Branch {branch}: {commits} ahead of {base}. Tests: `<test command>` -> <summary line>."]
    if status:
        paths = [f"{l[3:]} ({'new file' if l[:2] == '??' or 'A' in l[:2] else 'deleted' if 'D' in l[:2] else 'modified'})"
                 for l in status]
        if len(paths) > 10:
            paths[10:] = [f"and {len(paths) - 10} more"]
        out.append(f"Not committed: {'; '.join(paths)}. Options 1 and 2 do not include these.")
    dirs = git("rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir")
    state, bin_, _ = brain_state()
    unpublished = state == "on" and run_brain(bin_, "publish", "--check")[0] != 0
    if dirs and dirs[0] != dirs[1]:
        unchecked = state != "on" and (Path(top) / ".brain" / "kb").exists()
        if status or unchecked:  # steps 10 and 11 of the skill stop there
            why = "files are not committed" if status else f"{top}/.brain/kb may hold unpublished edits"
            out.append(f"Worktree: {top}. It is kept, and option 4 deletes nothing, because {why}.")
        else:
            out.append(f"Worktree: {top}. Option{' 1 also removes' if unpublished else 's 1 and 4 also remove'} this folder, "
                       "and option 2 does if the push works.")
    if unpublished:
        out.append("Options 1 and 2 first publish the KB edits in this folder to the shared KB, also edits from earlier "
                   "sessions. That may add a small commit to the branch. If it fails, nothing is merged or pushed and I "
                   "ask you. Option 4 deletes nothing until the KB edits are published or discarded.")
    out += ["", "What should I do with this branch?",
            f"1. Merge it into {base} here, on this machine. The branch is kept.",
            f"2. Push it to origin and prepare a merge request into {base}.",
            "3. Keep it as it is. Nothing changes.",
            f"4. Discard it: delete the branch and its {commits} for good. You must type the word discard.",
            "", "Reply with 1, 2, 3 or 4."]
    print("\n".join(out))
    return 0


def brain_bin():
    """The bin/brain of the Brain plugin if its bin/ is on PATH (symlinks resolved), else None. Never shutil.which."""
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry:  # an empty entry means the current folder
            continue
        try:
            d = Path(entry).resolve()
            if d.name != "bin":
                continue
            name = json.loads((d.parent / ".claude-plugin" / "plugin.json").read_text()).get("name")
        except (OSError, ValueError, AttributeError, RuntimeError):  # RuntimeError: symlink loop before 3.13
            continue
        if name == "brain" and (d / "brain").is_file():
            return d / "brain"
    return None


def brain_state():
    """('on'|'off'|'unavailable', bin or None, reason). `brain enabled`: 0 on, 1 and silent off, else unavailable."""
    bin_ = brain_bin()
    if not bin_:
        return "off", None, ""
    try:
        r = subprocess.run([str(bin_), "enabled"], capture_output=True, text=True, errors="replace", timeout=75)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "unavailable", bin_, f"`brain enabled` did not run ({type(e).__name__}). Fix: run `{bin_} enabled` by hand"
    out = r.stdout.strip() or r.stderr.strip()  # Brain's reason is its stdout line; stderr is noise unless alone
    if r.returncode == 0:
        return "on", bin_, ""
    if r.returncode == 1 and not out:
        return "off", bin_, ""
    if r.returncode == 2:  # an old Brain without `enabled` fails in argparse
        return "unavailable", bin_, "this Brain has no `enabled` command. Fix: update the Brain plugin"
    return "unavailable", bin_, (out.splitlines() or [f"`brain enabled` exited {r.returncode}"])[0]


def brain_state_lines(state, bin_, reason):
    if state == "unavailable":
        return [f"brain: unavailable. Brain is on for this project but cannot be used: {reason.rstrip('.')}. "
                "Brain steps are skipped; the rest of the work goes on."]
    if state == "off":  # global-0012: a user without Brain never reads its name
        return ["docs: follow this project's own docs instructions; if it has none, skip this step "
                "and do not mention the skipped step in your reply"]
    return ["brain: on", f"brain bin: {bin_}"]


def cmd_brain(args):
    state, bin_, reason = brain_state()
    if args.action != "publish" or state != "on":
        print("\n".join(brain_state_lines(state, bin_, reason)))
        return 0
    sys.stdout.flush()
    os.execv(str(bin_), [str(bin_), "publish", *(["--check"] if args.check else [])])


def main(argv=None):
    ap = argparse.ArgumentParser(prog="work.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new-spec", help="create a spec file and print its path")
    s.add_argument("--title", required=True)
    s = sub.add_parser("brain", help="print how this project's docs steps run; 'brain publish [--check]' publishes them")
    s.add_argument("action", nargs="?", choices=["publish"])
    s.add_argument("--check", action="store_true")
    s = sub.add_parser("check-spec", help="run approve-spec's checks without changing the spec, then print the approval message (after a review)")
    s.add_argument("spec")
    s = sub.add_parser("approve-spec", help="mark a spec approved (only after the user explicitly approves it)")
    s.add_argument("spec")
    s = settings = sub.add_parser("settings", help=f"print the settings ({SETTINGS_FILE}, else defaults) as one JSON "
                                  "line; 'settings set <key> <value>' changes one")
    s.add_argument("action", nargs="?", choices=["set"], help="change one setting")
    s.add_argument("key", nargs="?", help=", ".join(SETTINGS))
    s.add_argument("value", nargs="?", help=ALLOWED)
    s = sub.add_parser("new-plan", help="create a plan for an approved spec")
    s.add_argument("--spec", required=True)
    s.add_argument("--plan-only", action="store_true",
                   help="the user opted out of automatic execution (else auto_execute comes from settings)")
    for name, text in (("check", "validate a plan and show its waves"), ("waves", "show which tasks run in parallel"),
                       ("next", "show the tasks to start now")):
        s = sub.add_parser(name, help=text)
        s.add_argument("plan")
        if name == "next":
            s.add_argument("--force", action="store_true", help="the user said to execute even though auto_execute is false")
    s = sub.add_parser("report", help="print the skill's Output block with what a script can fill already filled; "
                       "your reply is those lines, every <...> filled in")
    s.add_argument("skill", help="the skill folder name, e.g. test-driven-development")
    s.add_argument("--plan", help="the plan file, for <plan> and <plan progress>")
    s.add_argument("--start", help="the commit the run started from (default: start_commit of --plan), for <start commit> and "
                   "<changed since start commit>")
    s = sub.add_parser("menu", help="print the finishing menu of the current branch with its facts filled in; "
                       "your reply is those lines, every <...> filled in")
    s.add_argument("--base", help="the branch to merge into (default: main or master, whichever exists)")
    s = sub.add_parser("set", help="set a task's status")
    s.add_argument("plan")
    s.add_argument("task")
    s.add_argument("status", choices=TASK_STATUSES)
    args = ap.parse_args(argv)
    if args.cmd == "settings" and (args.action is None) != (args.value is None):
        settings.error("'settings set' needs a key and a value, e.g.: work.py settings set spec_review parallel")
    try:
        cwd = Path.cwd().resolve()
        inside = cwd.is_relative_to(PLUGIN_ROOT)
        if m := re.match(r"(.+?)/\.brain/kb(?=/|$)", cwd.as_posix()):  # a git repo of its own, where Brain says "unavailable"
            for key in ("spec", "plan"):
                if (value := getattr(args, key, None)) and (cwd / value).exists():
                    setattr(args, key, os.path.relpath(cwd / value, m[1]))
            os.chdir(m[1])
    except FileNotFoundError:
        inside = False  # the current folder was deleted, for example a removed worktree
    if inside:  # project files would be read and written in the plugin
        die("the current folder is inside the clear-coding plugin, not your project, so nothing was read or written. "
            "Fix: run the same command from your project's root folder, with the full script path: "
            f'python3 "{Path(__file__).resolve()}" {args.cmd} ...')
    return globals()["cmd_" + args.cmd.replace("-", "_")](args) or 0


if __name__ == "__main__":
    try:
        code = main()
    except SystemExit as e:  # die() and argparse errors
        code = e.code or 0
    except Exception:
        traceback.print_exc()
        code = 1
    if code:
        sys.stdout.flush()  # keep the EXIT CODE line last when stdout and stderr share one pipe
        print(f"EXIT CODE: {code}", file=sys.stderr)
    sys.exit(code)
