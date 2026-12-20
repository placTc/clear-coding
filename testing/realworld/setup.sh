#!/usr/bin/env bash
# Builds "$DIR/sqlite-utils" for one real-world trial run: sqlite-utils at a pinned tag on branch main,
# with a ready .venv and a CLAUDE.md that names the dev commands. Called from each feature's Setup.
# Needs git, uv and network on the first run. The clone is cached in $REALWORLD_CACHE and copied per run.
set -euo pipefail
: "${DIR:?DIR must be the sandbox folder (eval_run.py sets it)}"
TAG=4.4
URL=https://github.com/simonw/sqlite-utils
CACHE="${REALWORLD_CACHE:-$HOME/.cache/clear-coding-realworld}"
UPSTREAM="$CACHE/sqlite-utils-$TAG"

if [ ! -d "$UPSTREAM/.git" ]; then
  # Runs start in parallel: clone into a private folder, then rename it into place; the first rename wins.
  mkdir -p "$CACHE"
  tmp=$(mktemp -d "$CACHE/.clone.XXXXXX")
  git -c advice.detachedHead=false clone -q --branch "$TAG" "$URL" "$tmp/repo"
  git -C "$tmp/repo" switch -q -c main
  mv -T "$tmp/repo" "$UPSTREAM" 2>/dev/null || true
  rm -rf "$tmp"
fi

git clone -q "$UPSTREAM" "$DIR/sqlite-utils"
cd "$DIR/sqlite-utils"
git remote remove origin
git config user.name dev && git config user.email dev@example.com
uv venv -q .venv && uv pip install -q -p .venv/bin/python -e . pytest hypothesis cogapp
cat > CLAUDE.md <<'X'
# Development
- The Python environment in `.venv/` is already set up. Run the tests with `.venv/bin/python -m pytest -q` (about 5 seconds).
- Run the CLI with `.venv/bin/sqlite-utils`.
X
git add CLAUDE.md && git commit -qm "Add CLAUDE.md with dev commands"
