"""JSON request/response facade for a host runtime to call the planner."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .planner import (
    PlanStep,
    PlanningError,
    build_plan,
    decompose_goal,
    evaluate_step_completion,
)
from .serialization import (
    goal_request_from_dict,
    plan_to_dict,
    verification_from_dict,
)


COMPLETION_RESPONSE_SCHEMA_VERSION = 1


def plan_goal_request(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Accept a goal-request JSON object and return a validated plan object."""

    goal, subtasks = goal_request_from_dict(payload)
    tasks = decompose_goal(goal, subtasks)
    plan = build_plan(tasks)
    return plan_to_dict(plan)


def check_step_result(
    step: PlanStep,
    verifier_payload: Mapping[str, Any],
) -> dict[str, Any]:
    """Bind verifier JSON to the step and return its completion decision."""

    _, criterion_results = verification_from_dict(
        verifier_payload,
        expected_task_id=step.task_id,
    )
    unexpected = set(criterion_results) - set(step.completion_criteria)
    if unexpected:
        raise PlanningError(
            f"verification contains unknown criteria for {step.task_id!r}: "
            f"{', '.join(sorted(unexpected))}"
        )
    completion = evaluate_step_completion(step, criterion_results)
    return {
        "schema_version": COMPLETION_RESPONSE_SCHEMA_VERSION,
        "task_id": completion.task_id,
        "is_complete": completion.is_complete,
        "unmet_criteria": list(completion.unmet_criteria),
    }
