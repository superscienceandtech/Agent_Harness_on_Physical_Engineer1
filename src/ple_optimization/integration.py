"""Adapter boundary for the autonomous agent harness."""

from typing import Any

from .model import Constraint, Objective, OptimizationModel, Variable, VariableDomain
from .solver import OptimizationEngine
from .result import SolverResult, SolverStatus


class IntegrationAdapter:
    """Convert structured dictionaries to optimization models and solver results."""

    def __init__(self, timeout_seconds: float = 30.0) -> None:
        self.engine = OptimizationEngine(timeout_seconds=timeout_seconds)

    def solve(
        self,
        request: dict[str, Any],
        *,
        timeout_seconds: float | None = None,
        parameters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        try:
            model = model_from_dict(request)
            effective_timeout = timeout_seconds
            if effective_timeout is None:
                effective_timeout = request.get("timeout_seconds")
            if effective_timeout is None:
                effective_timeout = self.engine.timeout_seconds
            effective_parameters = parameters
            if effective_parameters is None:
                effective_parameters = request.get("parameters")
            result = self.engine.solve(
                model,
                timeout_seconds=effective_timeout,
                parameters=effective_parameters,
            )
            return result.to_dict()
        except (ValueError, KeyError, TypeError) as exc:
            return SolverResult(
                status=SolverStatus.INVALID_INPUT,
                error=f"{type(exc).__name__}: {exc}",
            ).to_dict()
        except Exception as exc:
            return SolverResult(
                status=SolverStatus.ERROR,
                error=f"{type(exc).__name__}: {exc}",
            ).to_dict()


def model_from_dict(request: dict[str, Any]) -> OptimizationModel:
    if not isinstance(request, dict):
        raise ValueError("Request must be a JSON-style object")
    if "name" not in request:
        raise ValueError("Request field 'name' is required")

    variables: dict[str, Variable] = {}
    for name, specification in request.get("variables", {}).items():
        if not isinstance(name, str) or not isinstance(specification, dict):
            raise ValueError("Each variable must be named and have an object specification")
        domain = VariableDomain(specification.get("domain", "continuous"))
        variables[name] = Variable(
            name=name,
            domain=domain,
            lower_bound=specification.get("lower_bound", 0.0),
            upper_bound=specification.get("upper_bound"),
        )

    constraints = []
    for item in request.get("constraints", []):
        constraints.append(
            Constraint(
                name=item["name"],
                coefficients=item["coefficients"],
                sense=item["sense"],
                rhs=item["rhs"],
            )
        )

    objective_data = request.get("objective")
    if not isinstance(objective_data, dict):
        raise ValueError("Request field 'objective' is required")
    objective = Objective(
        coefficients=objective_data["coefficients"],
        sense=objective_data.get("sense", "min"),
        constant=objective_data.get("constant", 0.0),
    )
    return OptimizationModel(
        name=request["name"],
        variables=variables,
        constraints=constraints,
        objective=objective,
    )
