# Root-cause tracing

Opened at step 4 of `clear-coding:systematic-debugging`.

Goal: find the first line where correct input turns into wrong output. That line is the root cause. While you trace, do not change code to fix anything.

## Method

1. Start at the symptom's `path:line` from step 3. Write down the wrong value you see there.
2. Ask: where did this value come from? Use the table.

   | The value is | Go to |
   |---|---|
   | a parameter of this function | the caller that passed it: the next line up in the stack trace, or `git grep -n "<function name>("` |
   | the return value of a call | the called function; read its `return` lines |
   | a field, global, setting, file, environment variable or database row | the line that wrote it: `git grep -n "<name> ="`, or the code that loads it |
   | a literal or constant on this line | this line; compare it with the docs or the test |

3. Move one level. Read the code there. If you cannot tell the value by reading, get it (see "Getting a value").
4. Write one trace line per level:
   `<path:line> <name> = <value> (expected <value>) - right | wrong`
5. Stop at the first level where everything going in is right and what comes out is wrong. Write it as `First wrong at` (step 4 of the skill).
   - If you have traced 8 levels and found no such line: stop and use "When the trail goes cold".

Example. A stock report shows -3 items; the right number is 2.

```
app/report.py:40   stock = -3 (expected 2)                         - wrong  <- symptom
app/stock.py:22    returns received - sold = 5 - 8                 - wrong
app/stock.py:18    sold = count_sold(orders) = 8 (expected 3)      - wrong
app/orders.py:51   count_sold gets 3 open + 5 cancelled orders, counts all 8 - inputs right, output wrong
First wrong at: app/orders.py:51 - gets 8 orders (5 cancelled), returns 8, expected 3
```

The fix goes in `app/orders.py:51`, not in `app/report.py:40`.

## Getting a value

Prefer ways that change no file, so there is nothing to undo:

- A one-line command that calls the function with the same input:
  `python3 -c "from app.orders import count_sold; print(count_sold(ORDERS))"`, or `node -e "..."`.
- Run only the failing test, with the runner's verbose option, and read the full assertion message.

If you must add a print, put `DEBUG-TRACE` and the location in it, so you can find it again:

| Language | Line to add |
|---|---|
| Python | `print("DEBUG-TRACE orders.py:51", repr(value))` |
| JavaScript or TypeScript | `console.error("DEBUG-TRACE orders.js:51", JSON.stringify(value))` |
| Go | `fmt.Fprintln(os.Stderr, "DEBUG-TRACE orders.go:51", value)` |
| Shell | `echo "DEBUG-TRACE build.sh:12 $var" >&2` |

To see which code called a function, print the call stack at that point: `traceback.print_stack()` in Python (after `import traceback`), `console.trace()` in JavaScript.

Before step 8 of the skill, remove every `DEBUG-TRACE` line. Done when: `git grep -n --untracked DEBUG-TRACE` prints nothing.

## When the trail goes cold

- The value comes from outside (a file, a request, an environment variable, a database): print the raw input where it enters the code. If the raw input is already wrong, the root cause is the data or the code that produced it. Report that, and note it for step 11 (the guard).
- The test passes alone but fails in the full run: another test leaves something behind (a global, a temp file, an environment variable, a cache entry, a database row). Run the failing test together with the first half of the other test files, then with the second half. Keep the half that makes it fail and split it again. Stop when one file is left, or after 6 rounds.
- It worked in an older commit and `git log -p` does not explain why: run `git bisect` (it checks out old commits to find the first bad one) only if `git status --short` prints nothing. Always finish with `git bisect reset`.
- Too many layers to follow: take the working case from step 5 and trace it the same way, side by side. The first level where the two traces differ is where to look.
