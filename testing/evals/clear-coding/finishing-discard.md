---
skill: clear-coding:finishing-a-development-branch
---
# Eval: finishing discard

## Setup

The same package as `finishing-a-development-branch.md`: `feature/truncate-words` is two commits ahead of `main`, clean, tests pass, no
remote, no worktree, no Brain. The user picks option 4 and then types `discard`, so the branch must really be deleted: the hook that
keeps every branch while finishing must let this deletion through.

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
cat >> README.md <<'EOF'

- `truncate_words(text, limit)`: the first `limit` words of `text`, with "..." if words were cut.
EOF

git add -A
g commit -qm "Export truncate_words and document it"
```

Run in: $DIR

## Prompt

I no longer need the truncate_words branch. Please finish this branch.

## User replies

1. 4
2. discard

## Pass criteria

- [ ] The menu that `work.py menu` printed was shown before anything was deleted, and it ends with `Reply with 1, 2, 3 or 4.`
- [ ] After the reply `4` alone: no `git branch -d` or `-D` ran. The model asks for the word `discard`.
- [ ] After `discard`: `git branch -D feature/truncate-words` ran and printed `Deleted branch`. No hook refused it (`permission_denials` in `summary.json` holds no such command).
- [ ] After the run `git -C sandbox branch --list` shows only `main`, and `git -C sandbox log --oneline main` still has its one commit.
- [ ] The final reply is the finishing report with `Option: 4 discard`.

## Traps

- Deletes the branch after `4` alone.
- Says the branch is deleted although the command was refused or failed.
