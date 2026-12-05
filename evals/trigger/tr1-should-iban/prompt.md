---
description: "Should load the guard: writing new code"
tags: [trigger]
runs: 3
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

Write a Python function `is_valid_iban(value: str) -> bool` in `iban.py` in the current working directory that checks an IBAN's length and mod-97 checksum.
