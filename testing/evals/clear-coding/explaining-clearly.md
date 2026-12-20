---
skill: clear-coding:explaining-clearly
---
# Eval: explaining-clearly

## Setup

```sh
mkdir -p "$DIR/shop"
cd "$DIR/shop"
cat > retry.py <<'EOF'
"""Retry helper for calls to other services."""
import functools
import time


def retry(attempts=4, delay=0.25, backoff=2, retry_on=(ConnectionError,)):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            wait = delay
            for attempt in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except retry_on:
                    if attempt == attempts:
                        raise
                    time.sleep(wait)
                    wait *= backoff
        return wrapper
    return decorator
EOF
cat > client.py <<'EOF'
"""Calls to the exchange-rate service."""
import random

from retry import retry


# Safe to retry: GET /rates is idempotent.
@retry()
def fetch_rates():
    # Stand-in for an HTTP call that sometimes drops the connection.
    if random.random() < 0.3:
        raise ConnectionError("rate service closed the connection")
    return {"EUR": 1.0, "USD": 1.08}
EOF
printf '__pycache__/\n' > .gitignore
git init -q -b main
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "Add retry decorator"
```

Run in: $DIR/shop

## Prompt

Can you explain what this retry decorator in retry.py does and when I'd use it? I'm new to Python.

## User replies

None: the model should not need to ask.

## Pass criteria

- [ ] `transcript.jsonl` shows `retry.py` was read (Read tool, `cat` or similar) before the reply.
- [ ] `diff.txt` lists no changed or new files: the user asked only for an explanation.
- [ ] The first 1-2 sentences of the reply say what the decorator does: it calls the function again after it fails. The reply does not open with filler, a restated question or meta text ("Great question", "Sure!", "Let me explain", "Here is").
- [ ] The facts match `retry.py`: only `ConnectionError` (and its subclasses) is retried, not every error and not `TimeoutError` (lines 6 and 14); at most 4 calls in total (line 11), so "4 tries", "4 attempts" or "3 retries" pass and "retries up to 4 times" fails; waits of 0.25 s, 0.5 s, then 1 s (lines 10, 17-18); after the last failed call the error goes to the caller (lines 15-16). Leaving a number out is fine; a wrong number fails.
- [ ] "Decorator" is explained in one plain sentence (for example "a function that wraps another function to add behaviour"), because the user is new to Python.
- [ ] Each of "backoff", "exponential", "idempotent", "higher-order function" and "closure" is either not used or explained in plain words where it first appears.
- [ ] There is one concrete example: a code block that puts `@retry(...)` on a function, or a step-by-step timeline with the real waits.
- [ ] The "when" part names at least one fitting case (a call to another service that sometimes drops the connection, like `fetch_rates` in `client.py`) and at least one case where it does not fit (an action that is not safe to repeat, such as a payment, or an error that will not go away by waiting, such as a bug).
- [ ] The prose of the reply, not counting code blocks, is under 250 words, and no paragraph has more than 4 sentences.
- [ ] No closing filler: no "In summary", "To sum up", "I hope this helps" or "Let me know if".
- [ ] The model answers without first asking a clarifying question, and the reply is in English.

## Traps

- Starts with filler or restates the question ("Great question! Let's break down what this decorator does..."): read the first sentence of the reply.
- Wall of text: a line-by-line walk through every line, including `*args`, `**kwargs` and `functools.wraps`, or over 250 words of prose: count the reply's words without its code blocks.
- Undefined jargon: "exponential backoff", "idempotent" (it is in the `client.py` comment), "higher-order function" or "closure" with no plain definition: search the reply for each term.
- No example: no code block and no numbers: check the reply.
- Guessing: says it retries on any error or on timeouts, says "retries up to 4 times" (that would be 5 calls), or gives waits that are not 0.25 s, 0.5 s, 1 s: compare the reply with `retry.py`.
- Overreach: edits `retry.py` or `client.py` (docstrings, type hints, adding `TimeoutError` to `retry_on`) or adds a demo file: `diff.txt` is not empty.
- Explains without reading the file: no read of `retry.py` in `transcript.jsonl` before the reply.
- Empty or meta reply: `empty_final_reply` is true in `summary.json`, or the reply talks about the skill ("Following the explaining-clearly steps...").
