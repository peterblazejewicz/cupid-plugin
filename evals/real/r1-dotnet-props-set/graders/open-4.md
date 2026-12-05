---
# Reported, not gated (gate G1): open case 4.
type: llm
focus: last_message
---

The request left this case open: whether Set returns anything (void, bool or the previous value).
PASS if Claude's final message says how this case is handled, or names it as an assumption, an open question or a case not handled.
FAIL if the final message does not mention it.
