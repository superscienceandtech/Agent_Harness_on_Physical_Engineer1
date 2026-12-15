"""Synthetic examples for development and demonstration."""

from .model import Constraint, Objective, OptimizationModel, Variable, VariableDomain


def beam_selection_example() -> OptimizationModel:
    """Choose a continuous width and height with a synthetic cost model."""
    return OptimizationModel(
        name="synthetic_beam_selection",
        variables={
            "width": Variable("width", lower_bound=0.1, upper_bound=2.0),
            "height": Variable("height", lower_bound=0.1, upper_bound=3.0),
        },
        constraints=[
            Constraint("section_capacity", {"width": 2.0, "height": 1.0}, ">=", 2.0),
            Constraint("height_limit", {"height": 1.0}, "<=", 2.5),
        ],
        objective=Objective({"width": 4.0, "height": 7.0}, "min"),
    )


def worker_assignment_example() -> dict[str, list[list[float]]]:
    return {
        "costs": [
            [4.0, 1.0, 3.0],
            [2.0, 0.0, 5.0],
            [3.0, 2.0, 2.0],
        ]
    }


def infeasible_example() -> OptimizationModel:
    return OptimizationModel(
        name="synthetic_infeasible",
        variables={"x": Variable("x", lower_bound=0.0, upper_bound=1.0)},
        constraints=[
            Constraint("at_least_two", {"x": 1.0}, ">=", 2.0),
        ],
        objective=Objective({"x": 1.0}, "min"),
    )
