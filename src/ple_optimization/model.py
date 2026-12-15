"""Optimization model data structures."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping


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
        if not isinstance(self.lower_bound, (int, float)):
            raise ValueError("Variable lower_bound must be numeric")
        if isinstance(self.lower_bound, float) and self.lower_bound != self.lower_bound:
            raise ValueError("Variable lower_bound cannot be NaN")
        if self.upper_bound is not None:
            if not isinstance(self.upper_bound, (int, float)):
                raise ValueError("Variable upper_bound must be numeric")
            if isinstance(self.upper_bound, float) and self.upper_bound != self.upper_bound:
                raise ValueError("Variable upper_bound cannot be NaN")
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
        if not isinstance(self.rhs, (int, float)):
            raise ValueError("Constraint rhs must be numeric")


@dataclass(frozen=True)
class Objective:
    coefficients: Mapping[str, float]
    sense: str = "min"
    constant: float = 0.0

    def __post_init__(self) -> None:
        if self.sense not in ("min", "max"):
            raise ValueError("Objective sense must be 'min' or 'max'")
        if not isinstance(self.constant, (int, float)):
            raise ValueError("Objective constant must be numeric")


@dataclass
class OptimizationModel:
    name: str
    variables: dict[str, Variable] = field(default_factory=dict)
    constraints: list[Constraint] = field(default_factory=list)
    objective: Objective = field(default_factory=lambda: Objective({}))

    def validate_input(self) -> list[str]:
        errors: list[str] = []
        if not self.name:
            errors.append("Model name is required")
        if not self.variables:
            errors.append("At least one decision variable is required")

        for variable_name, variable in self.variables.items():
            if variable.name != variable_name:
                errors.append(
                    f"Variable key '{variable_name}' does not match variable name '{variable.name}'"
                )
            if variable.domain == VariableDomain.BINARY:
                if variable.lower_bound > 1 or (
                    variable.upper_bound is not None and variable.upper_bound < 0
                ):
                    errors.append(f"Binary variable '{variable_name}' has incompatible bounds")
        for constraint in self.constraints:
            for name, coefficient in constraint.coefficients.items():
                if name not in self.variables:
                    errors.append(
                        f"Constraint '{constraint.name}' references unknown variable '{name}'"
                    )
                if not isinstance(coefficient, (int, float)):
                    errors.append(
                        f"Constraint '{constraint.name}' coefficient '{name}' is not numeric"
                    )
        for name, coefficient in self.objective.coefficients.items():
            if name not in self.variables:
                errors.append(f"Objective references unknown variable '{name}'")
            if not isinstance(coefficient, (int, float)):
                errors.append(f"Objective coefficient '{name}' is not numeric")
        return errors
