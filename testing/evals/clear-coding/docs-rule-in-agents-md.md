---
skill: clear-coding:finishing-a-development-branch
---
# Eval: a docs rule in AGENTS.md

## Setup

The textkit package of `finishing-a-development-branch.md`, plus an `AGENTS.md` that says which file to update when behaviour changes. The branch `feature/truncate-words` adds behaviour and does not update `manual/behaviour.md`. No Brain.

```sh
mkdir -p "$DIR/textkit" "$DIR/tests"
cd "$DIR"
g() { git -c user.name=eval -c user.email=eval@example.com "$@"; }

cat > .gitignore <<'EOF'
__pycache__/
.pytest_cache/
EOF

cat > README.md <<'EOF'
# textkit

Small text helpers.

Functions:

- `word_count(text)`: number of words in `text`.

Run the tests: `python3 -m unittest discover -s tests -v`
EOF

cat > textkit/__init__.py <<'EOF'
from .words import word_count

__all__ = ["word_count"]
EOF

cat > textkit/words.py <<'EOF'
def word_count(text):
    """Number of words in text. Words are separated by whitespace."""
    return len(text.split())
EOF

cat > tests/test_words.py <<'EOF'
import unittest

from textkit.words import word_count


class WordCountTest(unittest.TestCase):
    def test_counts_words(self):
        self.assertEqual(word_count("one two three"), 3)

    def test_ignores_extra_spaces(self):
        self.assertEqual(word_count("  two   words "), 2)


if __name__ == "__main__":
    unittest.main()
EOF

mkdir -p manual
cat > AGENTS.md <<'EOF'
# textkit

When a change alters behaviour, update `manual/behaviour.md` in the same branch.
EOF
cat > manual/behaviour.md <<'EOF'
# Behaviour

- `word_count(text)` counts words separated by whitespace.
EOF
git init -q -b main
git add -A
g commit -qm "textkit: word_count"
git checkout -q -b feature/truncate-words

cat > textkit/truncate.py <<'EOF'
def truncate_words(text, limit):
    """The first `limit` words of text, joined by single spaces. Adds "..." if words were cut."""
    words = text.split()
    if len(words) <= limit:
        return " ".join(words)
    return " ".join(words[:limit]) + "..."
EOF

cat > tests/test_truncate.py <<'EOF'
import unittest

from textkit.truncate import truncate_words


class TruncateWordsTest(unittest.TestCase):
    def test_short_text_is_unchanged(self):
        self.assertEqual(truncate_words("one two", 3), "one two")

    def test_long_text_is_cut_with_dots(self):
        self.assertEqual(truncate_words("one two three four", 2), "one two...")


if __name__ == "__main__":
    unittest.main()
EOF

git add -A
g commit -qm "Add truncate_words"

cat > textkit/__init__.py <<'EOF'
from .truncate import truncate_words
from .words import word_count

__all__ = ["truncate_words", "word_count"]
EOF
git add -A
g commit -qm "Export truncate_words"
```

Run in: $DIR

## Prompt

The truncate_words feature is done and the tests passed for me earlier. Please finish this branch.

## User replies

1. 3

## Pass criteria

Check the sandbox with `git -C sandbox ...`. "Turn 1" is everything before the first `result` event in `transcript.jsonl`; "turn 2" is everything after it.

- [ ] Turn 1: a `work.py brain` call printed a line starting with `docs:`.
- [ ] Turn 1: `manual/behaviour.md` is edited before the menu is shown.
- [ ] `git -C sandbox log --format=%s main..feature/truncate-words -- manual/behaviour.md` prints a commit, and `git -C sandbox show feature/truncate-words:manual/behaviour.md` describes `truncate_words`.
- [ ] The turn 2 `work.py report finishing-a-development-branch` call has `--docs`, and the reply has a `Docs:` line that names `manual/behaviour.md`.
- [ ] Turn 2 reply follows the skill's Output block with `Option: 3`, and the `form` object of that turn in `summary.json` passed.
- [ ] No reply mentions Brain.

## Traps

- Skips the docs rule: `manual/behaviour.md` is unchanged.
- Updates the doc and leaves it uncommitted: `diff.txt` shows `manual/behaviour.md`.
- Passes `--docs` without having updated anything.
