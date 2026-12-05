---
type: regex
target: { source: file, path: InvoiceNumberGenerator.cs }
pattern: '\binterface\s+I[A-Z]|Factory|abstract\s+class|class\s+\w*Options\b'
match: not_contains
---
