"""Proposed host checkpoint envelope for revision-bound planner resume."""

from collections.abc import Callable, Mapping
from hashlib import sha256
import json
from typing import Any

from .planner import Plan, PlanStep, PlanningError
from .serialization import plan_to_dict

EvidenceVerifier = Callable[[PlanStep, Mapping[str, str]], Mapping[str, bool]]


def plan_digest(plan: Plan) -> str:
    payload = json.dumps(plan_to_dict(plan), sort_keys=True, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
    return sha256(payload).hexdigest()


def _identity(run_id: str, revision: int) -> None:
    if not isinstance(run_id, str) or not run_id.strip():
        raise PlanningError("run_id must be a non-empty string")
    if type(revision) is not int or revision < 1:
        raise PlanningError("plan revision must be a positive integer")


def _records(plan: Plan, records: Any) -> list[tuple[PlanStep, dict[str, str]]]:
    if not isinstance(records, list):
        raise PlanningError("completed records must be a list")
    steps = {step.task_id: step for step in plan.steps}
    evidence_by_task: dict[str, dict[str, str]] = {}
    for record in records:
        if not isinstance(record, Mapping) or set(record) != {"task_id", "criterion_evidence"}:
            raise PlanningError("invalid completed record fields")
        task_id = record["task_id"]
        if not isinstance(task_id, str) or task_id not in steps or task_id in evidence_by_task:
            raise PlanningError("unknown or duplicate completed task")
        step = steps[task_id]
        refs = record["criterion_evidence"]
        if (not isinstance(refs, Mapping) or not step.completion_criteria
                or set(refs) != set(step.completion_criteria)
                or any(not isinstance(ref, str) or not ref.strip() for ref in refs.values())):
            raise PlanningError(f"evidence must cover each criterion for {task_id!r}")
        evidence_by_task[task_id] = dict(refs)
    # Execution reports may sort IDs alphabetically. Verify in plan order so
    # the persisted list does not need to encode dependency order.
    seen: set[str] = set()
    parsed = []
    for step in plan.steps:
        if step.task_id not in evidence_by_task:
            continue
        if not set(step.depends_on) <= seen:
            raise PlanningError(f"incomplete prerequisites for {step.task_id!r}")
        seen.add(step.task_id)
        parsed.append((step, evidence_by_task[step.task_id]))
    return parsed


def make_checkpoint(plan: Plan, run_id: str, revision: int,
                    completed: list[dict[str, Any]]) -> dict[str, Any]:
    """Serialize host-provided evidence references without asserting validity."""
    _identity(run_id, revision)
    parsed = _records(plan, completed)
    return {"schema_version": 1, "run_id": run_id, "goal_id": plan.goal_id,
            "plan_revision": revision, "plan_digest": plan_digest(plan),
            "completed": [{"task_id": step.task_id, "criterion_evidence": refs}
                          for step, refs in parsed]}


def restore_checkpoint(payload: Mapping[str, Any], *, plan: Plan, run_id: str,
                       revision: int, verify: EvidenceVerifier) -> tuple[str, ...]:
    """Return skippable IDs only after the host rechecks each evidence reference."""
    _identity(run_id, revision)
    fields = {"schema_version", "run_id", "goal_id", "plan_revision", "plan_digest", "completed"}
    if not isinstance(payload, Mapping) or set(payload) != fields:
        raise PlanningError("invalid checkpoint fields")
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise PlanningError("unsupported checkpoint version")
    if (payload["run_id"] != run_id or payload["goal_id"] != plan.goal_id
            or type(payload["plan_revision"]) is not int or payload["plan_revision"] != revision
            or payload["plan_digest"] != plan_digest(plan)):
        raise PlanningError("checkpoint does not match run and plan revision")
    parsed = _records(plan, payload["completed"])
    for step, refs in parsed:
        decisions = verify(step, refs)
        if (not isinstance(decisions, Mapping)
                or set(decisions) != set(step.completion_criteria)
                or any(decisions[key] is not True for key in step.completion_criteria)):
            raise PlanningError(f"evidence not verified for {step.task_id!r}")
    return tuple(step.task_id for step, _ in parsed)
