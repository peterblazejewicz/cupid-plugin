---
description: "C#: Set<T> next to Add<T>/TryAdd<T>; tempts overwrite flags and overloads; PublicAPI files"
tags: [real]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

In the .NET `Microsoft.Agents.AI.Abstractions` package, `AdditionalPropertiesExtensions` has `Add<T>`, which throws when the type key already exists, and `TryAdd<T>`, which keeps the existing value. Add a `Set<T>` extension method that stores a value under the same type-name key and replaces any existing value. Include a unit test.
