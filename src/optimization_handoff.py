"""Host-side bridge from planner decision steps to an injected optimizer."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from copy import deepcopy
from typing import Any

from .planner import PlanStep, PlanningError, TaskType


Solver = Callable[[dict[str, Any]], Mapping[str, Any]]
HostExecutor = Callable[[PlanStep], Any]
HostVerifier = Callable[[PlanStep, Any], Mapping[str, bool]]


class OptimizationHandoff:
    """Run planner decision steps through a host-provided solver callback.

    The request mapping is keyed by stable planner task ID. This keeps solver
    payloads outside the versioned planner task schema and avoids importing a
    particular solver package into the planner module.
    """

    def __init__(
        self,
        requests: Mapping[str, Mapping[str, Any]],
        solve: Solver,
    ) -> None:
        if not callable(solve):
            raise ValueError("solve must be callable")
        if not isinstance(requests, Mapping):
            raise ValueError("requests must be a mapping of task IDs to model requests")
        if not requests:
            raise ValueError("at least one optimization request is required")
        self._requests: dict[str, dict[str, Any]] = {}
        for task_id, request in requests.items():
            if not isinstance(task_id, str) or not task_id.strip():
                raise ValueError("optimization request task IDs must be non-empty strings")
            if not isinstance(request, Mapping):
                raise ValueError(f"optimization request for {task_id!r} must be an object")
            self._requests[task_id] = deepcopy(dict(request))
        self._solve = solve

    def execute(self, step: PlanStep) -> dict[str, Any]:
        """Submit the request assigned to this decision step."""

        if step.task_type is not TaskType.DECISION:
            raise PlanningError(
                f"optimization handoff only accepts decision tasks: {step.task_id!r}"
            )
        try:
            request = self._requests[step.task_id]
        except KeyError as error:
            raise PlanningError(
                f"no optimization request is mapped to {step.task_id!r}"
            ) from error
        result = self._solve(deepcopy(request))
        if not isinstance(result, Mapping):
            raise PlanningError("optimization solver must return an object")
        return dict(result)

    def replace_request(self, task_id: str, request: Mapping[str, Any]) -> None:
        """Replace a decision request after host-side rework or replanning."""

        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("optimization request task ID must be a non-empty string")
        if task_id not in self._requests:
            raise PlanningError(f"no optimization request is mapped to {task_id!r}")
        if not isinstance(request, Mapping):
            raise ValueError("replacement optimization request must be an object")
        self._requests[task_id] = deepcopy(dict(request))

    @staticmethod
    def verify(step: PlanStep, result: Any) -> dict[str, bool]:
        """Pass every criterion only for an accepted, independently validated result."""

        validation = result.get("independent_validation") if isinstance(result, Mapping) else None
        status = result.get("status") if isinstance(result, Mapping) else None
        accepted = (
            isinstance(status, str)
            and status in {"OPTIMAL", "FEASIBLE"}
            and isinstance(validation, Mapping)
            and validation.get("valid") is True
        )
        return {criterion: accepted for criterion in step.completion_criteria}


class PlannerRuntimeDispatcher:
    """Route decision steps to optimization and other steps to host callbacks."""

    def __init__(
        self,
        optimization: OptimizationHandoff,
        *,
        execute_other: HostExecutor,
        verify_other: HostVerifier,
    ) -> None:
        if not callable(execute_other) or not callable(verify_other):
            raise ValueError("host execution and verification callbacks must be callable")
        self.optimization = optimization
        self.execute_other = execute_other
        self.verify_other = verify_other

    def execute(self, step: PlanStep) -> Any:
        if step.task_type is TaskType.DECISION:
            return self.optimization.execute(step)
        return self.execute_other(step)

    def verify(self, step: PlanStep, result: Any) -> Mapping[str, bool]:
        if step.task_type is TaskType.DECISION:
            return self.optimization.verify(step, result)
        return self.verify_other(step, result)
