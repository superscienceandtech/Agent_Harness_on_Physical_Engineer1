"""Resume a long plan using host-saved completed task IDs."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.planner import BoundedReplanner, Goal, Subtask, decompose_goal
from src.runtime_adapter import run_plan
from src.resume_state import resume_state_from_dict, resume_state_to_dict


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
persisted = resume_state_to_dict("resume", ("resume.collect",))
saved_goal_id, saved_task_ids = resume_state_from_dict(
    persisted,
    expected_goal_id="resume",
)
if saved_goal_id != "resume":
    raise RuntimeError("loaded resume state for an unexpected goal")

# The draft task had one earlier failed attempt. Persist its guard state too so
# restarting the host does not reset its configured attempt limit.
prior_guard = BoundedReplanner(max_replans=2, max_attempts_per_task=2)
prior_guard.record_attempt("resume.draft")
persisted_guard = prior_guard.to_dict()
restored_guard = BoundedReplanner.from_dict(persisted_guard)

report = run_plan(
    tasks,
    resume_completed_task_ids=saved_task_ids,
    replanner=restored_guard,
    execute=lambda step: executed.append(step.task_id) or True,
    verify=lambda step, result: {
        criterion: result is True for criterion in step.completion_criteria
    },
)

print(f"Status: {report.status}")
print(f"Saved state version: {persisted['schema_version']}")
print(f"Draft attempt count after resume: {report.attempt_counts['resume.draft']}")
print(f"Resumed completed IDs: {', '.join(report.completed_task_ids)}")
print(f"Executed after resume: {', '.join(executed)}")
