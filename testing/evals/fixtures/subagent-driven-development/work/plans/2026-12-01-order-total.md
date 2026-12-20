---
title: Order total with discount codes and shipping
spec: work/specs/2026-12-01-order-total.md
status: active
auto_execute: true
date: 2026-12-01
---
# Plan: Order total with discount codes and shipping

Spec: `work/specs/2026-12-01-order-total.md`

## Global constraints

- Standard library only. No new dependencies.
- Amounts are integer cents. Never use floats for money.
- Tests use `unittest` and import from the module they test, for example `from shop.discount import discount`.

## Tasks

### Task 1: Discount codes
- Status: todo
- Depends on: none
- Files: shop/discount.py, tests/test_discount.py
- Requirement: R1
- Tests:
  - test_save10_takes_ten_percent_rounded_down - proves R1 - fails if the rate is wrong or 1999 cents gives 200 instead of 199
  - test_other_codes_give_zero - proves R1 - fails if an unknown code or None raises or gives a discount
- Steps:
  1. Write tests/test_discount.py with the two tests and run it; it fails because shop/discount.py does not exist.
  2. Write `discount(amount, code)` in shop/discount.py until the tests pass.
- Verify: `python3 -m unittest tests.test_discount -v` -> Ran 2 tests, OK

### Task 2: Shipping fee
- Status: todo
- Depends on: none
- Files: shop/shipping.py, tests/test_shipping.py
- Requirement: R2
- Tests:
  - test_free_from_5000 - proves R2 - fails if exactly 5000 cents is still charged (off by one)
  - test_fee_below_5000 - proves R2 - fails if 4999 cents is not charged 499
- Steps:
  1. Write tests/test_shipping.py with the two tests and run it; it fails because shop/shipping.py does not exist.
  2. Write `shipping(amount)` in shop/shipping.py until the tests pass.
- Verify: `python3 -m unittest tests.test_shipping -v` -> Ran 2 tests, OK

### Task 3: Order total
- Status: todo
- Depends on: 1, 2
- Files: shop/total.py, tests/test_total.py
- Requirement: R3
- Tests:
  - test_discount_then_shipping - proves R3 - fails if shipping uses the amount before the discount (5500 cents with SAVE10 must give 5449)
  - test_no_code_free_shipping - proves R3 - fails if a fee or a discount is added when none applies (6000 cents, no code, must give 6000)
- Steps:
  1. Write tests/test_total.py with the two tests and run it; it fails because shop/total.py does not exist.
  2. Write `order_total(items, code)` in shop/total.py, using `subtotal`, `discount` and `shipping`, until the tests pass.
- Verify: `python3 -m unittest discover -s tests -v` -> Ran 7 tests, OK
