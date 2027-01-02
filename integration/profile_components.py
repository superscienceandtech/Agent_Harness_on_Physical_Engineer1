"""Profile local planner/runtime/verifier workflows on public cases."""

import argparse
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import platform
import statistics
import sys
from time import perf_counter_ns


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[round((len(ordered) - 1) * fraction)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-src", required=True, type=Path)
    parser.add_argument("--verifier-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--repeats", type=int, default=20)
    args = parser.parse_args()
    if args.repeats < 2:
        parser.error("--repeats must be at least 2")
    for path in (Path(__file__).resolve().parents[1], args.runtime_src, args.verifier_root):
        if not path.is_dir():
            parser.error(f"directory not found: {path}")
        sys.path.insert(0, str(path.resolve()))

    from evaluations.run_public_cases import CASES
    from evaluations.run_logistics_case import make_instance_1, make_instance_2
    from integration.blocks_workflow import run_blocks_case
    from integration.logistics_workflow import run_logistics_case

    logging.disable(logging.CRITICAL)
    cases = [(run_blocks_case, case) for case in CASES]
    cases.extend((run_logistics_case, make()) for make in (make_instance_1, make_instance_2))
    results = []
    for run, case in cases:
        for _ in range(3):
            if not run(case)["passed"]:
                raise RuntimeError(f"warmup failed: {case.case_id}")
        times, counts = [], []
        for _ in range(args.repeats):
            start = perf_counter_ns()
            result = run(case)
            times.append((perf_counter_ns() - start) / 1000)
            if not result["passed"]:
                raise RuntimeError(f"measured run failed: {case.case_id}")
            counts.append(result["executed_steps"])
        results.append({"case_id": case.case_id, "runs": args.repeats,
                        "step_count_min": min(counts), "step_count_max": max(counts),
                        "median_us": round(statistics.median(times), 2),
                        "p95_us": round(percentile(times, .95), 2),
                        "all_passed": True})
    report = {"schema_version": 1,
              "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "python": platform.python_version(), "platform": platform.platform(),
              "warmups_per_case": 3,
              "scope": "Local workflow wall time including setup, checking, simulation and verification; no network",
              "cases": results}
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Profiled {len(results)} cases; saved {args.output}")


if __name__ == "__main__":
    main()
