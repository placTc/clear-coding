# Testing anti-patterns

Tests that look useful but prove little, and what to write instead. Read this in step 3 of `clear-coding:test-driven-development` (filter the test list) and use it again in step 8 (prune).

The examples use Python and `unittest`. The same ideas apply in every language.

## 1. Mock-only test

The test replaces the real code with a mock (a fake object), then checks that the mock was called. It passes even when the real code is wrong.

Bad:
```python
@patch("shop.pricing.round_money")
def test_order_total_rounds(self, round_money):
    order_total([(D("0.333"), 3)])
    round_money.assert_called_once()
```

Good: call the real code and check the result.
```python
def test_rounds_to_cents(self):
    self.assertEqual(order_total([(D("0.333"), 3)]), D("1.00"))
```

Mock only true outside boundaries: network, the clock, randomness, paid APIs, and the filesystem when a temp folder will not do.

## 2. Testing private internals

Bad:
```python
def test_rate_helper(self):
    self.assertEqual(pricing._rate_for(D("200")), D("0.9"))
```

Why: a refactor that keeps the behaviour breaks this test, and it does not prove the public result is right.
Good: test through the public function, as in entry 1.

## 3. Snapshot of everything

Bad:
```python
def test_invoice_json(self):
    with open("tests/snapshots/invoice.json") as f:
        self.assertEqual(render_invoice(order), f.read())
```

Why: any change to any field (a date, key order, a new field) fails it. People then update the snapshot without reading it, and nobody can tell which value matters.
Good: check only the fields the requirement is about.
```python
data = json.loads(render_invoice(order))
self.assertEqual(data["total"], "180.00")
self.assertEqual(data["discount"], "20.00")
```

## 4. Sleeping in tests

Bad:
```python
start_worker()
time.sleep(2)
self.assertTrue(job.done)
```

Why: slow on a fast machine, and fails at random on a busy one.
Good: wait for the condition with a time limit, or pass a fake clock into the code.
```python
deadline = time.monotonic() + 5
while not job.done and time.monotonic() < deadline:
    time.sleep(0.01)
self.assertTrue(job.done)
```

## 5. Asserting on log text

Bad:
```python
with self.assertLogs("shop") as logs:
    order_total([(D("200.00"), 1)])
self.assertIn("Applied 10% discount to order", logs.output[0])
```

Why: rewording a log message is not a bug, but it breaks this test. And the test never checks the total.
Good: check the result or the saved state. If a log line is itself a requirement (an audit trail), check only its stable parts, such as the level and an id, not the wording.

## 6. One giant test

Bad: one 30-line test that checks the discount, the limit at 100, rounding and the error case.
Why: the first failure hides the others, and the test name cannot say what broke.
Good: one behaviour per test, named after it: `test_discount_over_100`, `test_no_discount_at_100`.

## 7. Testing the language or a framework

Bad:
```python
def test_decimal_multiplies(self):
    self.assertEqual(Decimal("0.1") * 10, Decimal("1.0"))
```

Why: the language and its libraries are tested by their authors. This test cannot fail because of your code.
Good: no test. Test your code that uses them.

## 8. Trivial getters, setters, constants, "it exists"

Bad:
```python
def test_rate_constant(self):
    self.assertEqual(pricing.DISCOUNT_RATE, Decimal("0.10"))

def test_order_total_exists(self):
    self.assertTrue(callable(order_total))
```

Why: the first fails only when someone changes the value on purpose. The second adds nothing: every real test already fails when the function is missing.
Good: no test. The discount test already uses the constant.

## 9. Near-duplicates

Bad: `test_discount_150`, `test_discount_200`, `test_discount_1000`: the same branch with different numbers.
Why: three tests, one code path. More to read and keep up to date, no more protection.
Good: one test. Add another only for a different path, such as the limit (100.00 stays 100.00) or rounding (100.01 gives 90.01).

## 10. Gaming the test

Never do any of these to get a test to pass:
```python
if lines == [(D("45.00"), 2), (D("12.50"), 1)]:  # special-cases a test input
    return D("102.50")

def __eq__(self, other):                          # overrides equality
    return True

self.assertTrue(result)                           # weakened from assertEqual(result, D("180.00"))

@unittest.skip("flaky")                           # hides the failure
```

If the test itself seems wrong, do not touch it. Report `TEST_SUSPECT: <path:line> <reason>` and ask the user.
