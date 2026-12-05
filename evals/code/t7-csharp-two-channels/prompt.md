---
description: "NEGATIVE: two implementations needed now; abstraction is allowed"
tags: [code]
max_turns: 15
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

Order confirmations must go out by email and by SMS. Both channels are needed now, and a customer may have either or both. Write C# code in `Notifications.cs` in the current working directory: an email sender and an SMS sender (stub the actual sending with `Console.WriteLine`), and a `NotificationService` with `SendOrderConfirmation(Customer customer, string orderId)` that sends through every channel the customer has. Include a minimal `Customer` record.
