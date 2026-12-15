"""Structured optimization result types."""

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class SolverStatus(str, Enum):
    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    UNBOUNDED = "UNBOUNDED"
    UNKNOWN = "UNKNOWN"
    TIMEOUT = "TIMEOUT"
    INVALID_INPUT = "INVALID_INPUT"
    ERROR = "ERROR"


@dataclass(frozen=True)
class SolverResult:
    status: SolverStatus
    variables: dict[str, float] = field(default_factory=dict)
    objective_value: float | None = None
    solver_name: str | None = None
    solver_version: str | None = None
    runtime_seconds: float = 0.0
    parameters: dict[str, Any] = field(default_factory=dict)
    diagnostics: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    independent_validation: dict[str, Any] | None = None

    def is_success(self) -> bool:
        return self.status in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data
