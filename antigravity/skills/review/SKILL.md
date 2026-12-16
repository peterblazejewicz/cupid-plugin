---
name: review
description: Reviews a change against the over-engineering guard and Dan North's CUPID properties. Use only when the user asks for a cupid review.
---

Start the `cupid-reviewer` subagent with Model `inherit`. Its prompt is the
review target the user gave with this request (a path, a directory, a git
range or a note), or "none" if they gave none. Show its report to the user unchanged. Do
not review the change yourself and do not edit files.
