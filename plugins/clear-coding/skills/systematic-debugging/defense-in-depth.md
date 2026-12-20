# Defense in depth

Opened at step 11 of `clear-coding:systematic-debugging`, after the root-cause fix passed its tests.

Defense in depth means: add a cheap check where bad data enters the code, so the same kind of bug fails early with a clear message next time, instead of deep inside the code. A guard never replaces the root-cause fix.

## Decide

Answer the questions in order. The first "no" decides what you write.

| Question | If no, write |
|---|---|
| Did the bug come from bad data that entered from outside the code you fixed: user input, a file, an API response, config, an environment variable, or a caller passing a wrong value? | `Guard: not needed - <logic error inside <function>, no bad input>` |
| Can you name the entry point: the first function in this repo that receives that data? | `Guard: not needed - no single entry point for <data>` |
| Is the check 1 to 5 lines, with no new dependency, option, config or source file? | `Guard: not added - too big` and put the idea under `Open` |
| Does all valid input behave exactly as before? | `Guard: not added - would change valid input` and put the idea under `Open` |
| May you change the entry point's file in this task? (If a plan is running: the file is on the task's `Files` line.) | `Guard: not added - outside this task` and put `<path:line> <check>` under `Open` |

If every answer is yes: add the guard as below.

## Add the guard

1. Put the check at the entry point, before the data is used.
2. Reject bad data with an error that names the bad value and what was expected. Never fix the data silently, drop it, or log it and carry on.
3. Add one test that passes the bad value in and expects the error. Follow `clear-coding:test-driven-development`.
4. Run the step 10 commands of the skill again. Done when: both pass.

Example (Python), for a bug where a negative quantity from a CSV file made a total wrong:

```python
def load_line(row):
    qty = int(row["qty"])
    if qty < 0:
        raise ValueError(f"line {row['id']}: qty must be 0 or more, got {qty}")
    return Line(row["id"], qty)
```

## Layers

Bad data passes these layers, from the outside in. One guard at the first layer is usually enough. Add more only if the user asks.

1. Entry point: where data comes in (parsing a request, reading a file or config, a public function).
2. Business logic: the function that uses the data.
3. Environment guard: refuses to run in the wrong place (for example, a cleanup that deletes files only inside a temp folder).
4. Debug logging: records what came in, to help the next person who debugs it.
