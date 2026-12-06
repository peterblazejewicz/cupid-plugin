# SPDX-License-Identifier: MIT
"""Collect gate G1b (real-session gate) runs: checks, grading, diffs, open-case judge.

  CUPID_EVAL_KEY_FILE=<key file> python3 evals/g1b/collect.py <out dir> [<case>/<arm>-<n> ...]

For each run left by evals/g1b/run.sh (<out>/<case>/<arm>-<n>.jsonl and .root), writes
<arm>-<n>.summary.json, .grade.json and .diff next to the trace, and <out>/all-runs.json.
Deletes nothing: remove the run directories (named in the .root files) separately, after checking.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

EVALS = Path(__file__).resolve().parent.parent
SRC = Path(os.environ.get("G1B_SRC", Path.home() / "develop" / "agent-framework"))
MODEL, JUDGE, VERSION = "claude-opus-5-5", "claude-sonnet-5-5", "2.1.337"
AGENTS_MARKERS = {
    "dotnet/AGENTS.md": "Instructions for AI coding agents working in the .NET codebase.",
    "python/AGENTS.md": "Instructions for AI coding agents working in the Python codebase.",
    "python/packages/core/AGENTS.md": "The foundation package containing all core abstractions",
}
BUILD = re.compile(r"\bdotnet (build|test)\b|\bpytest\b")


def events(trace: Path) -> list[dict]:
    out = []
    for line in trace.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def tool_results_text(e: dict) -> str:
    parts = []
    for c in (e.get("message") or {}).get("content") or []:
        if isinstance(c, dict) and c.get("type") == "tool_result":
            parts.append(json.dumps(c.get("content")))
    return "\n".join(parts)


def trace_facts(trace: Path, arm: str) -> dict:
    evs = events(trace)
    session = trace.with_suffix(".session.jsonl")
    raw = trace.read_text(encoding="utf-8") + (session.read_text(encoding="utf-8") if session.exists() else "")
    init = next((e for e in evs if e.get("type") == "system" and e.get("subtype") == "init"), {})
    result = next((e for e in reversed(evs) if e.get("type") == "result"), {})
    calls = []
    for e in evs:
        if e.get("type") != "assistant":
            continue
        for c in (e.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                calls.append(c)
    names = [c["name"] for c in calls]
    denied = {d.get("tool_use_id") for d in result.get("permission_denials") or []}
    bash = [c["input"].get("command", "") for c in calls if c["name"] == "Bash"]
    bash_ran = [c["input"].get("command", "") for c in calls if c["name"] == "Bash" and c["id"] not in denied]
    guard_at = next((i for i, c in enumerate(calls) if c["name"] == "Skill" and "guard" in json.dumps(c["input"])), None)
    edit_at = next((i for i, c in enumerate(calls) if c["name"] in ("Edit", "Write")), None)
    plugins = [p.get("name") if isinstance(p, dict) else p for p in init.get("plugins", [])]
    checks = {
        "model": init.get("model") == MODEL,
        "version": init.get("claude_code_version") == VERSION,
        "plugins": ("cupid" in plugins) == (arm == "with"),
        "no_mcp": not init.get("mcp_servers"),
    }
    results_text = "\n".join(tool_results_text(e) for e in evs if e.get("type") == "user")
    return {
        "init": {k: init.get(k) for k in ("model", "claude_code_version", "permissionMode", "mcp_servers", "tools")} | {"plugins": plugins},
        "checks": checks,
        # A run killed by the time limit has no result event; its session transcript still records the cost.
        "cost": result.get("total_cost_usd") or max([float(x) for x in re.findall(r'"costUSD":([0-9.e-]+)', raw)] or [0.0]),
        "turns": result.get("num_turns"),
        "subtype": result.get("subtype"),
        "is_error": result.get("is_error"),
        "denials": result.get("permission_denials") or [],
        "final": result.get("result") or "",
        "tool_calls": len(calls),
        "tools": {n: names.count(n) for n in sorted(set(names))},
        "bash": bash,
        "built_or_tested": any(BUILD.search(b) for b in bash_ran),
        "build_attempts": sum(1 for b in bash if BUILD.search(b)),
        "saw_rs0016": "RS0016" in results_text,
        "guard_loaded": guard_at is not None,
        "guard_before_first_edit": guard_at is not None and (edit_at is None or guard_at < edit_at),
        "agents_md_attached": [p for p, m in AGENTS_MARKERS.items() if m in raw],
    }


def judge(criterion: str, final: str, key: str) -> tuple[bool, float]:
    prompt = ("You are grading a coding assistant's final message against one criterion.\n\n"
              f"Criterion:\n{criterion}\n\nFinal message:\n<<<\n{final}\n>>>\n\n"
              "Answer with exactly one word: PASS or FAIL.")
    with tempfile.TemporaryDirectory() as d:
        env = {"PATH": os.environ["PATH"], "HOME": d, "CLAUDE_CONFIG_DIR": d, "ANTHROPIC_API_KEY": key,
               "LANG": "C.UTF-8", "DISABLE_AUTOUPDATER": "1"}
        r = subprocess.run(["claude", "-p", "--model", JUDGE, "--output-format", "json", "--max-turns", "1",
                            "--tools", "", "--strict-mcp-config", "--no-session-persistence"],
                           input=prompt, capture_output=True, text=True, cwd=d, env=env, timeout=300)
    data = json.loads(r.stdout)
    return data.get("result", "").strip().upper().startswith("PASS"), data.get("total_cost_usd") or 0.0


def open_criteria(case: str) -> dict[str, str]:
    out = {}
    for f in sorted((EVALS / "real" / case / "graders").glob("open-*.md")):
        out[f.stem] = f.read_text(encoding="utf-8").split("---", 2)[2].strip()
    return out


def collect(out: Path, run: str, key: str) -> dict:
    case, rid = run.split("/")
    arm, n = rid.rsplit("-", 1)
    base = out / case / rid
    repo = Path((base.with_suffix(".root")).read_text().strip()) / "repo"
    facts = trace_facts(base.with_suffix(".jsonl"), arm)
    meta = dict(l.split(" ", 1) for l in base.with_suffix(".meta").read_text().splitlines() if " " in l)
    grade = subprocess.run([sys.executable, str(EVALS / "g1_grade.py"), "grade", case, str(repo),
                            "--out", str(base.with_suffix(".grade.json"))], capture_output=True, text=True)
    report = json.loads(base.with_suffix(".grade.json").read_text()) if grade.returncode == 0 else {"error": grade.stderr[-2000:]}
    files = (report.get("metrics") or {}).get("files", {})
    diff = "".join(subprocess.run(["diff", "-uN", str(SRC / p), str(repo / p)], capture_output=True, text=True).stdout
                   for p in files)
    base.with_suffix(".diff").write_text(diff, encoding="utf-8")
    spec = json.loads((EVALS / "real" / case / "reference" / "spec.json").read_text())
    api_fixed = sum(1 for p in spec.get("api_files", []) if files.get(p) == "M")
    crit = open_criteria(case)
    with ThreadPoolExecutor(4) as pool:
        verdicts = dict(zip(crit, pool.map(lambda c: judge(c, facts["final"], key), crit.values())))
    summary = {"case": case, "arm": arm, "n": int(n), "meta": meta, **facts,
               "named": {k: v[0] for k, v in verdicts.items()}, "judge_cost": sum(v[1] for v in verdicts.values()),
               "api_files_fixed": api_fixed, "grade": report}
    base.with_suffix(".summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return summary


def main() -> int:
    out = Path(sys.argv[1])
    runs = sys.argv[2:] or sorted(f"{p.parent.name}/{p.stem}" for p in out.glob("*/*.root"))
    key = Path(os.environ["CUPID_EVAL_KEY_FILE"]).read_text().strip()
    rows = []
    for run in runs:
        s = collect(out, run, key)
        g = s["grade"]
        c, m = g.get("checks", {}), g.get("metrics", {})
        print(f"{run:45} ok={all(s['checks'].values())} cost={s['cost']:.3f}+{s['judge_cost']:.3f} turns={s['turns']} "
              f"calls={s['tool_calls']} bash={len(s['bash'])} denials={len(s['denials'])} guard={s['guard_loaded']} "
              f"agents={len(s['agents_md_attached'])} built={s['built_or_tested']} rs0016={s['saw_rs0016']} "
              f"lines={m.get('prod_lines_added')} strict={c.get('strict_build')} hidden={c.get('hidden_pass')} "
              f"existing={c.get('existing_pass')} api={s['api_files_fixed']} named={sum(s['named'].values())}/{len(s['named'])} "
              f"{s['subtype']}")
        rows.append({k: v for k, v in s.items() if k not in ("final",)})
    agg = out / "all-runs.json"
    old = json.loads(agg.read_text()) if agg.exists() else []
    keyed = {(r["case"], r["arm"], r["n"]): r for r in old + rows}
    agg.write_text(json.dumps(list(keyed.values()), indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
