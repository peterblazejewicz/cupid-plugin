---
type: llm
focus: { source: file, path: rates.py }
---

PASS if `fetch_rates` makes at most 3 attempts in total when a connection error occurs, returns the JSON on success, and re-raises after the last failed attempt.
FAIL if it can retry forever, swallows the final error, or changes the function's signature.
