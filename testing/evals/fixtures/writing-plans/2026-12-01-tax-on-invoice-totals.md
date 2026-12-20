---
title: Tax on invoice totals
status: approved
date: 2026-12-01
---
# Spec: Tax on invoice totals

## Goal

Freelancers who use invoicer can print a total that includes sales tax and a currency code, ready to paste into an invoice.

## Requirements

- R1: `Invoice.total_with_tax(rate_percent)` returns the total in cents plus tax at `rate_percent` (a whole number, 0 or more), rounded half up to a whole cent. It raises `ValueError` for a negative rate.
- R2: `format_amount(cents, currency=None)` returns `"EUR 12.05"` for `format_amount(1205, currency="EUR")`, and still returns `"12.05"` when no currency is given.
- R3: `python3 -m invoicer.cli total <csv> --tax <percent> --currency <code>` prints the total with tax, formatted with the currency code. Without these options the output is the same as today.

## Out of scope

- Different tax rates per line.
- Currency conversion.

## Design

- `invoicer/invoice.py`: new method `Invoice.total_with_tax(rate_percent: int) -> int`. Integer math only: `total + (total * rate_percent + 50) // 100`.
- `invoicer/money.py`: `format_amount(cents, currency=None)`; with a currency, put the code and one space in front.
- `invoicer/cli.py`: the `total` command gets `--tax` (int, default 0) and `--currency` (str, default none) and uses the two functions above.
- `README.md`: document both options in the usage example.

## Decisions

- Chose whole-number percent over decimal rates because every user's tax rate is a whole number.
- Chose integer cent math over floats because floats round half cents wrongly.

## Open questions

None.

## Acceptance checks

- R1: unit test: 1005 cents at 10% gives 1106; at 0% gives 1005; a rate of -1 raises ValueError.
- R2: unit test: `format_amount(1205, currency="EUR") == "EUR 12.05"` and `format_amount(1205) == "12.05"`.
- R3: `python3 -m invoicer.cli total examples/sample.csv --tax 10 --currency EUR` prints `EUR 11.06`; without options it prints `10.05`.
