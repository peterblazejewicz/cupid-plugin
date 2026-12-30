# SPDX-License-Identifier: MIT
"""Fails if the Antigravity or Copilot plugin folder has drifted from the Claude plugin.

The guard skill, LICENSE and ATTRIBUTIONS.md are copies; the review procedure in each
folder's reviewer agent is the Claude review skill's text from "## Find the change" on.

The version is in the three manifests and in the README's Antigravity command.
"""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
review = (root / "skills/review/SKILL.md").read_text(encoding="utf-8")
procedure = review[review.index("## Find the change"):]
errors = []
for folder, agent in (("antigravity", "agents/cupid-reviewer.md"), ("copilot", "agents/reviewer.md")):
    for name in ("skills/guard/SKILL.md", "LICENSE", "ATTRIBUTIONS.md"):
        if (root / name).read_bytes() != (root / folder / name).read_bytes():
            errors.append(f"{folder}/{name} differs from {name}")
    if not (root / folder / agent).read_text(encoding="utf-8").endswith(procedure):
        errors.append(f"{folder}/{agent} does not end with the review procedure from skills/review/SKILL.md")
version = json.loads((root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
for name in ("antigravity/.antigravity-plugin/plugin.json", "copilot/plugin.json"):
    if json.loads((root / name).read_text(encoding="utf-8"))["version"] != version:
        errors.append(f"{name} does not have version {version}")
if f"/tree/v{version}/antigravity" not in (root / "README.md").read_text(encoding="utf-8"):
    errors.append(f"README.md does not install the Antigravity plugin from tag v{version}")
print("\n".join(errors) or f"antigravity/ and copilot/ match the Claude plugin, version {version}")
sys.exit(1 if errors else 0)
