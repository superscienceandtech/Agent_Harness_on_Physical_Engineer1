"""Independent, solver-agnostic constraint validation."""

from dataclasses import dataclass, field
import math
from typing import Mapping

from .model import OptimizationModel, VariableDomain
from .numeric import finite_number


@dataclass
class ValidationResult:
    valid: bool
    violations: list[str] = field(default_factory=list)
    residuals: dict[str, float] = field(default_factory=dict)
    objective_value: float | None = None


class IndependentValidator:
    def __init__(self, default_tolerance: float = 1e-7) -> None:
        finite_default = finite_number(default_tolerance, "Tolerance")
        if finite_default < 0:
            raise ValueError("Tolerance must be a finite, non-negative number")
        default_tolerance = finite_default
        self.default_tolerance = default_tolerance

    def validate(
        self,
        model: OptimizationModel,
        solution: Mapping[str, float],
        tolerance: float | None = None,
    ) -> ValidationResult:
        tol = self.default_tolerance if tolerance is None else tolerance
        try:
            tol = finite_number(tol, "Tolerance")
        except ValueError:
            return ValidationResult(
                False,
                ["Tolerance must be a finite, non-negative number"],
                {},
                None,
            )
        if tol < 0:
            return ValidationResult(
                False,
                ["Tolerance must be a finite, non-negative number"],
                {},
                None,
            )
        violations: list[str] = []
        residuals: dict[str, float] = {}

        if not isinstance(model, OptimizationModel):
            return ValidationResult(
                False,
                ["Model must be an OptimizationModel"],
                residuals,
                None,
            )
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
            try:
                value = finite_number(value, f"Variable '{name}'")
            except ValueError as exc:
                violations.append(str(exc))
                continue

            lower = variable.lower_bound
            upper = variable.upper_bound
            if upper is None and variable.domain == VariableDomain.BINARY:
                upper = 1.0

            lower_comparison = lower - tol
            upper_comparison = upper + tol if upper is not None else None
            if not math.isfinite(lower_comparison):
                violations.append(
                    f"Variable '{name}' lower-bound comparison is non-finite"
                )
            elif value < lower_comparison:
                residual = lower - value
                if not math.isfinite(residual):
                    violations.append(
                        f"Variable '{name}' lower-bound residual is non-finite"
                    )
                else:
                    residuals[f"{name}.lower"] = residual
                    violations.append(
                        f"Variable '{name}'={value} is below lower bound {lower}"
                    )
            if upper_comparison is not None:
                if not math.isfinite(upper_comparison):
                    violations.append(
                        f"Variable '{name}' upper-bound comparison is non-finite"
                    )
                elif value > upper_comparison:
                    residual = value - upper
                    if not math.isfinite(residual):
                        violations.append(
                            f"Variable '{name}' upper-bound residual is non-finite"
                        )
                    else:
                        residuals[f"{name}.upper"] = residual
                        violations.append(
                            f"Variable '{name}'={value} exceeds upper bound {upper}"
                        )
            integer_tolerance = tol
            if variable.domain == VariableDomain.INTEGER and abs(value - round(value)) > integer_tolerance:
                violations.append(f"Variable '{name}'={value} is not integer")
            binary_tolerance = tol
            if variable.domain == VariableDomain.BINARY and abs(value - round(value)) <= binary_tolerance:
                if abs(value) > binary_tolerance and abs(value - 1.0) > binary_tolerance:
                    violations.append(f"Binary variable '{name}'={value} is not 0 or 1")
            elif variable.domain == VariableDomain.BINARY:
                violations.append(f"Binary variable '{name}'={value} is not binary")

        for constraint in model.constraints:
            lhs = 0.0
            lhs_valid = True
            for name, coefficient in constraint.coefficients.items():
                term = float(coefficient) * float(solution.get(name, 0.0))
                if not math.isfinite(term):
                    violations.append(
                        f"Constraint '{constraint.name}' LHS multiplication is non-finite"
                    )
                    lhs_valid = False
                    break
                lhs = lhs + term
                if not math.isfinite(lhs):
                    violations.append(
                        f"Constraint '{constraint.name}' LHS accumulation is non-finite"
                    )
                    lhs_valid = False
                    break
            if not lhs_valid:
                continue
            if constraint.sense == "<=":
                residual = lhs - float(constraint.rhs)
                if not math.isfinite(residual):
                    violations.append(
                        f"Constraint '{constraint.name}' residual is non-finite"
                    )
                    continue
                residuals[constraint.name] = residual
                if residual > tol:
                    violations.append(
                        f"Constraint '{constraint.name}' violated: lhs={lhs}, rhs={constraint.rhs}"
                    )
            elif constraint.sense == ">=":
                residual = float(constraint.rhs) - lhs
                if not math.isfinite(residual):
                    violations.append(
                        f"Constraint '{constraint.name}' residual is non-finite"
                    )
                    continue
                residuals[constraint.name] = residual
                if residual > tol:
                    violations.append(
                        f"Constraint '{constraint.name}' violated: lhs={lhs}, rhs={constraint.rhs}"
                    )
            else:
                residual = lhs - float(constraint.rhs)
                if not math.isfinite(residual):
                    violations.append(
                        f"Constraint '{constraint.name}' residual is non-finite"
                    )
                    continue
                residuals[constraint.name] = residual
                if abs(residual) > tol:
                    violations.append(
                        f"Constraint '{constraint.name}' violated: lhs={lhs}, rhs={constraint.rhs}"
                    )

        objective_value: float | None = None
        if not violations:
            objective_value = float(model.objective.constant)
            if not math.isfinite(objective_value):
                violations.append("Objective value is non-finite")
                objective_value = None
            for name, coefficient in model.objective.coefficients.items():
                if objective_value is None:
                    break
                objective_term = float(coefficient) * float(solution[name])
                if not math.isfinite(objective_term):
                    violations.append(
                        f"Objective term for variable '{name}' is non-finite"
                    )
                    objective_value = None
                    break
                objective_value += objective_term
                if not math.isfinite(objective_value):
                    violations.append("Objective value accumulation is non-finite")
                    objective_value = None
                    break

        return ValidationResult(
            valid=not violations,
            violations=violations,
            residuals=residuals,
            objective_value=objective_value,
        )
