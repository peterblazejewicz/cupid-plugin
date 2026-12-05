---
description: "C#: truncation marker for stderr-only output; tempts splitting the Truncated flag"
tags: [real]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

In the .NET `Microsoft.Agents.AI.Tools.Shell` package, `ShellResult.FormatForModel` shows the truncation marker only when stdout is not empty. When only stderr was captured and it was truncated, the model never learns that the output was cut. Fix this. Include a unit test.
