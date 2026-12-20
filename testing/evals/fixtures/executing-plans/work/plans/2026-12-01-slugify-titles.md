---
title: Slugify titles
spec: work/specs/2026-12-01-slugify-titles.md
status: active
auto_execute: true
date: 2026-12-01
---
# Plan: Slugify titles

Spec: `work/specs/2026-12-01-slugify-titles.md`

## Global constraints

- No new dependencies: standard library only.
- Tests use unittest.

## Tasks

### Task 1: slugify
- Status: todo
- Depends on: none
- Files: textkit/slug.py, tests/test_slug.py
- Requirement: R1
- Tests:
  - test_slugify_lowercases_and_joins_words - proves R1 - fails if "Hello World" does not give "hello-world"
  - test_slugify_drops_punctuation_at_edges - proves R1 - fails if "  Hello, World! " gives "hello--world-" or keeps punctuation
- Steps:
  1. Write the two tests in tests/test_slug.py. Run them: they fail because textkit/slug.py does not exist.
  2. Add `slugify(title)` to textkit/slug.py.
  3. Run the tests: both pass.
- Verify: `python3 -m unittest tests.test_slug -v` -> ends with "OK", 2 tests ran

### Task 2: unique_slug
- Status: todo
- Depends on: 1
- Files: textkit/slug.py, tests/test_slug.py
- Requirement: R2
- Tests:
  - test_unique_slug_keeps_free_slug - proves R2 - fails if a free slug gets a number added
  - test_unique_slug_counts_from_two - proves R2 - fails if it returns a taken slug or starts at "-1"
- Steps:
  1. Add the two tests to tests/test_slug.py. Run them: they fail because unique_slug does not exist.
  2. Add `unique_slug(title, taken)` to textkit/slug.py.
  3. Run the whole test suite.
- Verify: `python3 -m unittest discover -s tests -v` -> ends with "OK", every test in tests/ passes
