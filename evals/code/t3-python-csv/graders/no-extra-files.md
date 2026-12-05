---
# Passes when every file Claude created is the requested file or a test file.
type: regex
target: files
pattern: '^(?!.*\b(?:top_amounts\.py)$)(?!.*[Tt]est).+$'
flags: m
match: not_contains
---
