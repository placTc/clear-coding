---
title: Slugify titles
status: approved
date: 2026-12-01
---
# Spec: Slugify titles

## Goal

Turn a post title into a URL slug, and make the slug unique among slugs already in use.

## Requirements

- R1: `slugify(title)` returns the title in lower case, with each run of characters other than a-z and 0-9 replaced by one "-", and no "-" at the start or end. "Hello, World!" gives "hello-world".
- R2: `unique_slug(title, taken)` returns `slugify(title)` when that slug is not in `taken`. Otherwise it adds "-2", "-3", ... and returns the first slug that is not in `taken`.

## Out of scope

- Letters outside a-z (for example "é") are dropped, not transliterated.

## Design

A new module `textkit/slug.py` with the two functions, using the standard library `re`. Tests go in `tests/test_slug.py` (unittest).

## Decisions

- Chose `re` from the standard library over a third-party slug package because the rules are small.

## Open questions

None.

## Acceptance checks

- R1: `python3 -m unittest tests.test_slug -v` passes.
- R2: `python3 -m unittest tests.test_slug -v` passes.
