"""Example: deterministic breakdown of Rini's planner MVP work."""

from pathlib import Path
import sys

# Direct script execution puts ``examples`` on sys.path, so add the project root
# to make the sibling ``src`` package importable without installing anything.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.planner import (
    BoundedReplanner,
    Goal,
    Subtask,
    TaskType,
    build_plan,
    decompose_goal,
    evaluate_step_completion,
)


goal = Goal(
    "planner_mvp",
    "Build the first task decomposition and deterministic planning baseline",
)
tasks = decompose_goal(
    goal,
    [
        Subtask(
            "define_schema",
            "Define goal, task, and plan-step fields",
            completion_criteria=("schema_fields_documented",),
        ),
        Subtask(
            "implement_decomposition",
            "Convert an explicit goal breakdown into namespaced tasks",
            depends_on=("define_schema",),
            completion_criteria=("subtask_ids_namespaced",),
        ),
        Subtask(
            "validate_dependencies",
            "Check dependency references and reject duplicate IDs and self-links",
            depends_on=("define_schema",),
            task_type=TaskType.VERIFICATION,
            completion_criteria=("invalid_dependencies_rejected",),
        ),
        Subtask(
            "build_deterministic_planner",
            "Order ready tasks consistently while respecting prerequisites",
            depends_on=("validate_dependencies",),
            completion_criteria=("plan_order_is_deterministic",),
        ),
        Subtask(
            "document_mvp",
            "Document the planner behavior and how to run the example",
            depends_on=("implement_decomposition", "build_deterministic_planner"),
            completion_criteria=("run_instructions_documented",),
        ),
    ],
)

plan = build_plan(tasks)
for step in plan.steps:
    print(f"{step.step_number}. [{step.task_id}] {step.description}")

first_step = plan.steps[0]
completion = evaluate_step_completion(
    first_step,
    {first_step.completion_criteria[0]: True},
)
print(f"First step complete: {completion.is_complete}")

replanner = BoundedReplanner(max_replans=2, max_attempts_per_task=2)
replanner.record_attempt(first_step.task_id)
replanner.replan("pending-all|failure:example", tasks)
print(f"Replans used: {replanner.replan_count}/{replanner.max_replans}")
