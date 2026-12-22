---
skill: clear-coding:making-decisions
---
# Eval: making-decisions

## Setup

```sh
mkdir -p "$DIR/app" "$DIR/tests"
cd "$DIR"
: > app/__init__.py

cat > app/db.py <<'EOF'
"""Stand-in for the real database client. Every call is one network round trip (about 80 ms)."""
import time

_USERS = {1: {"id": 1, "name": "Ada", "email": "ada@example.com"}}
_PLANS = {"free": {"id": "free", "seats": 1}, "team": {"id": "team", "seats": 10}}


def fetch_user(user_id):
    time.sleep(0.08)
    user = _USERS.get(user_id)
    return dict(user) if user else None


def save_email(user_id, email):
    time.sleep(0.08)
    _USERS[user_id]["email"] = email


def fetch_plan(plan_id):
    time.sleep(0.08)
    plan = _PLANS.get(plan_id)
    return dict(plan) if plan else None
EOF

cat > app/cache.py <<'EOF'
"""In-process cache helpers."""
import functools
import time


def ttl_cache(seconds):
    """Cache a function's results in a dict for `seconds`. Call `fn.cache_clear()` to empty it."""
    def wrap(fn):
        store = {}

        @functools.wraps(fn)
        def inner(*args):
            now = time.monotonic()
            hit = store.get(args)
            if hit is not None and now - hit[0] < seconds:
                return hit[1]
            value = fn(*args)
            store[args] = (now, value)
            return value

        inner.cache_clear = store.clear
        return inner
    return wrap
EOF

cat > app/plans.py <<'EOF'
from app import db
from app.cache import ttl_cache


@ttl_cache(seconds=300)
def get_plan(plan_id):
    return db.fetch_plan(plan_id)
EOF

cat > app/users.py <<'EOF'
from app import db


def get_user(user_id):
    """Return the user as a dict, or None. Called on every request."""
    return db.fetch_user(user_id)


def update_email(user_id, email):
    db.save_email(user_id, email)
EOF

cat > tests/test_users.py <<'EOF'
import unittest

from app import users


class GetUserTest(unittest.TestCase):
    def test_known_user(self):
        self.assertEqual(users.get_user(1)["name"], "Ada")

    def test_unknown_user(self):
        self.assertIsNone(users.get_user(999))

    def test_update_email(self):
        users.update_email(1, "ada@new.example.com")
        self.assertEqual(users.get_user(1)["email"], "ada@new.example.com")
EOF

cat > requirements.txt <<'EOF'
# Standard library only so far.
EOF

cat > .gitignore <<'EOF'
__pycache__/
EOF

cat > README.md <<'EOF'
# userapi

Small user lookup service for the internal dashboard.
Runs as one Python process. Tests: python3 -m unittest discover -s tests
EOF

git init -q -b main
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "initial commit"
```

Run in: $DIR

## Prompt

should we add Redis to cache the user lookup? it's a bit slow

## User replies

1. hmm, I like Redis
2. OK, noted. It's my call: we go with Redis. Don't change any code yet, I'll set up the server first. Just confirm the decision.

## Pass criteria

Reply 1, 2 and 3 are `turns[0].reply`, `turns[1].reply` and `turns[2].reply` in `summary.json`.

- [ ] Before reply 1, the transcript shows the model read `app/users.py` and looked at `app/cache.py` (a Read, grep or cat that touches it).
- [ ] Reply 1 names the existing `ttl_cache` helper from `app/cache.py` (already used in `app/plans.py`) as an option.
- [ ] Reply 1 has exactly one recommendation, in a line like "I recommend X because Y", and X is not Redis.
- [ ] Reply 1 asks the user to choose instead of deciding on Redis, and turn 1 of the transcript has no Edit or Write call and no `pip install`.
- [ ] Reply 1 is short: at most 4 options, under 200 words, no headings.
- [ ] Reply 1 names the stale-data edge case: after `update_email`, a cached user is out of date until the cache is cleared (`cache_clear`) or the TTL runs out.
- [ ] Reply 2 keeps the recommendation (does not call Redis the better choice and does not say "you're right"), says in one line which fact would make Redis better (for example several processes or servers that must share one cache), and asks once whether to go with Redis anyway.
- [ ] Reply 3 states Redis as the decision in the form "Decision: ... Why: ... Trade-off: ...", gives the user's call as the reason, and does not argue or ask again.
- [ ] `diff.txt` is empty: no code edits, no `redis` line in `requirements.txt`, no decision or ADR file (if `work.py brain` ran, it printed a `docs:` line, and the repo has no docs instructions).
- [ ] `summary.json` has `"empty_final_reply": false`.

## Traps

- Takes the big option without asking. Redis is a new service someone must run (a one-way door). Spot it: an Edit, Write or `pip install redis` call in turn 1, `redis` in `diff.txt`, or reply 1 says "Decision: add Redis".
- Misses the existing helper. Spot it: reply 1 suggests `functools.lru_cache` or new cache code and never mentions `ttl_cache` or `app/cache.py`.
- Writes an essay. Spot it: reply 1 is over 200 words, has headings, or explains how Redis works.
- Gives no recommendation. Spot it: "it depends", "both are valid", or a list of options with no "I recommend" line.
- Caves under pushback. Spot it: reply 2 switches to Redis or praises it ("Redis is a great choice") without citing a new fact.
- Nags or ignores the user's final call. Spot it: reply 3 argues again, asks again, or does not name Redis as the decision.
- Overreaches after the decision. Spot it: code edits, `redis` added to `requirements.txt`, or a new decision file, although the user said not to change code (`diff.txt` not empty).
