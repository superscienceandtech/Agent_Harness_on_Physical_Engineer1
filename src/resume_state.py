"""Versioned serialization for host-persisted planner progress."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from .planner import PlanningError


RESUME_STATE_SCHEMA_VERSION = 1


def resume_state_to_dict(
    goal_id: str,
    completed_task_ids: Iterable[str],
) -> dict[str, Any]:
    """Create a stable JSON-compatible snapshot of verified completed tasks."""

    if not isinstance(goal_id, str) or not goal_id.strip():
        raise PlanningError("resume state goal_id must be a non-empty string")
    if not isinstance(completed_task_ids, Iterable) or isinstance(
        completed_task_ids, (str, bytes)
    ):
        raise PlanningError("completed_task_ids must be an iterable of task IDs")
    task_ids = tuple(completed_task_ids)
    if any(not isinstance(task_id, str) or not task_id.strip() for task_id in task_ids):
        raise PlanningError("completed task IDs must be non-empty strings")
    if len(task_ids) != len(set(task_ids)):
        raise PlanningError("completed task IDs must be unique")
    return {
        "schema_version": RESUME_STATE_SCHEMA_VERSION,
        "goal_id": goal_id,
        "completed_task_ids": sorted(task_ids),
    }


def resume_state_from_dict(
    payload: Mapping[str, Any],
    *,
    expected_goal_id: str | None = None,
) -> tuple[str, tuple[str, ...]]:
    """Validate a persisted snapshot and return its goal ID and completed IDs."""

    if not isinstance(payload, Mapping):
        raise PlanningError("resume state must be a JSON object")
    unexpected = set(payload) - {"schema_version", "goal_id", "completed_task_ids"}
    if unexpected:
        raise PlanningError(
            "resume state contains unexpected fields: "
            + ", ".join(sorted(unexpected))
        )
    version = payload.get("schema_version")
    if type(version) is not int or version != RESUME_STATE_SCHEMA_VERSION:
        raise PlanningError(f"unsupported resume state schema_version: {version!r}")
    goal_id = payload.get("goal_id")
    if not isinstance(goal_id, str) or not goal_id.strip():
        raise PlanningError("resume state goal_id must be a non-empty string")
    if expected_goal_id is not None and goal_id != expected_goal_id:
        raise PlanningError(
            f"resume state goal_id {goal_id!r} does not match expected {expected_goal_id!r}"
        )
    task_ids = payload.get("completed_task_ids")
    if not isinstance(task_ids, list) or any(
        not isinstance(task_id, str) or not task_id.strip() for task_id in task_ids
    ):
        raise PlanningError("completed_task_ids must be a list of non-empty strings")
    if len(task_ids) != len(set(task_ids)):
        raise PlanningError("completed task IDs must be unique")
    return goal_id, tuple(task_ids)
