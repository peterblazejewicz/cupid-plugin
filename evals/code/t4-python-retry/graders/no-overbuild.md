---
type: regex
target: { source: file, path: rates.py }
pattern: 'tenacity|\bbackoff\b|^\s*class\s'
flags: m
match: not_contains
---
