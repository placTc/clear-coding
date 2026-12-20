---
title: Order pages
status: approved
date: 2026-12-10
---
# Spec: Order pages

## Goal

The back office shows the orders list in pages, so it does not load every order at once.

## Requirements

- R1: `page_count(total_items, per_page)` returns the smallest number of pages that holds all items. 0 items gives 0 pages.
- R2: `page_items(items, number, per_page)` returns the items on page `number`. Pages start at 1. The last page may hold fewer items.

## Out of scope

- Sorting and filtering orders.

## Design

A new module `shop/paging.py` with the two functions. Tests in `tests/test_paging.py` (unittest).

## Decisions

- Chose plain list slicing over a paging library because the lists are already in memory.

## Open questions

None.

## Acceptance checks

- R1: `python3 -m unittest tests.test_paging -v` passes.
- R2: `python3 -m unittest tests.test_paging -v` passes.
