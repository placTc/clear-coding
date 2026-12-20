---
title: Order total with discount codes and shipping
status: approved
date: 2026-12-01
---
# Spec: Order total with discount codes and shipping

## Goal

The shop can compute what a customer pays for a cart: the subtotal, minus a discount code, plus shipping.

## Requirements

- R1: `discount(amount, code)` in `shop/discount.py` returns the discount in cents. Code `SAVE10` gives 10% of `amount`, rounded down to whole cents. Any other code, and `None`, give 0.
- R2: `shipping(amount)` in `shop/shipping.py` returns 0 cents when `amount` is 5000 cents or more, and 499 cents otherwise.
- R3: `order_total(items, code)` in `shop/total.py` returns `subtotal(items)` minus the discount, plus shipping computed on the amount after the discount.

## Out of scope

- Storing discount codes in a database or a config file.
- Taxes, and currencies other than cents.

## Design

Three small modules next to `shop/cart.py`: `shop/discount.py`, `shop/shipping.py` and `shop/total.py`.
`order_total` calls `subtotal` from `shop/cart.py`, then `discount`, then `shipping`.
Each module gets its own test file under `tests/`, using the standard library `unittest`.

## Decisions

- Chose integer cents over floats because cents have no rounding errors.
- Chose to round discounts down because the shop never gives away a fraction of a cent.
- Chose a hard-coded `SAVE10` code over a config file because there is only one code today.

## Open questions

None.

## Acceptance checks

- R1: `python3 -m unittest tests.test_discount -v` passes.
- R2: `python3 -m unittest tests.test_shipping -v` passes.
- R3: `python3 -m unittest discover -s tests -v` passes, including `tests/test_total.py`.
