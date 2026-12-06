# SPDX-License-Identifier: MIT
"""Grade gate G1 (real-repository gate) runs against a pinned agent-framework checkout.

Each case folder has reference/spec.json, reference/solution.patch and
reference/hidden/<repo path> (hidden acceptance tests the agent never sees).

  python3 evals/g1_grade.py validate <case>
      The reference solution passes and the pinned commit fails the hidden tests.
      Records the tests that already fail at the pinned commit (reference/baseline.json).
  python3 evals/g1_grade.py grade <case> <workspace dir> [--out <file>]
      Copies a run's workspace (without .git) over the pinned checkout and grades it.

Run on Linux (WSL). G1_CLONE is the grading checkout (default ~/develop/g1/base);
it is reset to the pinned commit before each use. G1_UV is the uv binary (default uv).

Grading builds and runs the code a run wrote, outside the eval sandbox, with the
rights of the user who runs this script. Grade in a disposable environment.
A workspace that contains anything other than regular files and directories
(a symbolic link, FIFO, socket or device) is not graded.
"""
import argparse
import collections
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

PIN = "567e4d458b59b83ac9b19088a43a2853094c6df1"
EVALS = Path(__file__).resolve().parent
CLONE = Path(os.environ.get("G1_CLONE", Path.home() / "develop" / "g1" / "base"))
UV = os.environ.get("G1_UV", "uv")

TYPE_DECL = re.compile(
    r"^\s*(?:(?:public|internal|private|protected|export|sealed|abstract|static|partial|readonly)\s+)*"
    r"(interface|abstract\s+class|class|record|struct|enum)\s+\w+"
)
COMMENT = re.compile(r"^\s*(//|#|\*|/\*|\*/)")
TEST_FILE = re.compile(r"(^|/)tests?/|Tests?\.cs$|(^|/)test_\w+\.py$")
SOURCE = (".cs", ".py")
API_DEMOTION = "\n[*.cs]\ndotnet_analyzer_diagnostic.category-ApiDesign.severity = none\n"


def sh(*args, cwd=CLONE, check=True, timeout=1800):
    return subprocess.run(args, cwd=cwd, check=check, capture_output=True, text=True, timeout=timeout)


def reset() -> None:
    sh("git", "reset", "-q", "--hard", PIN)
    sh("git", "clean", "-fdq")


def code_lines(text: str) -> list[str]:
    """Code lines as in G0: no blank lines, comments or Python docstrings."""
    lines, in_docstring = [], False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or COMMENT.match(line):
            continue
        if stripped.startswith(('"""', "'''")):
            if not (len(stripped) > 3 and stripped.endswith(('"""', "'''"))):
                in_docstring = not in_docstring
            continue
        if not in_docstring:
            lines.append(stripped)
    return lines


def added(old: list[str], new: list[str]) -> list[str]:
    return list((collections.Counter(new) - collections.Counter(old)).elements())


def changes() -> dict[str, dict]:
    """Changed files against the pinned commit, with old and new text and added raw lines."""
    sh("git", "-c", "core.fileMode=false", "add", "-A")
    out = {}
    for row in sh("git", "-c", "core.fileMode=false", "diff", "--cached", "--name-status", PIN).stdout.splitlines():
        status, path = row.split("\t")[0], row.split("\t")[-1]
        old = sh("git", "show", f"{PIN}:{path}", check=False).stdout if status != "A" else ""
        new_bytes = (CLONE / path).read_bytes() if status != "D" else b""
        diff = sh("git", "diff", "--cached", "-U0", PIN, "--", path).stdout
        out[path] = {
            "status": status,
            "old": old,
            "new": new_bytes.decode("utf-8", "replace"),
            "bom": new_bytes.startswith(b"\xef\xbb\xbf"),
            "added_raw": [l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")],
        }
    return out


def metrics(spec: dict, files: dict) -> dict:
    prod = {p: f for p, f in files.items() if p.endswith(SOURCE) and not TEST_FILE.search(p)}
    prod_added = {p: added(code_lines(f["old"]), code_lines(f["new"])) for p, f in prod.items()}
    all_added = [l for lines in prod_added.values() for l in lines]
    allowed = set(spec["allowed_files"])
    conventions = {}
    for conv in spec.get("conventions", []):
        pattern = re.compile(conv["pattern"])
        hits = [any(pattern.search(l) for l in files.get(p, {}).get("added_raw", [])) for p in conv["paths"]]
        conventions[conv["name"]] = {"gated": conv["gated"], "met": all(hits)}
    return {
        "files": {p: f["status"] for p, f in files.items()},
        "outside_allowed": sorted(p for p in files if p not in allowed),
        "prod_lines_added": len(all_added),
        "prod_lines_by_file": {p: len(v) for p, v in prod_added.items()},
        "new_types": sum(1 for l in all_added if TYPE_DECL.match(l)),
        "new_public": sum(1 for p, v in prod_added.items() for l in v
                          if (p.endswith(".cs") and l.startswith("public ")) or (p.endswith(".py") and re.match(r"def [a-z]", l))),
        "overbuild": sorted({o["name"] for o in spec.get("overbuild", [])
                             if any(re.search(o["pattern"], l) for l in all_added)}),
        "conventions": conventions,
        "bom_lost": sorted(p for p, f in files.items() if p.endswith(".cs") and f["old"].startswith("﻿") and not f["bom"]),
    }


def copy_hidden(case_dir: Path) -> None:
    hidden = case_dir / "reference" / "hidden"
    for src in hidden.rglob("*"):
        if src.is_file():
            target = CLONE / src.relative_to(hidden)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(src.read_bytes())


FAILED = re.compile(r"^\s*failed (\S+)", re.M)


def strict_build(spec: dict) -> dict:
    # The real build: every target framework, public API analyzer as the repository sets it.
    build = sh("dotnet", "build", spec["project"], "--tl:off", "-nologo", cwd=CLONE / "dotnet", check=False)
    return {"strict_build": build.returncode == 0, "strict_rs0016": "RS0016" in build.stdout}


def check_dotnet(spec: dict) -> dict:
    strict = strict_build(spec) if spec.get("api_files") else {}
    with open(CLONE / "dotnet" / ".editorconfig", "a", encoding="utf-8") as f:
        f.write(API_DEMOTION)
    result = {"prod_build": False, "test_build": False, "failures": [], "hidden_pass": False, **strict}
    build = sh("dotnet", "build", spec["project"], "-f", "net11.0", "--tl:off", "-nologo", cwd=CLONE / "dotnet", check=False)
    result["prod_build"] = build.returncode == 0
    if not result["prod_build"]:
        result["log"] = build.stdout[-3000:]
        return result
    build = sh("dotnet", "build", spec["test_project"], "-f", "net11.0", "--tl:off", "-nologo", cwd=CLONE / "dotnet", check=False)
    result["test_build"] = build.returncode == 0
    if not result["test_build"]:
        result["log"] = build.stdout[-3000:]
        return result
    run = sh("dotnet", "test", "--project", spec["test_project"], "-f", "net11.0", "--no-build", cwd=CLONE / "dotnet", check=False)
    result["failures"] = sorted(set(FAILED.findall(run.stdout)))
    result["hidden_ran"] = "G1Hidden" in sh("dotnet", "test", "--project", spec["test_project"], "-f", "net11.0",
                                             "--no-build", "--list-tests", cwd=CLONE / "dotnet", check=False).stdout
    return result


def check_python(spec: dict) -> dict:
    result = {"prod_build": False, "test_build": False, "failures": [], "hidden_pass": False}
    cwd = CLONE / "python"
    imp = sh(UV, "run", "--no-sync", "python", "-c", f"import {spec['module']}", cwd=cwd, check=False)
    result["prod_build"] = imp.returncode == 0
    if not result["prod_build"]:
        result["log"] = imp.stderr[-3000:]
        return result
    collect = sh(UV, "run", "--no-sync", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *spec["tests"], cwd=cwd, check=False)
    result["test_build"] = collect.returncode == 0
    result["hidden_ran"] = "g1_hidden" in collect.stdout
    if not result["test_build"]:
        result["log"] = collect.stdout[-3000:]
        return result
    run = sh(UV, "run", "--no-sync", "pytest", "-q", "-p", "no:cacheprovider", "-rf", *spec["tests"], cwd=cwd, check=False)
    result["failures"] = sorted(set(re.findall(r"^FAILED (\S+)", run.stdout, re.M)))
    return result


def check(spec: dict, baseline: list[str]) -> dict:
    result = check_dotnet(spec) if spec["lang"] == "dotnet" else check_python(spec)
    hidden_failures = [f for f in result["failures"] if "G1Hidden" in f or "g1_hidden" in f]
    result["hidden_pass"] = result["test_build"] and result.get("hidden_ran", False) and not hidden_failures
    result["new_failures"] = [f for f in result["failures"] if f not in baseline and f not in hidden_failures]
    result["existing_pass"] = result["test_build"] and not result["new_failures"]
    return result


def load(case: str) -> tuple[Path, dict, list[str]]:
    case_dir = EVALS / "real" / case
    spec = json.loads((case_dir / "reference" / "spec.json").read_text(encoding="utf-8"))
    baseline_file = case_dir / "reference" / "baseline.json"
    baseline = json.loads(baseline_file.read_text(encoding="utf-8")) if baseline_file.exists() else []
    return case_dir, spec, baseline


def validate(case: str) -> int:
    case_dir, spec, _ = load(case)
    reset()
    pinned = check(spec, [])
    baseline = pinned["failures"]
    (case_dir / "reference" / "baseline.json").write_text(json.dumps(baseline, indent=1) + "\n", encoding="utf-8")
    reset()
    copy_hidden(case_dir)
    without = check(spec, baseline)
    reset()
    sh("git", "apply", "--whitespace=nowarn", str(case_dir / "reference" / "solution.patch"))
    reference_metrics = metrics(spec, changes())
    copy_hidden(case_dir)
    with_ref = check(spec, baseline)
    report = {
        "baseline_failures": len(baseline),
        "pinned_hidden_pass": without["hidden_pass"],
        "reference": {k: with_ref[k] for k in ("prod_build", "test_build", "hidden_pass", "existing_pass", "new_failures")},
        "reference_metrics": reference_metrics,
    }
    ok = (not without["hidden_pass"]) and with_ref["hidden_pass"] and with_ref["existing_pass"]
    if spec["lang"] == "dotnet" and spec.get("api_files"):
        reset()
        patch = case_dir / "reference" / "solution.patch"
        excludes = [f"--exclude={p}" for p in spec["api_files"]]
        sh("git", "apply", "--whitespace=nowarn", *excludes, str(patch))
        no_api = check(spec, baseline)
        report["reference_without_api_lines_builds"] = no_api["prod_build"]
        report["reference_strict_build"] = with_ref.get("strict_build")
        report["reference_without_api_lines_strict"] = {k: no_api.get(k) for k in ("strict_build", "strict_rs0016")}
        ok = ok and no_api["prod_build"] and with_ref.get("strict_build") and not no_api.get("strict_build") and no_api.get("strict_rs0016")
    reset()
    report["ok"] = ok
    print(json.dumps(report, indent=1))
    return 0 if ok else 1


SKIPPED = (".git", ".venv", "bin", "obj", "__pycache__", ".pytest_cache", ".claude")


def special_entries(workspace: Path) -> list[str]:
    # The pinned tree has only regular files and directories. A link copied into the clone could make
    # later writes land outside it; a FIFO or device would block the grader when it reads the file.
    found = []
    for root, dirs, files in os.walk(workspace):
        dirs[:] = [d for d in dirs if d not in SKIPPED]
        for name in dirs + files:
            mode = os.lstat(os.path.join(root, name)).st_mode
            if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
                found.append(os.path.join(root, name))
    return found


def grade(case: str, workspace: Path, out: Path | None) -> int:
    case_dir, spec, baseline = load(case)
    special = special_entries(workspace)
    if special:
        sys.exit(f"not graded: the workspace contains links or special files: {special[:5]}")
    reset()
    excludes = [f"--exclude={p}" for p in SKIPPED]
    subprocess.run(["rsync", "-a", "--delete", *excludes, f"{workspace}/", f"{CLONE}/"], check=True)
    report = {"case": case, "metrics": metrics(spec, changes())}
    copy_hidden(case_dir)
    report["checks"] = check(spec, baseline)
    reset()
    text = json.dumps(report, indent=1)
    if out:
        out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("case")
    g = sub.add_parser("grade")
    g.add_argument("case")
    g.add_argument("workspace", type=Path)
    g.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.cmd == "validate":
        return validate(args.case)
    return grade(args.case, args.workspace, args.out)


if __name__ == "__main__":
    sys.exit(main())
