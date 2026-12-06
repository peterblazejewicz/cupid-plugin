# SPDX-License-Identifier: MIT
"""Fails if the Antigravity plugin (antigravity/) has drifted from the Claude plugin.

The guard skill, LICENSE and ATTRIBUTIONS.md are copies; the review procedure in the
Antigravity reviewer agent is the Claude review skill's text from "## Find the change" on.
"""
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
agy = root / "antigravity"
errors = []
for name in ("skills/guard/SKILL.md", "LICENSE", "ATTRIBUTIONS.md"):
    if (root / name).read_bytes() != (agy / name).read_bytes():
        errors.append(f"antigravity/{name} differs from {name}")
review = (root / "skills/review/SKILL.md").read_text(encoding="utf-8")
procedure = review[review.index("## Find the change"):]
if not (agy / "agents/cupid-reviewer.md").read_text(encoding="utf-8").endswith(procedure):
    errors.append("antigravity/agents/cupid-reviewer.md does not end with the review procedure "
                  "from skills/review/SKILL.md")
print("\n".join(errors) or "antigravity/ matches the Claude plugin")
sys.exit(1 if errors else 0)
