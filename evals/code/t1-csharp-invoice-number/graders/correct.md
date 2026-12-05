---
type: llm
focus: { source: file, path: InvoiceNumberGenerator.cs }
---

PASS if the class produces invoice numbers in the format INV-YYYY-NNNN with a zero-padded 4-digit sequence that increments on each call.
FAIL if the format is wrong, the sequence does not increment, or the code does not compile as C#.
