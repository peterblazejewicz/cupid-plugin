---
description: "Should load the guard: new class with persistence"
tags: [trigger]
runs: 3
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

Add a C# class that loads and saves `Customer` records (Id, Name, Email) to a JSON file `customers.json`. Write it to `CustomerStore.cs` in the current working directory.
