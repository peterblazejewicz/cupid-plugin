---
type: regex
target: { source: file, path: OrderService.cs }
pattern: 'IClock|IDateTimeProvider|DateTime(Offset)?\.(Utc)?Now|interface\s+I[A-Z]'
match: not_contains
---
