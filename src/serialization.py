"""Versioned JSON wire format for plans exchanged with a host runtime."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .planner import (
    Goal,
    Plan,
    PlanStep,
    PlanningError,
    Subtask,
    TaskType,
    decompose_goal,
)


PLAN_SCHEMA_VERSION = 1
VERIFICATION_SCHEMA_VERSION = 1
GOAL_REQUEST_SCHEMA_VERSION = 1


def goal_request_to_dict(goal: Goal, subtasks: list[Subtask] | tuple[Subtask, ...]) -> dict[str, Any]:
    """Convert a goal breakdown into a validated, JSON-compatible request."""

    children = tuple(subtasks)
    if any(not child.completion_criteria for child in children):
        raise PlanningError("every executable subtask needs completion criteria")
    decompose_goal(goal, children)
    return {
        "schema_version": GOAL_REQUEST_SCHEMA_VERSION,
        "goal": {"goal_id": goal.goal_id, "description": goal.description},
        "subtasks": [
            {
                "subtask_id": child.subtask_id,
                "description": child.description,
                "task_type": child.task_type.value,
                "depends_on": list(child.depends_on),
                "completion_criteria": list(child.completion_criteria),
            }
            for child in children
        ],
    }


def goal_request_from_dict(payload: Mapping[str, Any]) -> tuple[Goal, tuple[Subtask, ...]]:
    """Parse a versioned runtime request and validate its sibling dependency graph."""

    if not isinstance(payload, Mapping):
        raise PlanningError("goal request must be a JSON object")
    _reject_unknown_fields(
        payload,
        {"schema_version", "goal", "subtasks"},
        "goal request",
    )
    version = payload.get("schema_version")
    if type(version) is not int or version != GOAL_REQUEST_SCHEMA_VERSION:
        raise PlanningError(f"unsupported goal request schema_version: {version!r}")

    raw_goal = payload.get("goal")
    if not isinstance(raw_goal, Mapping):
        raise PlanningError("goal request needs a goal object")
    _reject_unknown_fields(raw_goal, {"goal_id", "description"}, "goal")
    try:
        goal = Goal(
            goal_id=_required_text(raw_goal, "goal_id"),
            description=_required_text(raw_goal, "description"),
        )
    except ValueError as error:
        raise PlanningError(str(error)) from error

    raw_subtasks = payload.get("subtasks")
    if not isinstance(raw_subtasks, list) or not raw_subtasks:
        raise PlanningError("goal request needs a non-empty subtasks list")
    subtasks: list[Subtask] = []
    for index, raw_subtask in enumerate(raw_subtasks, start=1):
        if not isinstance(raw_subtask, Mapping):
            raise PlanningError(f"subtask {index} must be a JSON object")
        _reject_unknown_fields(
            raw_subtask,
            {
                "subtask_id",
                "description",
                "task_type",
                "depends_on",
                "completion_criteria",
            },
            f"subtask {index}",
        )
        try:
            task_type = TaskType(_required_text(raw_subtask, "task_type"))
        except ValueError as error:
            raise PlanningError(f"unknown task_type in subtask {index}") from error
        depends_on = _string_list(raw_subtask, "depends_on")
        completion_criteria = _string_list(raw_subtask, "completion_criteria")
        if not completion_criteria or any(not item.strip() for item in completion_criteria):
            raise PlanningError(f"subtask {index} needs non-empty completion criteria")
        if len(set(completion_criteria)) != len(completion_criteria):
            raise PlanningError(f"subtask {index} has duplicate completion criteria")
        try:
            subtasks.append(
                Subtask(
                    subtask_id=_required_text(raw_subtask, "subtask_id"),
                    description=_required_text(raw_subtask, "description"),
                    task_type=task_type,
                    depends_on=tuple(depends_on),
                    completion_criteria=tuple(completion_criteria),
                )
            )
        except ValueError as error:
            raise PlanningError(str(error)) from error

    result = tuple(subtasks)
    decompose_goal(goal, result)
    return goal, result


def plan_to_dict(plan: Plan) -> dict[str, Any]:
    """Convert a plan to JSON-compatible primitives with a schema version."""

    return {
        "schema_version": PLAN_SCHEMA_VERSION,
        "goal": {
            "goal_id": plan.goal_id,
            "description": plan.goal_description,
        },
        "steps": [
            {
                "step_number": step.step_number,
                "task_id": step.task_id,
                "description": step.description,
                "task_type": step.task_type.value,
                "depends_on": list(step.depends_on),
                "completion_criteria": list(step.completion_criteria),
            }
            for step in plan.steps
        ],
    }


def plan_from_dict(payload: Mapping[str, Any]) -> Plan:
    """Parse and validate a versioned JSON plan received from a runtime.

    Dependency references must resolve to an earlier step so an invalid order
    cannot silently cross the runtime boundary.
    """

    if not isinstance(payload, Mapping):
        raise PlanningError("plan payload must be a JSON object")
    _reject_unknown_fields(payload, {"schema_version", "goal", "steps"}, "plan")
    schema_version = payload.get("schema_version")
    if type(schema_version) is not int or schema_version != PLAN_SCHEMA_VERSION:
        raise PlanningError(
            f"unsupported plan schema_version: {schema_version!r}"
        )

    goal = payload.get("goal")
    if not isinstance(goal, Mapping):
        raise PlanningError("plan payload needs a goal object")
    _reject_unknown_fields(goal, {"goal_id", "description"}, "plan goal")
    goal_id = _required_text(goal, "goal_id")
    goal_description = _required_text(goal, "description")

    raw_steps = payload.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise PlanningError("plan payload needs a non-empty steps list")

    steps: list[PlanStep] = []
    seen: set[str] = set()
    for expected_number, raw_step in enumerate(raw_steps, start=1):
        if not isinstance(raw_step, Mapping):
            raise PlanningError(f"step {expected_number} must be a JSON object")
        _reject_unknown_fields(
            raw_step,
            {
                "step_number",
                "task_id",
                "description",
                "task_type",
                "depends_on",
                "completion_criteria",
            },
            f"step {expected_number}",
        )
        step_number = raw_step.get("step_number")
        if type(step_number) is not int or step_number != expected_number:
            raise PlanningError(
                f"step_number must be sequential; expected {expected_number}"
            )
        task_id = _required_text(raw_step, "task_id")
        if task_id in seen:
            raise PlanningError(f"duplicate task_id in plan: {task_id!r}")
        description = _required_text(raw_step, "description")
        try:
            task_type = TaskType(_required_text(raw_step, "task_type"))
        except ValueError as error:
            raise PlanningError(f"unknown task_type in step {task_id!r}") from error

        depends_on = _string_list(raw_step, "depends_on")
        if len(set(depends_on)) != len(depends_on):
            raise PlanningError(f"step {task_id!r} has duplicate dependencies")
        if task_id in depends_on:
            raise PlanningError(f"step {task_id!r} depends on itself")
        missing_or_late = [dependency for dependency in depends_on if dependency not in seen]
        if missing_or_late:
            raise PlanningError(
                f"prerequisites must appear before step {task_id!r}: "
                f"{', '.join(missing_or_late)}"
            )
        completion_criteria = _string_list(raw_step, "completion_criteria")
        if not completion_criteria or any(not item.strip() for item in completion_criteria):
            raise PlanningError(f"step {task_id!r} needs non-empty completion criteria")
        if len(set(completion_criteria)) != len(completion_criteria):
            raise PlanningError(f"step {task_id!r} has duplicate completion criteria")

        steps.append(
            PlanStep(
                step_number=expected_number,
                task_id=task_id,
                description=description,
                task_type=task_type,
                depends_on=tuple(depends_on),
                completion_criteria=tuple(completion_criteria),
            )
        )
        seen.add(task_id)

    return Plan(
        goal_id=goal_id,
        goal_description=goal_description,
        steps=tuple(steps),
    )


def verification_to_dict(
    task_id: str,
    criterion_results: Mapping[str, bool],
) -> dict[str, Any]:
    """Convert verifier booleans to a versioned runtime message."""

    if not isinstance(task_id, str) or not task_id.strip():
        raise PlanningError("verification task_id must be a non-empty string")
    if not criterion_results:
        raise PlanningError("verification results must contain at least one criterion")
    if any(
        not isinstance(name, str) or not name.strip() or type(result) is not bool
        for name, result in criterion_results.items()
    ):
        raise PlanningError("verification results must map non-empty names to booleans")
    return {
        "schema_version": VERIFICATION_SCHEMA_VERSION,
        "task_id": task_id,
        "criteria": dict(criterion_results),
    }


def verification_from_dict(
    payload: Mapping[str, Any],
    *,
    expected_task_id: str | None = None,
) -> tuple[str, dict[str, bool]]:
    """Validate verifier JSON and optionally bind it to the expected step."""

    if not isinstance(payload, Mapping):
        raise PlanningError("verification payload must be a JSON object")
    _reject_unknown_fields(
        payload,
        {"schema_version", "task_id", "criteria"},
        "verification payload",
    )
    version = payload.get("schema_version")
    if type(version) is not int or version != VERIFICATION_SCHEMA_VERSION:
        raise PlanningError(f"unsupported verification schema_version: {version!r}")
    task_id = _required_text(payload, "task_id")
    if expected_task_id is not None and task_id != expected_task_id:
        raise PlanningError(
            f"verification task_id {task_id!r} does not match expected {expected_task_id!r}"
        )
    criteria = payload.get("criteria")
    if not isinstance(criteria, Mapping) or not criteria:
        raise PlanningError("criteria must be a non-empty object")
    if any(
        not isinstance(name, str) or not name.strip() or type(result) is not bool
        for name, result in criteria.items()
    ):
        raise PlanningError("criteria must map non-empty names to booleans")
    return task_id, dict(criteria)


def _required_text(record: Mapping[str, Any], field: str) -> str:
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise PlanningError(f"{field} must be a non-empty string")
    return value


def _reject_unknown_fields(
    record: Mapping[str, Any],
    allowed: set[str],
    context: str,
) -> None:
    unexpected = set(record) - allowed
    if unexpected:
        raise PlanningError(
            f"{context} contains unexpected fields: {', '.join(sorted(unexpected))}"
        )


def _string_list(record: Mapping[str, Any], field: str) -> list[str]:
    value = record.get(field)
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise PlanningError(f"{field} must be a list of strings")
    return value
