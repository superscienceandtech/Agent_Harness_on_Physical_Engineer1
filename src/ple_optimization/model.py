"""Optimization model data structures."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping

from .numeric import finite_number


class VariableDomain(str, Enum):
    CONTINUOUS = "continuous"
    INTEGER = "integer"
    BINARY = "binary"


@dataclass(frozen=True)
class Variable:
    name: str
    domain: VariableDomain = VariableDomain.CONTINUOUS
    lower_bound: float = 0.0
    upper_bound: float | None = None

    def __post_init__(self) -> None:
        if not self.name or not isinstance(self.name, str):
            raise ValueError("Variable name must be a non-empty string")
        if isinstance(self.domain, str):
            try:
                object.__setattr__(self, "domain", VariableDomain(self.domain))
            except ValueError as exc:
                raise ValueError(
                    "Variable domain must be continuous, integer, or binary"
                ) from exc
        elif not isinstance(self.domain, VariableDomain):
            raise ValueError("Variable domain must be continuous, integer, or binary")
        finite_number(self.lower_bound, "Variable lower_bound")
        if self.upper_bound is not None:
            finite_number(self.upper_bound, "Variable upper_bound")
            if self.upper_bound < self.lower_bound:
                raise ValueError("Variable upper_bound cannot be below lower_bound")


@dataclass(frozen=True)
class Constraint:
    name: str
    coefficients: Mapping[str, float]
    sense: str
    rhs: float

    def __post_init__(self) -> None:
        if not self.name or not isinstance(self.name, str):
            raise ValueError("Constraint name must be a non-empty string")
        if self.sense not in ("<=", "=", ">="):
            raise ValueError("Constraint sense must be <=, =, or >=")
        finite_number(self.rhs, "Constraint rhs")
        if not isinstance(self.coefficients, Mapping):
            raise ValueError("Constraint coefficients must be a mapping")
        for name, coefficient in self.coefficients.items():
            if not isinstance(name, str) or not name:
                raise ValueError("Constraint coefficient names must be non-empty strings")
            finite_number(coefficient, f"Constraint coefficient '{name}'")


@dataclass(frozen=True)
class Objective:
    coefficients: Mapping[str, float]
    sense: str = "min"
    constant: float = 0.0

    def __post_init__(self) -> None:
        if self.sense not in ("min", "max"):
            raise ValueError("Objective sense must be 'min' or 'max'")
        finite_number(self.constant, "Objective constant")
        if not isinstance(self.coefficients, Mapping):
            raise ValueError("Objective coefficients must be a mapping")
        for name, coefficient in self.coefficients.items():
            if not isinstance(name, str) or not name:
                raise ValueError("Objective coefficient names must be non-empty strings")
            finite_number(coefficient, f"Objective coefficient '{name}'")


@dataclass
class OptimizationModel:
    name: str
    variables: dict[str, Variable] = field(default_factory=dict)
    constraints: list[Constraint] = field(default_factory=list)
    objective: Objective = field(default_factory=lambda: Objective({}))

    def validate_input(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.name, str) or not self.name:
            errors.append("Model name is required")
        if not isinstance(self.variables, dict):
            errors.append("Variables must be an object")
            self_variables: dict = {}
        else:
            self_variables = self.variables
        if not isinstance(self.constraints, list):
            errors.append("Constraints must be a list")
            self_constraints: list = []
        else:
            self_constraints = self.constraints
        if not isinstance(self.objective, Objective):
            errors.append("Objective must be an Objective")
        if not self_variables:
            errors.append("At least one decision variable is required")

        for variable_name, variable in self_variables.items():
            if not isinstance(variable_name, str) or not variable_name:
                errors.append("Variable names must be non-empty strings")
            if not isinstance(variable, Variable):
                errors.append(
                    f"Variable '{variable_name}' must be a Variable"
                )
                continue
            if not isinstance(variable.domain, VariableDomain):
                errors.append(
                    f"Variable '{variable_name}' has invalid domain"
                )
                continue
            if variable.name != variable_name:
                errors.append(
                    f"Variable key '{variable_name}' does not match variable name '{variable.name}'"
                )
            if variable.domain == VariableDomain.BINARY:
                if variable.lower_bound < 0 or (
                    variable.upper_bound is not None
                    and (variable.upper_bound > 1 or variable.upper_bound < 0)
                ):
                    errors.append(f"Binary variable '{variable_name}' has incompatible bounds")
        for constraint in self_constraints:
            if not isinstance(constraint, Constraint):
                errors.append("Each constraint must be a Constraint")
                continue
            if not isinstance(constraint.coefficients, Mapping):
                errors.append(
                    f"Constraint '{constraint.name}' coefficients must be a mapping"
                )
                continue
            for name, coefficient in constraint.coefficients.items():
                if name not in self_variables:
                    errors.append(
                        f"Constraint '{constraint.name}' references unknown variable '{name}'"
                    )
                try:
                    finite_number(coefficient, f"Constraint coefficient '{name}'")
                except ValueError:
                    errors.append(
                        f"Constraint '{constraint.name}' coefficient '{name}' is not numeric"
                    )
        if isinstance(self.objective, Objective):
            if not isinstance(self.objective.coefficients, Mapping):
                errors.append("Objective coefficients must be a mapping")
            else:
                for name, coefficient in self.objective.coefficients.items():
                    if name not in self_variables:
                        errors.append(f"Objective references unknown variable '{name}'")
                    try:
                        finite_number(coefficient, f"Objective coefficient '{name}'")
                    except ValueError:
                        errors.append(f"Objective coefficient '{name}' is not numeric")
        return errors
