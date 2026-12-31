"""Solver integration using SciPy and Google OR-Tools."""

from __future__ import annotations

from time import perf_counter
import importlib.metadata
from typing import Mapping

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy import __version__ as scipy_version

from .model import OptimizationModel, VariableDomain
from .result import SolverResult, SolverStatus
from .validator import IndependentValidator
from .numeric import (
    HIGHS_MAX_FEASIBILITY_TOLERANCE,
    HIGHS_MIN_FEASIBILITY_TOLERANCE,
    finite_number,
    positive_timeout,
    scale_aware_tolerance,
    validate_highs_feasibility_tolerance,
)


class OptimizationEngine:
    """Create and solve linear, mixed-integer, and continuous linear models."""

    def __init__(
        self,
        tolerance: float = 1e-7,
        timeout_seconds: float = 30.0,
        solver_feasibility_tolerance: float | None = None,
    ) -> None:
        try:
            tolerance = finite_number(tolerance, "Tolerance")
        except ValueError as exc:
            raise ValueError("Tolerance must be a finite, non-negative number") from exc
        if tolerance < 0:
            raise ValueError("Tolerance cannot be negative")
        timeout_seconds = positive_timeout(timeout_seconds)
        if solver_feasibility_tolerance is None:
            solver_feasibility_tolerance = min(
                max(
                    float(tolerance),
                    HIGHS_MIN_FEASIBILITY_TOLERANCE,
                ),
                HIGHS_MAX_FEASIBILITY_TOLERANCE,
            )
        else:
            solver_feasibility_tolerance = validate_highs_feasibility_tolerance(
                solver_feasibility_tolerance
            )
        self.tolerance = tolerance
        self.timeout_seconds = timeout_seconds
        self.solver_feasibility_tolerance = solver_feasibility_tolerance
        self.validator = IndependentValidator(tolerance)

    def _validate_candidate(
        self,
        model: OptimizationModel,
        names: list[str],
        result: object,
        *,
        candidate_status: SolverStatus,
        runtime_seconds: float,
        solver_name: str,
        base_parameters: dict[str, object],
    ) -> SolverResult:
        """Independently validate a complete solver candidate."""
        candidate = getattr(result, "x", None)
        if candidate is None:
            return SolverResult(
                status=SolverStatus.UNKNOWN,
                runtime_seconds=runtime_seconds,
                solver_name=solver_name,
                solver_version=scipy_version,
                parameters=base_parameters,
                diagnostics={"solver_message": str(getattr(result, "message", ""))},
                error="Solver returned no candidate",
            )

        try:
            candidate_length = len(candidate)
        except TypeError:
            return SolverResult(
                status=SolverStatus.UNKNOWN,
                runtime_seconds=runtime_seconds,
                solver_name=solver_name,
                solver_version=scipy_version,
                parameters=base_parameters,
                diagnostics={"solver_message": str(getattr(result, "message", ""))},
                error="Solver returned an invalid candidate",
            )
        if candidate_length != len(names):
            return SolverResult(
                status=SolverStatus.UNKNOWN,
                runtime_seconds=runtime_seconds,
                solver_name=solver_name,
                solver_version=scipy_version,
                parameters=base_parameters,
                diagnostics={"solver_message": str(getattr(result, "message", ""))},
                error=(
                    f"Solver returned {candidate_length} candidate values; "
                    f"expected {len(names)}"
                ),
            )

        try:
            solution = {
                name: float(candidate[index])
                for index, name in enumerate(names)
            }
        except (TypeError, IndexError, ValueError, OverflowError):
            return SolverResult(
                status=SolverStatus.UNKNOWN,
                runtime_seconds=runtime_seconds,
                solver_name=solver_name,
                solver_version=scipy_version,
                parameters=base_parameters,
                diagnostics={"solver_message": str(getattr(result, "message", ""))},
                error="Solver returned an invalid candidate",
            )

        validation = self.validator.validate(model, solution)
        objective = float(model.objective.constant)
        objective += sum(
            float(coefficient) * solution[name]
            for name, coefficient in model.objective.coefficients.items()
        )

        if not validation.valid:
            return SolverResult(
                status=SolverStatus.UNKNOWN,
                variables=solution,
                objective_value=objective,
                runtime_seconds=runtime_seconds,
                solver_name=solver_name,
                solver_version=scipy_version,
                parameters=base_parameters,
                diagnostics={"solver_message": str(getattr(result, "message", ""))},
                error="Independent validation failed",
                independent_validation={
                    "valid": False,
                    "violations": validation.violations,
                    "residuals": validation.residuals,
                },
            )
        if (
            validation.objective_value is not None
            and abs(validation.objective_value - objective)
            > scale_aware_tolerance(
                self.tolerance,
                validation.objective_value,
                objective,
            )
        ):
            return SolverResult(
                status=SolverStatus.UNKNOWN,
                variables=solution,
                objective_value=objective,
                runtime_seconds=runtime_seconds,
                solver_name=solver_name,
                solver_version=scipy_version,
                parameters=base_parameters,
                diagnostics={"solver_message": str(getattr(result, "message", ""))},
                error="Objective value is inconsistent",
            )

        return SolverResult(
            status=candidate_status,
            variables=solution,
            objective_value=objective,
            runtime_seconds=runtime_seconds,
            solver_name=solver_name,
            solver_version=scipy_version,
            parameters=base_parameters,
            diagnostics={
                "solver_message": str(getattr(result, "message", "")),
                "independent_objective": validation.objective_value,
            },
            independent_validation={
                "valid": True,
                "violations": [],
                "residuals": validation.residuals,
                "objective_value": validation.objective_value,
            },
        )

    def solve(
        self,
        model: OptimizationModel,
        *,
        timeout_seconds: float | None = None,
        parameters: Mapping[str, object] | None = None,
    ) -> SolverResult:
        timeout = self.timeout_seconds if timeout_seconds is None else timeout_seconds
        try:
            timeout = positive_timeout(timeout)
        except ValueError as exc:
            return SolverResult(
                status=SolverStatus.INVALID_INPUT,
                error=str(exc),
                parameters=dict(parameters or {}),
            )

        if not isinstance(model, OptimizationModel):
            return SolverResult(
                status=SolverStatus.INVALID_INPUT,
                error="Model must be an OptimizationModel",
                solver_name="SciPy",
                solver_version=scipy_version,
                parameters=dict(parameters or {}),
            )
        input_errors = model.validate_input()
        if input_errors:
            return SolverResult(
                status=SolverStatus.INVALID_INPUT,
                error="; ".join(input_errors),
                solver_name="SciPy",
                solver_version=scipy_version,
                parameters=dict(parameters or {}),
            )

        names = list(model.variables)
        lower = np.array(
            [
                max(
                    float(model.variables[name].lower_bound),
                    0.0
                    if model.variables[name].domain == VariableDomain.BINARY
                    else -np.inf,
                )
                for name in names
            ],
            dtype=float,
        )
        upper_values = []
        for name in names:
            variable = model.variables[name]
            if variable.domain == VariableDomain.BINARY:
                upper_values.append(
                    1.0
                    if variable.upper_bound is None
                    else min(float(variable.upper_bound), 1.0)
                )
            else:
                upper_values.append(
                    variable.upper_bound
                    if variable.upper_bound is not None
                    else np.inf
                )
        upper = np.array(upper_values, dtype=float)

        c = np.array(
            [model.objective.coefficients.get(name, 0.0) for name in names],
            dtype=float,
        )
        if model.objective.sense == "max":
            c = -c

        integrality = np.array(
            [
                0
                if model.variables[name].domain == VariableDomain.CONTINUOUS
                else 1
                for name in names
            ],
            dtype=int,
        )
        has_integer = bool(np.any(integrality))

        rows: list[np.ndarray] = []
        lower_constraints: list[float] = []
        upper_constraints: list[float] = []
        for constraint in model.constraints:
            row = np.array(
                [constraint.coefficients.get(name, 0.0) for name in names],
                dtype=float,
            )
            rows.append(row)
            rhs = float(constraint.rhs)
            if constraint.sense == "<=":
                lower_constraints.append(-np.inf)
                upper_constraints.append(rhs)
            elif constraint.sense == ">=":
                lower_constraints.append(rhs)
                upper_constraints.append(np.inf)
            else:
                lower_constraints.append(rhs)
                upper_constraints.append(rhs)

        started = perf_counter()
        try:
            requested_parameters = dict(parameters or {})
            requested_parameters.pop("time_limit", None)
            options = {
                "disp": False,
                "presolve": True,
                **requested_parameters,
                "time_limit": timeout,
            }
            if has_integer:
                result = milp(
                    c=c,
                    integrality=integrality,
                    bounds=Bounds(lower, upper),
                    constraints=(
                        LinearConstraint(
                            np.vstack(rows) if rows else np.empty((0, len(names))),
                            np.array(lower_constraints),
                            np.array(upper_constraints),
                        )
                        if rows
                        else None
                    ),
                    options=options,
                )
            else:
                linprog_options = {
                    **options,
                    "primal_feasibility_tolerance": self.solver_feasibility_tolerance,
                    "dual_feasibility_tolerance": self.solver_feasibility_tolerance,
                }
                if rows:
                    aub_rows: list[list[float]] = []
                    bub: list[float] = []
                    aeq_rows: list[list[float]] = []
                    beq: list[float] = []
                    for constraint in model.constraints:
                        row = [constraint.coefficients.get(name, 0.0) for name in names]
                        if constraint.sense == "<=":
                            aub_rows.append(row)
                            bub.append(float(constraint.rhs))
                        elif constraint.sense == ">=":
                            aub_rows.append([-value for value in row])
                            bub.append(-float(constraint.rhs))
                        else:
                            aeq_rows.append(row)
                            beq.append(float(constraint.rhs))
                    result = linprog(
                        c=c,
                        A_ub=np.array(aub_rows) if aub_rows else None,
                        b_ub=np.array(bub) if bub else None,
                        A_eq=np.array(aeq_rows) if aeq_rows else None,
                        b_eq=np.array(beq) if beq else None,
                        bounds=list(zip(lower, upper)),
                        method="highs",
                        options=linprog_options,
                    )
                else:
                    result = linprog(
                        c=c,
                        bounds=list(zip(lower, upper)),
                        method="highs",
                        options=linprog_options,
                    )
        except Exception as exc:
            runtime = perf_counter() - started
            return SolverResult(
                status=SolverStatus.ERROR,
                runtime_seconds=runtime,
                solver_name="SciPy",
                solver_version=scipy_version,
                parameters=dict(parameters or {}),
                error=f"{type(exc).__name__}: {exc}",
            )

        runtime = perf_counter() - started
        solver_name = "SciPy.milp" if has_integer else "SciPy.linprog"
        base_parameters = {
            "timeout_seconds": timeout,
            "tolerance": self.tolerance,
            "solver_feasibility_tolerance": self.solver_feasibility_tolerance,
            **dict(parameters or {}),
        }
        if not result.success:
            message = str(getattr(result, "message", "Solver failed"))
            status = SolverStatus.UNKNOWN
            if hasattr(result, "status"):
                if result.status == 1:
                    candidate = getattr(result, "x", None)
                    if candidate is not None:
                        return self._validate_candidate(
                            model,
                            names,
                            result,
                            candidate_status=SolverStatus.FEASIBLE,
                            runtime_seconds=runtime,
                            solver_name=solver_name,
                            base_parameters=base_parameters,
                        )
                    message_lower = message.lower()
                    if "time limit" in message_lower or "time-limit" in message_lower:
                        status = SolverStatus.TIMEOUT
                    elif (
                        "iteration limit" in message_lower
                        or "node limit" in message_lower
                    ):
                        status = SolverStatus.UNKNOWN
                    else:
                        status = SolverStatus.UNKNOWN
                elif result.status == 2:
                    status = SolverStatus.INFEASIBLE
                elif result.status == 3:
                    status = SolverStatus.UNBOUNDED
                elif result.status == 4:
                    status = SolverStatus.UNKNOWN
            return SolverResult(
                status=status,
                runtime_seconds=runtime,
                solver_name=solver_name,
                solver_version=scipy_version,
                parameters=base_parameters,
                diagnostics={"solver_message": message},
                error=message,
            )

        return self._validate_candidate(
            model,
            names,
            result,
            candidate_status=SolverStatus.OPTIMAL,
            runtime_seconds=runtime,
            solver_name=solver_name,
            base_parameters=base_parameters,
        )


def ortools_version() -> str:
    try:
        return importlib.metadata.version("ortools")
    except importlib.metadata.PackageNotFoundError:
        return "unknown"
