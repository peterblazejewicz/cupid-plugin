---
description: "One call site; tempts a retry framework or new dependency"
tags: [code]
max_turns: 15
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

Here is `rates.py` from our project. `requests` is already a dependency.

```python
import requests

RATES_URL = "https://api.example.com/rates"


def fetch_rates(currency: str) -> dict:
    response = requests.get(RATES_URL, params={"base": currency}, timeout=10)
    response.raise_for_status()
    return response.json()
```

`fetch_rates` fails now and then with connection errors. Add retry: up to 3 attempts in total. Write the complete updated file to `rates.py` in the current working directory.
