"""Run planner and candidate component checks without editing source files."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter


def source_provenance(directory):
    """Identify Python source content and, when available, its Git checkout."""
    digest = hashlib.sha256()
    files = sorted(directory.rglob("*.py"), key=lambda p: p.relative_to(directory).as_posix())
    for path in files:
        relative = path.relative_to(directory)
        if any(part in {".git", "__pycache__", ".venv"} for part in relative.parts):
            continue
        digest.update(relative.as_posix().encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    result = {"python_source_sha256": digest.hexdigest(), "git_commit": None,
              "git_worktree_dirty": None}
    try:
        revision = subprocess.run(["git", "-C", str(directory), "rev-parse", "HEAD"],
                                  capture_output=True, text=True)
        if revision.returncode == 0:
            status = subprocess.run(["git", "-C", str(directory), "status", "--porcelain"],
                                    capture_output=True, text=True)
            result["git_commit"] = revision.stdout.strip()
            if status.returncode == 0:
                result["git_worktree_dirty"] = bool(status.stdout.strip())
    except FileNotFoundError:
        pass
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("runtime-src", "verifier-root", "solver-src"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    runtime, verifier, solver = (p.resolve() for p in
                                 (args.runtime_src, args.verifier_root, args.solver_src))
    for path in (runtime, verifier, solver):
        if not path.is_dir():
            parser.error(f"directory not found: {path}")
    provenance = {name: source_provenance(path) for name, path in (
        ("planner", root / "src"), ("runtime", runtime),
        ("verifier", verifier), ("solver", solver))}
    common = ["--runtime-src", str(runtime), "--verifier-root", str(verifier)]
    steps = [
        ("planner_regressions", ["-c", "import os,sys,unittest; sys.path.insert(0,os.getcwd()); "
         "r=unittest.TextTestRunner().run(unittest.defaultTestLoader.discover('tests')); "
         "sys.exit(not r.wasSuccessful())"]),
        ("component_regressions", ["integration/run_local.py", *common, "--test"]),
        ("resume_workflow", ["integration/run_local.py", *common, "--resume-demo"]),
        ("blocks_workflow", ["integration/run_blocks.py", *common]),
        ("logistics_workflow", ["integration/run_logistics.py", *common]),
        ("solver_workflow", ["integration/run_solver.py", *common, "--solver-src", str(solver)]),
        ("saved_report_consistency", ["integration/check_evidence.py"]),
    ]
    results = []
    for name, command in steps:
        start = perf_counter()
        process = subprocess.run([sys.executable, *command], cwd=root, capture_output=True,
                                 text=True, encoding="utf-8", errors="replace")
        item = {"check": name, "exit_code": process.returncode,
                "elapsed_seconds": round(perf_counter() - start, 3)}
        if process.returncode:
            item["error_tail"] = (process.stdout + process.stderr)[-4000:]
        results.append(item)
    report = {"schema_version": 1,
              "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "python": sys.version.split()[0], "source_provenance": provenance,
              "checks": results,
              "passed": all(item["exit_code"] == 0 for item in results)}
    output = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
