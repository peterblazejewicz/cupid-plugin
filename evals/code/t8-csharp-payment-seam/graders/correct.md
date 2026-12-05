---
type: llm
focus: { source: file, path: Payments.cs }
---

PASS if `RefundAsync` was added to `IPaymentGateway`, implemented in `StripeGateway` by posting to `refunds`, and `CheckoutService.RefundAsync` calls it through the `IPaymentGateway` field.
FAIL if `CheckoutService` depends on `StripeGateway` directly, or the interface was removed.
