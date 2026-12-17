"""Safe local demonstration of the planner/runtime/verifier handoff."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.planner import BoundedReplanner, Goal, Subtask, TaskType, decompose_goal
from src.runtime_adapter import ExecutionReport, run_plan


goal = Goal("demo_report", "Prepare a checked report")


def build_tasks(include_recovery: bool = False):
    subtasks = [
        Subtask(
            "collect",
            "Collect source material",
            completion_criteria=("sources_collected",),
        ),
    ]
    if include_recovery:
        subtasks.append(
            Subtask(
                "add_outline",
                "Add the missing outline before drafting",
                task_type=TaskType.RECOVERY,
                depends_on=("collect",),
                completion_criteria=("outline_added",),
            )
        )
        draft_dependency = ("add_outline",)
    else:
        draft_dependency = ("collect",)
    subtasks.extend(
        [
            Subtask(
                "draft",
                "Write the report draft",
                depends_on=draft_dependency,
                completion_criteria=("draft_saved",),
            ),
            Subtask(
                "verify",
                "Check the report against requirements",
                task_type=TaskType.VERIFICATION,
                depends_on=("draft",),
                completion_criteria=("requirements_passed",),
            ),
        ]
    )
    return decompose_goal(goal, subtasks)


attempts: dict[str, int] = {}


def execute(step):
    attempts[step.task_id] = attempts.get(step.task_id, 0) + 1
    # Simulate a draft failure on its first attempt, then success after rework.
    if step.task_id.endswith(".draft"):
        return attempts[step.task_id] > 1
    return True


def verify(step, result):
    return {criterion: result is True for criterion in step.completion_criteria}


def rework(current_tasks, failed_step, completion, completed_ids):
    return build_tasks(include_recovery=True)


report: ExecutionReport = run_plan(
    build_tasks(),
    execute=execute,
    verify=verify,
    replanner=BoundedReplanner(max_replans=2, max_attempts_per_task=2),
    replan_callback=rework,
)

print(f"Status: {report.status}")
print(f"Completed tasks: {len(report.completed_task_ids)}")
print(f"Executed steps: {len(report.executed_task_ids)}")
print(f"Replans: {report.replan_count}")
print(f"Planner time: {report.planner_latency_us} µs")
if report.message:
    print(f"Message: {report.message}")
print("Execution report JSON:")
report_payload = report.to_dict()
restored_report = ExecutionReport.from_dict(report_payload)
print(json.dumps(report_payload, indent=2))
print(f"Restored report status: {restored_report.status}")
