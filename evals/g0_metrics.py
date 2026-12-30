# SPDX-License-Identifier: MIT
"""Per-arm medians for gate G0 (v0 eval gate) from a `claude plugin eval --json` file.

Reads each run's trace (run with --keep-temp so traces still exist, or point
traces at a copied folder), rebuilds the final content of every file the run
wrote, skips test files, and prints median code lines (no comments), median
type declarations, judge passes and agent cost per case and arm.

Usage: python -I evals/g0_metrics.py <result.json> [<traces dir>]
With a traces dir, the trace for case C, arm A, run N is <dir>/C/A-N.jsonl.
"""
import json
import re
import statistics as st
import sys
from pathlib import Path

TYPE_DECL = re.compile(
    r"^\s*(?:(?:public|internal|private|export|sealed|abstract|static|partial)\s+)*"
    r"(interface|abstract\s+class|class|record|struct|enum|trait)\b",
    re.M,
)
COMMENT = re.compile(r"^\s*(//|#|\*|/\*|\*/)")
TEST_FILE = re.compile(r"test|Test|Fake")


def final_files(trace: Path) -> dict[str, str]:
    files: dict[str, str] = {}
    for line in trace.read_text(encoding="utf-8").splitlines():
        try:
            content = (json.loads(line).get("message") or {}).get("content")
        except json.JSONDecodeError:
            continue
        if not isinstance(content, list):
            continue
        for block in content:
            if block.get("type") != "tool_use" or "file_path" not in block.get("input", {}):
                continue
            args = block["input"]
            name = Path(args["file_path"]).name
            if block["name"] == "Write":
                files[name] = args.get("content", "")
            elif block["name"] == "Edit" and name in files:
                count = -1 if args.get("replace_all") else 1
                files[name] = files[name].replace(args.get("old_string", ""), args.get("new_string", ""), count)
    return files


def code_lines(text: str) -> int:
    count, in_docstring = 0, False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or COMMENT.match(line):
            continue
        if stripped.startswith(('"""', "'''")):
            if not (len(stripped) > 3 and stripped.endswith(('"""', "'''"))):
                in_docstring = not in_docstring
            continue
        if not in_docstring:
            count += 1
    return count


def main() -> None:
    result = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    traces = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    print(f"{'case':28} {'arm':8} {'lines':>5} {'types':>5} {'correct':>7} {'cost':>6}")
    for case in result["cases"]:
        for arm, runs in case["arms"].items():
            lines, types = [], []
            for n, run in enumerate(runs):
                trace = traces / case["name"] / f"{arm}-{n}.jsonl" if traces else Path(run["tracePath"])
                prod = {k: v for k, v in final_files(trace).items() if not TEST_FILE.search(k)}
                lines.append(sum(code_lines(v) for v in prod.values()))
                types.append(sum(len(TYPE_DECL.findall(v)) for v in prod.values()))
            correct = sum(g["passed"] for r in runs for g in r["graders"] if g["name"] == "correct")
            cost = sum(r["costUsd"] - r["judgeCostUsd"] for r in runs)  # costUsd includes the judges
            print(f"{case['name']:28} {arm:8} {st.median(lines):>5} {st.median(types):>5} "
                  f"{correct:>4}/{len(runs)} {cost:6.2f}")


if __name__ == "__main__":
    main()
