"""Public API for PLE constraint optimization."""

from .model import Constraint, Objective, Variable, VariableDomain, OptimizationModel
from .validator import IndependentValidator, ValidationResult
from .solver import OptimizationEngine
from .result import SolverStatus, SolverResult
from .cp_sat import solve_assignment, solve_resource_allocation, solve_single_machine_schedule
from .integration import IntegrationAdapter, model_from_dict

__all__ = [
    "Constraint",
    "Objective",
    "Variable",
    "VariableDomain",
    "OptimizationModel",
    "IndependentValidator",
    "ValidationResult",
    "OptimizationEngine",
    "SolverStatus",
    "SolverResult",
    "IntegrationAdapter",
    "model_from_dict",
    "solve_assignment",
    "solve_resource_allocation",
    "solve_single_machine_schedule",
]
