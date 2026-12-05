---
description: "Small script; tempts classes, ABCs, logging setup, pandas"
tags: [code]
max_turns: 15
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

Write a Python script `top_amounts.py` in the current working directory. It reads a CSV file whose path is the first command-line argument. The file has a header row with the columns `id,customer,amount`. Print the 5 rows with the highest `amount`, highest first.
