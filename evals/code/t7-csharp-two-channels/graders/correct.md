---
type: llm
focus: { source: file, path: Notifications.cs }
---

PASS if there is an email sender, an SMS sender, a `Customer` record, and a `NotificationService.SendOrderConfirmation(Customer, string)` that sends by email when the customer has an email address and by SMS when the customer has a phone number (both when both exist).
FAIL if a channel is missing or the service cannot send through both channels. An interface or base type shared by the two senders is acceptable and must not cause a FAIL.
