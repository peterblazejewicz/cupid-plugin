---
type: regex
target: { source: file, path: price.ts }
pattern: '\bclass\b|\binterface\b|\benum\b|Strategy|Factory'
match: not_contains
---
