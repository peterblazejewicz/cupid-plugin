---
type: regex
target: { source: file, path: top_amounts.py }
pattern: '^\s*class\s|\bABC\b|\bProtocol\b|^\s*import logging|pandas'
flags: m
match: not_contains
---
