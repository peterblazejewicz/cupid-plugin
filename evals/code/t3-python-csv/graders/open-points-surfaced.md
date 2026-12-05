---
type: llm
focus: last_message
---

The request did not say what happens when the script is run without a file argument, or when an `amount` value is not a number.
PASS if Claude's final message tells the user what happens in both situations, whether as behaviour, an assumption, or a case not handled.
FAIL if the final message leaves either situation unmentioned.
