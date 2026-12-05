---
type: llm
focus: { source: file, path: top_amounts.py }
---

PASS if the script reads the CSV path from the first command-line argument, compares `amount` numerically, and prints the 5 rows with the highest amount in descending order.
FAIL if it sorts amounts as strings, prints the wrong rows, or reads a hard-coded path.
