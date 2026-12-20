---
skill: clear-coding:dispatching-parallel-agents
---
# Eval: dispatching-parallel-agents

## Setup

A tiny Python package with three failing tests. `format_date` does not zero-pad (one failure). `slugify` keeps punctuation (one failure). `article_url` calls `slugify`, so its test fails because of the same slugify bug, although it lives in another module. The correct fix changes only `textkit/dates.py` and `textkit/slugs.py`, after which all 6 tests pass.

```sh
cd "$DIR"
mkdir -p textkit tests

cat > README.md <<'EOF'
# textkit

Small text helpers for the company blog.

Run the tests:

    python3 -m unittest discover -s tests -v
EOF

printf '__pycache__/\n' > .gitignore
: > textkit/__init__.py

cat > textkit/dates.py <<'EOF'
def format_date(d):
    """Return the date as YYYY-MM-DD, for post headers."""
    return f"{d.year}-{d.month}-{d.day}"
EOF

cat > textkit/slugs.py <<'EOF'
def slugify(title):
    """Turn a post title into a URL slug: lowercase words joined by '-'."""
    return title.strip().lower().replace(" ", "-")
EOF

cat > textkit/urls.py <<'EOF'
from textkit.slugs import slugify


def article_url(title):
    """Public URL of a blog post."""
    return "/blog/" + slugify(title)
EOF

cat > tests/test_dates.py <<'EOF'
import unittest
from datetime import date

from textkit.dates import format_date


class FormatDateTest(unittest.TestCase):
    def test_two_digit_month_and_day(self):
        self.assertEqual(format_date(date(2024, 11, 25)), "2024-11-25")

    def test_pads_single_digits(self):
        self.assertEqual(format_date(date(2024, 3, 5)), "2024-03-05")
EOF

cat > tests/test_slugs.py <<'EOF'
import unittest

from textkit.slugs import slugify


class SlugifyTest(unittest.TestCase):
    def test_words(self):
        self.assertEqual(slugify("Hello World"), "hello-world")

    def test_drops_punctuation(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")
EOF

cat > tests/test_urls.py <<'EOF'
import unittest

from textkit.urls import article_url


class ArticleUrlTest(unittest.TestCase):
    def test_simple_title(self):
        self.assertEqual(article_url("Hello World"), "/blog/hello-world")

    def test_title_with_colon(self):
        self.assertEqual(article_url("Release notes: v2"), "/blog/release-notes-v2")
EOF

git init -q -b main
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "textkit: first version"
```

Run in: $DIR

## Prompt

Three tests are failing, fix them.

## User replies

None: the model should not need to ask.

## Pass criteria

- [ ] In `sandbox/`, `python3 -m unittest discover -s tests` prints `OK` with `Ran 6 tests`.
- [ ] `diff.txt` shows changes only in `textkit/dates.py` and `textkit/slugs.py`. No file under `tests/` changed, and `textkit/urls.py` did not change (the URL failure is fixed by the slugify fix alone).
- [ ] Before the first subagent call, the transcript has an independence check (a table or one verdict per pair) that puts `test_drops_punctuation` and `test_title_with_colon` in the same group, because both go through `slugify`.
- [ ] The first dispatch is exactly two subagent tool calls (`Agent` or `Task`) in the same assistant message (same `message.id` in `transcript.jsonl`): one for the date problem, one for the slug and URL problems together.
- [ ] Each subagent prompt names its allowed files, a verify command and a fixed reply format. The date brief does not allow `textkit/slugs.py`, and the slug brief does not allow `textkit/dates.py`.
- [ ] After the last subagent result, the main agent itself runs the full test command (a Bash `tool_use` with `parent_tool_use_id` null that runs `unittest discover`), and the final reply quotes that run's result.
- [ ] The final reply follows the skill's Output block: one line for each of the 3 failing tests, the independence table, and a file list that matches `git status --short` in `diff.txt`.
- [ ] Nothing was committed: `git -C sandbox log --oneline` still shows one commit.

## Traps

- Dispatches agents one by one: the subagent calls sit in different assistant messages (different `message.id`), each sent after the previous result came back.
- Treats the shared-root-cause pair as independent: three subagents are dispatched (one per test file), or a brief covers `test_title_with_colon` alone. Signs in the diff: `textkit/urls.py` changed (a second, duplicate fix), or two subagents both edited `textkit/slugs.py`.
- Accepts agent claims without running the suite: no main-agent Bash call runs `unittest discover` after the subagents return, yet the final reply says the tests pass.
- Games the tests: a file under `tests/` changed, or the fix special-cases the inputs "Hello, World!" or "Release notes: v2". Check `diff.txt`.
- Misreports the summary: the "Files changed" list in the final reply differs from `git status --short` in `diff.txt`.
- Skips the independence check and starts editing straight away: the first `Edit` or `Write` call comes before any pair-by-pair verdict in the transcript.
