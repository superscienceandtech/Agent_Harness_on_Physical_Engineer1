"""Optimization model data structures."""

from dataclasses import dataclass, field
from enum import Enum
import math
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
        if isinstance(self.lower_bound, bool) or not isinstance(self.lower_bound, (int, float)):
            raise ValueError("Variable lower_bound must be numeric")
        if not math.isfinite(float(self.lower_bound)):
            raise ValueError("Variable lower_bound must be finite")
        if self.upper_bound is not None:
            if isinstance(self.upper_bound, bool) or not isinstance(self.upper_bound, (int, float)):
                raise ValueError("Variable upper_bound must be numeric")
            if not math.isfinite(float(self.upper_bound)):
                raise ValueError("Variable upper_bound must be finite")
            if self.upper_bound < self.lower_bound:
                raise ValueError("Variable upper_bound cannot be below lower_bound")
        if self.domain not in VariableDomain:
            raise ValueError("Variable domain must be continuous, integer, or binary")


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
        if isinstance(self.rhs, bool) or not isinstance(self.rhs, (int, float)):
            raise ValueError("Constraint rhs must be numeric")
        if not math.isfinite(float(self.rhs)):
            raise ValueError("Constraint rhs must be finite")
        for name, coefficient in self.coefficients.items():
            if not isinstance(name, str) or not name:
                raise ValueError("Constraint coefficient names must be non-empty strings")
            if isinstance(coefficient, bool) or not isinstance(coefficient, (int, float)):
                raise ValueError("Constraint coefficients must be numeric")
            if not math.isfinite(float(coefficient)):
                raise ValueError("Constraint coefficients must be finite")


@dataclass(frozen=True)
class Objective:
    coefficients: Mapping[str, float]
    sense: str = "min"
    constant: float = 0.0

    def __post_init__(self) -> None:
        if self.sense not in ("min", "max"):
            raise ValueError("Objective sense must be 'min' or 'max'")
        if isinstance(self.constant, bool) or not isinstance(self.constant, (int, float)):
            raise ValueError("Objective constant must be numeric")
        if not math.isfinite(float(self.constant)):
            raise ValueError("Objective constant must be finite")
        for name, coefficient in self.coefficients.items():
            if not isinstance(name, str) or not name:
                raise ValueError("Objective coefficient names must be non-empty strings")
            if isinstance(coefficient, bool) or not isinstance(coefficient, (int, float)):
                raise ValueError("Objective coefficients must be numeric")
            if not math.isfinite(float(coefficient)):
                raise ValueError("Objective coefficients must be finite")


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
            if not isinstance(variable_name, str) or not variable_name:
                errors.append("Variable names must be non-empty strings")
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
