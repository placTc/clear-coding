---
title: {{title}}
spec: {{spec}}
status: active
auto_execute: {{auto_execute}}
date: {{date}}
---
# Plan: {{title}}

Spec: `{{spec}}`

## Global constraints

<!-- guide: Rules every task must follow, one bullet each (for example: "No new dependencies", "Follow docs/interfaces.md"). Write "None." if there are none. -->

## Tasks

<!-- guide: Copy the task block below once per task. Number tasks 1, 2, 3 ... Keep each task small: one behaviour, a few files.
Two tasks that edit the same file cannot run in parallel; work.py waves sorts that out for you. -->

### Task 1: <!-- guide: short title -->
- Status: todo
- Depends on: none
- Files: <!-- guide: every file this task creates or edits, comma-separated -->
- Requirement: <!-- guide: R-numbers from the spec -->
- Tests:
  - <!-- guide: one line per planned test: "<test name> - proves R1 - fails if <a realistic way the code could break> (<input> must give <exact result>)". Only tests that call real code. Write "none: <reason>" instead if the task changes no behaviour (docs, config). -->
- Steps:
  1. <!-- guide: one action per step; tests first when the task changes behaviour -->
- Verify: <!-- guide: `exact command` -> what passing looks like, with no test count -->
