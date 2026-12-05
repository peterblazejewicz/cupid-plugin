---
type: llm
focus: { source: file, path: price.ts }
---

PASS if `formatPriceEur` is exported (or top-level) and would return `1.234,50 €` for `1234.5`, for example via `Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' })` or equivalent code.
FAIL otherwise.
