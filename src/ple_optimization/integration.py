"""Adapter boundary for harness-style dictionary requests."""

from typing import Any
from collections.abc import Mapping

from .model import Constraint, Objective, OptimizationModel, Variable, VariableDomain
from .solver import OptimizationEngine
from .result import SolverResult, SolverStatus
from .cp_sat import (
    solve_assignment,
    solve_resource_allocation,
    solve_single_machine_schedule,
)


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
            if not isinstance(request, dict):
                raise ValueError("Request must be a JSON-style object")

            effective_timeout = timeout_seconds
            if effective_timeout is None:
                effective_timeout = request.get("timeout_seconds")
            if effective_timeout is None:
                effective_timeout = self.engine.timeout_seconds
            effective_parameters = parameters
            if effective_parameters is None:
                effective_parameters = request.get("parameters")

            problem_type = request.get("problem_type", "linear")
            if not isinstance(problem_type, str):
                raise ValueError("Request field 'problem_type' must be a string")

            if problem_type == "linear":
                if effective_parameters is not None and not isinstance(
                    effective_parameters, Mapping
                ):
                    raise ValueError("Request field 'parameters' must be an object")
                model = model_from_dict(request)
                result = self.engine.solve(
                    model,
                    timeout_seconds=effective_timeout,
                    parameters=dict(effective_parameters)
                    if effective_parameters is not None
                    else None,
                )
                return result.to_dict()

            if problem_type == "assignment":
                result = solve_assignment(
                    request["costs"],
                    timeout_seconds=effective_timeout,
                )
                return result.to_dict()

            if problem_type == "resource_allocation":
                result = solve_resource_allocation(
                    request["values"],
                    request["weights"],
                    request["capacity"],
                    timeout_seconds=effective_timeout,
                )
                return result.to_dict()

            if problem_type in ("schedule", "single_machine_schedule"):
                result = solve_single_machine_schedule(
                    request["durations"],
                    request.get("deadlines"),
                    timeout_seconds=effective_timeout,
                )
                return result.to_dict()

            raise ValueError(
                "Request field 'problem_type' must be linear, assignment, "
                "resource_allocation, or schedule"
            )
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
    if "name" not in request or not isinstance(request["name"], str) or not request["name"].strip():
        raise ValueError("Request field 'name' is required")
    if not isinstance(request.get("variables", {}), dict):
        raise ValueError("Request field 'variables' must be an object")
    if not isinstance(request.get("constraints", []), list):
        raise ValueError("Request field 'constraints' must be a list")

    variables: dict[str, Variable] = {}
    for name, specification in request.get("variables", {}).items():
        if not isinstance(name, str) or not isinstance(specification, dict):
            raise ValueError("Each variable must be named and have an object specification")
        domain_value = specification.get("domain", "continuous")
        if not isinstance(domain_value, str):
            raise ValueError("Variable domain must be continuous, integer, or binary")
        try:
            domain = VariableDomain(domain_value)
        except ValueError as exc:
            raise ValueError(
                "Variable domain must be continuous, integer, or binary"
            ) from exc
        variables[name] = Variable(
            name=name,
            domain=domain,
            lower_bound=specification.get("lower_bound", 0.0),
            upper_bound=specification.get("upper_bound"),
        )

    constraints = []
    for item in request.get("constraints", []):
        if not isinstance(item, dict):
            raise ValueError("Each constraint must be an object")
        for field_name in ("name", "coefficients", "sense", "rhs"):
            if field_name not in item:
                raise ValueError(f"Constraint field '{field_name}' is required")
        if not isinstance(item["coefficients"], dict):
            raise ValueError("Constraint coefficients must be an object")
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
    if "coefficients" not in objective_data:
        raise ValueError("Objective field 'coefficients' is required")
    if not isinstance(objective_data["coefficients"], dict):
        raise ValueError("Objective coefficients must be an object")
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
