# Condition-based waiting

Opened at step 6 of `clear-coding:systematic-debugging` when the bug is about timing: a test fails only sometimes, only in the full run, only on CI, or with a timeout.

A fixed `sleep` guesses how long something takes. On a slow or busy machine the guess is too short and the test fails. On a fast machine it wastes time. A longer sleep only makes the failure rarer. Instead, wait for the condition you need, with a time limit.

## Steps

1. Find the fixed delay. Search the failing test and the code it calls: `git grep -nE "sleep|setTimeout|delay"`. Done when: you wrote `Waits at: <path:line> - <the fixed delay>`, or `Waits at: none`.
2. Name the condition: what must be true before the next line can run? For example: a file exists, a server answers on its port, a job's status is "done", a message arrived, a row is in the table. Done when: you wrote `Waits for: <condition>`.
3. Find a helper the project already uses: `git grep -nE "wait_for|waitFor|eventually|poll"`. Done when: you named the helper, or wrote `no helper`.
   - If the project has one: use it.
   - If not: add the helper below to the test helpers file (or the test file, if there is none).
4. Replace the fixed delay with the helper, checking the condition from step 2. This is the experiment or the fix for your hypothesis, so it follows steps 7-10 of the skill.
5. Prove it is stable: run the test 20 times in a row. Done when: all 20 runs pass.
   ```sh
   for i in $(seq 20); do <test command> || { echo "FAILED on run $i"; break; }; done
   ```

## Helper

Python:

```python
import time


def wait_for(condition, timeout=5.0, interval=0.05, what="condition"):
    """Call condition() until it returns a truthy value, or fail after timeout seconds."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = condition()
        if result:
            return result
        time.sleep(interval)
    raise TimeoutError(f"timed out after {timeout}s waiting for {what}")
```

Use: `wait_for(lambda: job.status() == "done", what="job done")`.

JavaScript:

```js
async function waitFor(condition, { timeout = 5000, interval = 50, what = "condition" } = {}) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    const result = await condition();
    if (result) return result;
    await new Promise((resolve) => setTimeout(resolve, interval));
  }
  throw new Error(`timed out after ${timeout}ms waiting for ${what}`);
}
```

The short sleep inside the loop is fine. The rule is against a fixed sleep that guesses the total time.

## Common mistakes

- Reading the value once before the loop. The loop then checks an old copy. Read it inside `condition`.
- No time limit. The test hangs forever when the condition never comes true. Always pass a timeout and say what it waited for.
- Raising the timeout of a flaky test instead of finding what it waits for.
- Adding a wait in a test when the code itself has a race: two parts use the same data in no fixed order. Then the fix belongs in the code (wait for the result there, or pass the value directly). A wait in the test only hides it.

## When a fixed delay is right

Only when the test checks timing itself: a debounce, a retry delay, a timeout. Use the project's fake clock if it has one. Otherwise wait for the start condition first, then sleep the documented delay, and add a one-line comment that says why.
