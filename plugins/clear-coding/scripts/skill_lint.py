#!/usr/bin/env python3
"""skill_lint.py - check every skill in this repo against the writing-skills rules, and that SKILLS.md lists each one.

Usage: python3 plugins/clear-coding/scripts/skill_lint.py [repo-root]
Exit codes: 0 ok, 1 errors found. Python 3.11+, standard library only.
"""
import re
import sys
from pathlib import Path

REQUIRED = ("## When to use", "## Steps", "## Stop and ask", "## Hard rules", "## Output")
MAX_SKILL_LINES = 200
MAX_REF_LINES = 300
MAX_CORE_CHARS = 6000
EXTERNAL_PLUGINS = {"brain", "clear-coding"}
EVAL_DIR = "testing/evals"
CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯]")
# How a user's answer resumes the run: the `Next:` line a question ends with, or a step about the answer.
RESUME = re.compile(r"(?i)waiting for your answer, then step|the user's (answer|reply)|when the user (answers|replies)"
                    r"|after the user (answers|replies|picks|chooses)|the next user message")


def front_matter(text):
    if not text.startswith("---\n") or (end := text.find("\n---\n", 3)) == -1:
        return None
    meta = {}
    for line in text[4:end].splitlines():
        key, sep, val = line.partition(":")
        if sep:
            meta[key.strip()] = val.strip().strip("\"'")
    return meta


def sections(text):
    """{heading: body} for each '## ' heading outside a code fence (a fenced example may show headings too)."""
    out, name, fence = {}, None, False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        elif not fence and line.startswith("## "):
            name = line[3:].strip()
            out[name] = []
            continue
        if name:
            out[name].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def lint(repo):
    errors = []
    plugins = repo / "plugins"
    skills = {(p.parent.parent.parent.name, p.parent.name): p for p in plugins.glob("*/skills/*/SKILL.md")}
    names = {name for _, name in skills}
    local = {plugin for plugin, _ in skills}
    # Skills of a plugin kept in another repo (brain <-> clear-coding) may be named; only local ones are checked.
    ref = re.compile(r"`(" + "|".join(sorted(local | EXTERNAL_PLUGINS)) + r"):([a-z0-9-]+)`")

    core = plugins / "clear-coding" / "core.md"
    if core.exists() and len(core.read_text(encoding="utf-8")) > MAX_CORE_CHARS:
        errors.append(f"{core.relative_to(repo)}: longer than {MAX_CORE_CHARS} characters; it is injected into every session.")

    for (plugin, name), path in sorted(skills.items()):
        rel = path.relative_to(repo)
        text = path.read_text(encoding="utf-8")
        meta = front_matter(text)
        if meta is None:
            errors.append(f"{rel}: no front matter (--- name/description ---).")
            continue
        if meta.get("name") != name:
            errors.append(f"{rel}: 'name' must be '{name}' (the folder name).")
        desc = meta.get("description", "")
        if not desc.startswith("Use when"):
            errors.append(f"{rel}: description must start with 'Use when' and say when to use the skill.")
        if len(desc) > 400:
            errors.append(f"{rel}: description is {len(desc)} characters; keep it under 400.")
        if re.search(r"(?im)^model:\s*.*large-model", text):
            errors.append(f"{rel}: do not pin an large-model model in a skill.")
        for heading in REQUIRED:
            if not re.search(rf"(?m)^{re.escape(heading)}", text):
                errors.append(f"{rel}: missing section '{heading}'.")
        parts = sections(text)
        if "Stop and ask" in parts and not RESUME.search("\n".join(parts.get(k, "") for k in ("Steps", "Stop and ask", "Output"))):
            errors.append(f"{rel}: has '## Stop and ask' but never says how the user's answer resumes the run. End each "
                          "question there with the line `Next: waiting for your answer, then step <n>` (the step that "
                          "uses the answer), or add a step that handles the user's answer.")
        lines = text.count("\n") + 1
        if lines > MAX_SKILL_LINES:
            errors.append(f"{rel}: {lines} lines; keep SKILL.md under {MAX_SKILL_LINES} and move detail to a reference file.")
        if not (repo / EVAL_DIR / plugin / f"{name}.md").exists():
            errors.append(f"{rel}: no eval scenario at {EVAL_DIR}/{plugin}/{name}.md.")
        for ref_plugin, ref_name in ref.findall(text):
            if ref_plugin in local and (ref_plugin, ref_name) not in skills:
                errors.append(f"{rel}: refers to skill '{ref_plugin}:{ref_name}', which does not exist.")
        for other in names:
            if re.search(rf"(?<![:\w-])`{re.escape(other)}`", text):
                errors.append(f"{rel}: write skill names with their plugin, e.g. `{plugin}:{other}`.")
        for var, base in (("CLAUDE_PLUGIN_ROOT", plugins / plugin), ("CLAUDE_SKILL_DIR", path.parent)):
            for target in re.findall(rf"\$\{{{var}\}}/([A-Za-z0-9_./-]+)", text):
                if not (base / target.rstrip(".")).exists():
                    errors.append(f"{rel}: ${{{var}}}/{target} does not exist.")

    catalog = repo / "SKILLS.md"
    if catalog.exists():
        listed = {(a, b) for a, b in ref.findall(catalog.read_text(encoding="utf-8")) if a in local}
        for plugin, name in sorted(set(skills) - listed):
            errors.append(f"SKILLS.md: skill '{plugin}:{name}' is missing. Add one table row for it.")
        for plugin, name in sorted(listed - set(skills)):
            errors.append(f"SKILLS.md: lists '{plugin}:{name}', which does not exist. Remove or rename that row.")

    # A bare script name in a file that never gives its full path sends a weak model searching the repo for it.
    scripts = {p.name for p in plugins.glob("*/scripts/*.py")}
    for path in sorted(plugins.glob("*/skills/**/*.md")):
        rel = path.relative_to(repo)
        text = path.read_text(encoding="utf-8")
        for name in sorted(scripts):
            if f"${{CLAUDE_PLUGIN_ROOT}}/scripts/{name}" in text:
                continue
            lines = [str(i) for i, line in enumerate(text.splitlines(), 1) if re.search(rf"(?<![\w/.-]){re.escape(name)}\b", line)]
            if lines:
                errors.append(f"{rel}:{','.join(lines)}: names `{name}` but never gives its full path. Write "
                              f"`python3 \"${{CLAUDE_PLUGIN_ROOT}}/scripts/{name}\" <command>` at its first mention, "
                              f"or, if another skill runs it, name that skill instead of the script.")

    for path in sorted(plugins.glob("*/**/*.md")):
        rel = path.relative_to(repo)
        text = path.read_text(encoding="utf-8")
        if CJK.search(text) and "target-model.md" not in path.name:
            errors.append(f"{rel}: contains CJK characters; write everything in English.")
        if path.name != "SKILL.md" and "/skills/" in path.as_posix() and text.count("\n") + 1 > MAX_REF_LINES:
            errors.append(f"{rel}: reference file longer than {MAX_REF_LINES} lines.")
    if not skills:
        errors.append(f"{plugins}: no skill found, so nothing was checked. Pass the repo root that holds "
                      "plugins/<plugin>/skills/<name>/SKILL.md.")
    return errors, len(skills)


if __name__ == "__main__":
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]).resolve()
    errors, count = lint(repo)
    for e in errors:
        print(f"ERROR {e}")
    print(f"\n{count} skill(s) checked, {len(errors)} error(s).")
    if errors:
        print("EXIT CODE: 1")
    sys.exit(1 if errors else 0)
