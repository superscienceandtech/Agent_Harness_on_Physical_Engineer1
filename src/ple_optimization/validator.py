"""Independent, solver-agnostic constraint validation."""

from dataclasses import dataclass, field
import math
from typing import Mapping

from .model import OptimizationModel, VariableDomain


@dataclass
class ValidationResult:
    valid: bool
    violations: list[str] = field(default_factory=list)
    residuals: dict[str, float] = field(default_factory=dict)
    objective_value: float | None = None


class IndependentValidator:
    def __init__(self, default_tolerance: float = 1e-7) -> None:
        if (
            isinstance(default_tolerance, bool)
            or not isinstance(default_tolerance, (int, float))
            or not math.isfinite(float(default_tolerance))
            or default_tolerance < 0
        ):
            raise ValueError("Tolerance must be a finite, non-negative number")
        self.default_tolerance = default_tolerance

    def validate(
        self,
        model: OptimizationModel,
        solution: Mapping[str, float],
        tolerance: float | None = None,
    ) -> ValidationResult:
        tol = self.default_tolerance if tolerance is None else tolerance
        if (
            isinstance(tol, bool)
            or not isinstance(tol, (int, float))
            or not math.isfinite(float(tol))
            or tol < 0
        ):
            return ValidationResult(
                False,
                ["Tolerance must be a finite, non-negative number"],
                {},
                None,
            )
        violations: list[str] = []
        residuals: dict[str, float] = {}

        input_errors = model.validate_input()
        violations.extend(input_errors)
        if input_errors:
            return ValidationResult(False, violations, residuals, None)

        if not isinstance(solution, Mapping):
            return ValidationResult(False, ["Solution must be a mapping"], residuals, None)

        missing = [name for name in model.variables if name not in solution]
        if missing:
            violations.append("Missing solution variables: " + ", ".join(sorted(missing)))
            return ValidationResult(False, violations, residuals, None)
        unexpected = [name for name in solution if name not in model.variables]
        if unexpected:
            violations.append(
                "Unexpected solution variables: " + ", ".join(sorted(unexpected))
            )

        for name, variable in model.variables.items():
            value = solution[name]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                violations.append(f"Variable '{name}' must be numeric")
                continue
            if not math.isfinite(float(value)):
                violations.append(f"Variable '{name}' must be finite")
                continue

            lower = variable.lower_bound
            upper = variable.upper_bound
            if upper is None and variable.domain == VariableDomain.BINARY:
                upper = 1.0

            if value < lower - tol:
                residual = lower - value
                residuals[f"{name}.lower"] = residual
                violations.append(
                    f"Variable '{name}'={value} is below lower bound {lower}"
                )
            if upper is not None and value > upper + tol:
                residual = value - upper
                residuals[f"{name}.upper"] = residual
                violations.append(
                    f"Variable '{name}'={value} exceeds upper bound {upper}"
                )
            if variable.domain == VariableDomain.INTEGER and abs(value - round(value)) > tol:
                violations.append(f"Variable '{name}'={value} is not integer")
            if variable.domain == VariableDomain.BINARY and abs(value - round(value)) <= tol:
                if abs(value) > tol and abs(value - 1.0) > tol:
                    violations.append(f"Binary variable '{name}'={value} is not 0 or 1")
            elif variable.domain == VariableDomain.BINARY:
                violations.append(f"Binary variable '{name}'={value} is not binary")

        for constraint in model.constraints:
            lhs = sum(
                float(coefficient) * float(solution.get(name, 0.0))
                for name, coefficient in constraint.coefficients.items()
            )
            if constraint.sense == "<=":
                residual = lhs - float(constraint.rhs)
                residuals[constraint.name] = residual
                if residual > tol:
                    violations.append(
                        f"Constraint '{constraint.name}' violated: lhs={lhs}, rhs={constraint.rhs}"
                    )
            elif constraint.sense == ">=":
                residual = float(constraint.rhs) - lhs
                residuals[constraint.name] = residual
                if residual > tol:
                    violations.append(
                        f"Constraint '{constraint.name}' violated: lhs={lhs}, rhs={constraint.rhs}"
                    )
            else:
                residual = lhs - float(constraint.rhs)
                residuals[constraint.name] = residual
                if abs(residual) > tol:
                    violations.append(
                        f"Constraint '{constraint.name}' violated: lhs={lhs}, rhs={constraint.rhs}"
                    )

        objective_value: float | None = None
        if not violations:
            objective_value = float(model.objective.constant)
            for name, coefficient in model.objective.coefficients.items():
                objective_value += float(coefficient) * float(solution[name])

        return ValidationResult(
            valid=not violations,
            violations=violations,
            residuals=residuals,
            objective_value=objective_value,
        )
