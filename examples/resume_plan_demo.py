"""Resume a long plan using host-saved completed task IDs."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.planner import Goal, Subtask, decompose_goal
from src.runtime_adapter import run_plan


tasks = decompose_goal(
    Goal("resume", "Prepare and publish a checked report"),
    [
        Subtask("collect", "Collect sources", completion_criteria=("sources_saved",)),
        Subtask(
            "draft",
            "Write report draft",
            depends_on=("collect",),
            completion_criteria=("draft_saved",),
        ),
        Subtask(
            "publish",
            "Publish approved report",
            depends_on=("draft",),
            completion_criteria=("report_published",),
        ),
    ],
)

executed: list[str] = []
report = run_plan(
    tasks,
    resume_completed_task_ids=("resume.collect",),
    execute=lambda step: executed.append(step.task_id) or True,
    verify=lambda step, result: {
        criterion: result is True for criterion in step.completion_criteria
    },
)

print(f"Status: {report.status}")
print(f"Resumed completed IDs: {', '.join(report.completed_task_ids)}")
print(f"Executed after resume: {', '.join(executed)}")
