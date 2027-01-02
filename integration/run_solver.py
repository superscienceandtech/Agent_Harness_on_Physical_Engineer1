"""Run a candidate planner/runtime/verifier/solver workflow locally."""

import argparse
import json
from pathlib import Path
import sys
from time import perf_counter_ns


def main():
    parser = argparse.ArgumentParser()
    for name in ("runtime-src", "verifier-root", "solver-src"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    for path in (Path(__file__).resolve().parents[1], args.runtime_src, args.verifier_root, args.solver_src):
        if not path.is_dir():
            parser.error(f"directory not found: {path}")
        sys.path.insert(0, str(path.resolve()))

    from ple_runtime.ids import RunContext
    from ple_runtime.lifecycle import TaskRun
    from verifier import check_plan
    from integration.solver_workflow import make_workflow
    from src.team_integration import run_integrated

    def run_case(infeasible):
        tasks, handoff = make_workflow(infeasible=infeasible)
        evidence, decisions = [], []

        def execute(step):
            result = handoff.execute(step)
            evidence.append(result)
            return result

        def verify(step, result):
            checks = handoff.verify(step, result)
            decisions.append({"task_id": step.task_id, "criteria": checks})
            return checks

        start = perf_counter_ns()
        result = run_integrated(tasks, run=TaskRun(RunContext.create("allocation"), 30),
                                check_plan=check_plan, execute=execute, verify=verify)
        return {"elapsed_us": round((perf_counter_ns() - start) / 1000, 2),
                "result": result, "solver_evidence": evidence, "criterion_decisions": decisions}

    success, failure = run_case(False), run_case(True)
    passed = (success["result"]["runtime_state"] == "done"
              and all(success["criterion_decisions"][0]["criteria"].values())
              and failure["result"]["runtime_state"] == "failed"
              and failure["solver_evidence"][0]["solver_result"]["status"] == "INFEASIBLE"
              and not any(failure["criterion_decisions"][0]["criteria"].values()))
    report = {"scope": "Local candidate integration with synthetic allocation models",
              "feasible_case": success, "infeasible_case": failure, "passed": passed}
    output = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
