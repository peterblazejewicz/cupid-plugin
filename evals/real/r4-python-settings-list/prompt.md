---
description: "Python: comma-separated list[str] settings; tempts separators, JSON, other collections"
tags: [real]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

In the Python core package (`agent_framework`), `load_settings` cannot fill a `list[str]` setting from an environment variable. Accept a comma-separated value such as `A,B` for `list[str]` fields. Include a unit test.
