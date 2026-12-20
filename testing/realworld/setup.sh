set -euo pipefail
git clone -q "/tmp/session/scratchpad/realworld/upstream" "$DIR/sqlite-utils"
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
