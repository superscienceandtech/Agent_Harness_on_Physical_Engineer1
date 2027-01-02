"""Exercise the real runtime and candidate verifier from local checkouts."""

import argparse
import json
from pathlib import Path
import sys
import unittest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-src", required=True, type=Path)
    parser.add_argument("--verifier-root", required=True, type=Path)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--resume-demo", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    for path in (root, args.runtime_src, args.verifier_root):
        if not path.is_dir():
            parser.error(f"directory not found: {path}")
        sys.path.insert(0, str(path.resolve()))

    if args.test:
        suite = unittest.defaultTestLoader.discover(
            str(root / "integration"), pattern="check_*.py"
        )
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1

    if args.resume_demo:
        from integration.resume_workflow import run_resume_demo

        result = run_resume_demo()
        print(json.dumps(result, indent=2))
        return 0 if (result["resumed_state"] == "done" and result["final_value"] == 18
                     and result["executed_after_resume"] == ["resume.double"]
                     and result["attempt_counts"].get("resume.double") == 2) else 1

    from ple_runtime.ids import RunContext
    from ple_runtime.lifecycle import TaskRun
    from verifier import check_plan
    from src.planner import Goal, Subtask, decompose_goal
    from src.team_integration import run_integrated

    tasks = decompose_goal(Goal("demo", "Synthetic arithmetic workflow"), (
        Subtask("sum", "Add two numbers", completion_criteria=("sum_correct",)),
        Subtask("double", "Double the sum", depends_on=("sum",),
                completion_criteria=("double_correct",)),
    ))
    values = {}

    def execute(step):
        if step.task_id == "demo.sum":
            values["sum"] = 4 + 5
            return values["sum"]
        return 2 * values["sum"]

    def verify(step, result):
        if step.task_id == "demo.sum":
            return {"sum_correct": result == 9}
        return {"double_correct": result == 18}

    result = run_integrated(
        tasks, run=TaskRun(RunContext.create("demo"), 10),
        check_plan=check_plan, execute=execute, verify=verify,
    )
    print(json.dumps(result, indent=2))
    return 0 if result["runtime_state"] == "done" else 1


if __name__ == "__main__":
    raise SystemExit(main())
