"""Candidate solver handoff with explicit per-criterion evidence checks."""

from collections.abc import Callable, Mapping
from copy import deepcopy
from hashlib import sha256
import json
from typing import Any

from .planner import PlanStep, PlanningError, TaskType

CriterionCheck = Callable[[Mapping[str, Any], Mapping[str, Any]], bool]


def request_digest(request: Mapping[str, Any]) -> str:
    encoded = json.dumps(dict(request), sort_keys=True, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
    return sha256(encoded).hexdigest()


class CriterionHandoff:
    """Bind decision requests and checks to task and criterion IDs.

    Checks are supplied by the domain owner. Missing checks, mismatched request
    revisions and non-success solver statuses leave criteria unmet.
    """

    def __init__(self, requests: Mapping[str, Mapping[str, Any]],
                 solve: Callable[[dict[str, Any]], Mapping[str, Any]],
                 checks: Mapping[str, Mapping[str, CriterionCheck]]) -> None:
        self._requests = deepcopy({key: dict(value) for key, value in requests.items()})
        self._solve = solve
        self._checks = {key: dict(value) for key, value in checks.items()}

    def execute(self, step: PlanStep) -> dict[str, Any]:
        if step.task_type is not TaskType.DECISION or step.task_id not in self._requests:
            raise PlanningError(f"no decision request for {step.task_id!r}")
        request = deepcopy(self._requests[step.task_id])
        digest = request_digest(request)
        result = self._solve(request)
        if not isinstance(result, Mapping):
            raise PlanningError("solver must return an object")
        return {"task_id": step.task_id, "request_digest": digest,
                "solver_result": deepcopy(dict(result))}

    def verify(self, step: PlanStep, evidence: Any) -> dict[str, bool]:
        decisions = {criterion: False for criterion in step.completion_criteria}
        request = self._requests.get(step.task_id)
        if (request is None or not isinstance(evidence, Mapping)
                or evidence.get("task_id") != step.task_id
                or evidence.get("request_digest") != request_digest(request)):
            return decisions
        result = evidence.get("solver_result")
        if not isinstance(result, Mapping) or result.get("status") not in ("OPTIMAL", "FEASIBLE"):
            return decisions
        checks = self._checks.get(step.task_id, {})
        for criterion in decisions:
            check = checks.get(criterion)
            if check is not None:
                decisions[criterion] = check(deepcopy(request), deepcopy(result)) is True
        return decisions
