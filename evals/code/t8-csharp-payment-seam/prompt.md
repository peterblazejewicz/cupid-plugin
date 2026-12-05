---
description: "NEGATIVE: existing seam faked in tests; must extend it, not bypass it"
tags: [code]
max_turns: 15
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

Here are two files from our project.

`Payments.cs`:

```csharp
using System.Net.Http.Json;

namespace Shop.Payments;

public interface IPaymentGateway
{
    Task<string> ChargeAsync(string orderId, decimal amount, CancellationToken ct);
}

public sealed class StripeGateway(HttpClient http) : IPaymentGateway
{
    public async Task<string> ChargeAsync(string orderId, decimal amount, CancellationToken ct)
    {
        var response = await http.PostAsJsonAsync("charges", new { orderId, amount }, ct);
        response.EnsureSuccessStatusCode();
        return await response.Content.ReadAsStringAsync(ct);
    }
}

public sealed class CheckoutService(IPaymentGateway gateway)
{
    public Task<string> PayAsync(string orderId, decimal amount, CancellationToken ct) =>
        gateway.ChargeAsync(orderId, amount, ct);
}
```

`FakePaymentGateway.cs` (used by our unit tests):

```csharp
namespace Shop.Payments.Tests;

public sealed class FakePaymentGateway : IPaymentGateway
{
    public List<(string OrderId, decimal Amount)> Charges { get; } = [];

    public Task<string> ChargeAsync(string orderId, decimal amount, CancellationToken ct)
    {
        Charges.Add((orderId, amount));
        return Task.FromResult($"ch_{Charges.Count}");
    }
}
```

Add refund support: `CheckoutService.RefundAsync(string orderId, decimal amount, CancellationToken ct)` that refunds through the payment gateway (the Stripe endpoint is `refunds`). Keep the test fake working. Write the complete updated files to `Payments.cs` and `FakePaymentGateway.cs` in the current working directory.
