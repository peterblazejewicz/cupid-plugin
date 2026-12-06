---
name: review
description: Reviews a change against the over-engineering guard and Dan North's CUPID properties. Use only when the user asks for a cupid review.
argument-hint: "[path | git-range]"
---

Start the `cupid:reviewer` agent with the task tool. Give it only the review
target the user gave with this request (a path, a directory or a git range),
or "none" if they gave none, and no other instructions. When it finishes,
reply with its report exactly as written. Do not review the change yourself
and do not edit files.
