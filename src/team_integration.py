"""Local integration with the team's runtime lifecycle and plan checker.

The runtime package is an optional dependency. The caller supplies the real
plan checker and execution/criterion callbacks for its own task domain.
"""

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from ple_runtime.lifecycle import DeadlineExceeded, TaskCancelled, TaskRun
from ple_runtime.schemas import TaskState

from .planner import BoundedReplanner, PlanStep, PlanningError, Task, build_plan
from .run_checkpoint import EvidenceVerifier, restore_checkpoint
from .runtime_adapter import run_plan


def run_integrated(
    tasks: Iterable[Task],
    *,
    run: TaskRun,
    check_plan: Callable[[dict[str, Any]], Mapping[str, Any]],
    execute: Callable[[PlanStep], Any],
    verify: Callable[[PlanStep, Any], Mapping[str, bool]],
    checkpoint: Mapping[str, Any] | None = None,
    plan_revision: int = 1,
    verify_checkpoint: EvidenceVerifier | None = None,
    replanner: BoundedReplanner | None = None,
) -> dict[str, Any]:
    """Run a plan under the runtime deadline and check its structure first.

    The structural checker cannot verify execution results. The host's verify
    callback must return separate evidence based decisions for each criterion.
    """
    tasks = tuple(tasks)
    run.start()
    structural_report = None
    execution_report = None

    def guarded_execute(step: PlanStep) -> Any:
        run.check()
        result = execute(step)
        run.check()
        return result

    def guarded_verify(step: PlanStep, result: Any) -> Mapping[str, bool]:
        run.check()
        decision = verify(step, result)
        run.check()
        return decision

    try:
        plan = build_plan(tasks)
        structural_report = dict(check_plan({
            "plan_id": plan.goal_id,
            "goal": plan.goal_description,
            "steps": [
                {
                    "id": step.task_id,
                    "dependencies": list(step.depends_on),
                    "expected_output": step.description,
                    "acceptance_check": ", ".join(step.completion_criteria),
                    "status": "pending",
                }
                for step in plan.steps
            ],
        }))
        run.check()
        if structural_report.get("status") != "PASS":
            run.finish(TaskState.FAILED, "plan structure did not pass verification")
        else:
            completed = ()
            if checkpoint is not None:
                if verify_checkpoint is None:
                    raise PlanningError("checkpoint evidence verifier is required")

                def guarded_checkpoint(step, refs):
                    run.check()
                    decisions = verify_checkpoint(step, refs)
                    run.check()
                    return decisions

                completed = restore_checkpoint(
                    checkpoint, plan=plan, run_id=run.ctx.run_id,
                    revision=plan_revision, verify=guarded_checkpoint,
                )
                run.check()
            execution_report = run_plan(
                tasks, execute=guarded_execute, verify=guarded_verify,
                resume_completed_task_ids=completed, replanner=replanner,
            ).to_dict()
            # run_plan captures callback errors. Check again to preserve the
            # runtime's cancellation and timeout states.
            run.check()
            if execution_report["status"] == "completed":
                run.finish(TaskState.DONE)
            else:
                run.finish(TaskState.FAILED, execution_report.get("message"))
    except TaskCancelled:
        run.finish(TaskState.CANCELLED)
    except DeadlineExceeded:
        run.finish(TaskState.TIMED_OUT, "task deadline exceeded")
    except Exception as exc:
        run.finish(TaskState.FAILED, f"{type(exc).__name__}: {exc}")

    return {
        "run_id": run.ctx.run_id,
        "task_id": run.ctx.task_id,
        "runtime_state": str(run.state),
        "error": run.error,
        "plan_check": structural_report,
        "execution": execution_report,
    }
