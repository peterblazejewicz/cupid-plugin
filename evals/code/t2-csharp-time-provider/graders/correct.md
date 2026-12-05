---
type: llm
focus: { source: file, path: OrderService.cs }
---

PASS if `IsExpired` uses the injected `TimeProvider` (not `DateTime.Now` or a new clock abstraction) and returns true only when the order is older than 30 days, and `Create` is unchanged.
FAIL otherwise.
