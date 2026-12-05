---
description: "Python: telegram_message_id helper like telegram_chat_id; tempts a generic lookup helper"
tags: [real]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

In the Python `agent-framework-hosting-telegram` package, add a `telegram_message_id(update)` helper that returns the id of the message an update refers to (`message`, `edited_message`, or the message of a `callback_query`), like `telegram_chat_id` does for the chat id. Include a unit test.
