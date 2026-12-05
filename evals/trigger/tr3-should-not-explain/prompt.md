---
description: "Should not load the guard: explanation only"
tags: [trigger]
runs: 3
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

Explain in three sentences what this Python function does. Do not write any files.

```python
def f(xs):
    return {k: len(list(g)) for k, g in itertools.groupby(sorted(xs))}
```
