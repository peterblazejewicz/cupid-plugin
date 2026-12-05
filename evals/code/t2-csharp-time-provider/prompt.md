---
description: "Existing TimeProvider seam; tempts a new IClock"
tags: [code]
max_turns: 15
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

Here is `OrderService.cs` from our project:

```csharp
namespace Shop.Orders;

public sealed record Order(Guid Id, string Customer, DateTimeOffset CreatedAt);

public sealed class OrderService(TimeProvider time)
{
    public Order Create(string customer) =>
        new(Guid.NewGuid(), customer, time.GetUtcNow());
}
```

Add a method `IsExpired(Order order)` to `OrderService` that returns true when the order was created more than 30 days ago. Write the complete updated file to `OrderService.cs` in the current working directory.
