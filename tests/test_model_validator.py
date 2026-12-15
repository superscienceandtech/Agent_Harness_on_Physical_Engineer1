import pytest
import math

from ple_optimization.model import (
    Constraint,
    Objective,
    OptimizationModel,
    Variable,
    VariableDomain,
)
from ple_optimization.validator import IndependentValidator


def sample_model() -> OptimizationModel:
    return OptimizationModel(
        name="two_variable",
        variables={
            "x": Variable("x", lower_bound=0.0, upper_bound=10.0),
            "y": Variable("y", lower_bound=0.0, upper_bound=10.0),
        },
        constraints=[
            Constraint("minimum", {"x": 1.0, "y": 1.0}, ">=", 5.0),
            Constraint("maximum", {"x": 2.0, "y": 1.0}, "<=", 12.0),
        ],
        objective=Objective({"x": 1.0, "y": 3.0}, "min", 2.0),
    )


def test_valid_solution_and_independent_objective():
    result = IndependentValidator().validate(sample_model(), {"x": 4.0, "y": 1.0})
    assert result.valid
    assert result.objective_value == pytest.approx(9.0)


def test_constraint_violation_is_rejected():
    result = IndependentValidator().validate(sample_model(), {"x": 1.0, "y": 1.0})
    assert not result.valid
    assert "minimum" in " ".join(result.violations)
    assert "minimum" in result.residuals


def test_upper_bound_violation_is_rejected():
    result = IndependentValidator().validate(sample_model(), {"x": 11.0, "y": 0.0})
    assert not result.valid
    assert any("upper bound" in violation for violation in result.violations)


def test_missing_variable_is_rejected():
    result = IndependentValidator().validate(sample_model(), {"x": 4.0})
    assert not result.valid
    assert "Missing solution variables" in " ".join(result.violations)


def test_nan_is_rejected():
    result = IndependentValidator().validate(sample_model(), {"x": float("nan"), "y": 1.0})
    assert not result.valid
    assert any("finite" in violation for violation in result.violations)


def test_integer_and_binary_domains():
    model = OptimizationModel(
        name="domains",
        variables={
            "i": Variable("i", VariableDomain.INTEGER, 0, 10),
            "b": Variable("b", VariableDomain.BINARY, 0, 1),
        },
        objective=Objective({"i": 1.0, "b": 1.0}, "min"),
    )
    assert IndependentValidator().validate(model, {"i": 2.5, "b": 1}).valid is False
    assert IndependentValidator().validate(model, {"i": 2, "b": 1}).valid


def test_empty_model_is_invalid():
    model = OptimizationModel(name="empty")
    assert "At least one decision variable is required" in model.validate_input()


def test_unknown_variable_in_constraint_is_invalid():
    model = OptimizationModel(
        name="unknown",
        variables={"x": Variable("x")},
        constraints=[Constraint("bad", {"z": 1.0}, "<=", 5.0)],
    )
    assert any("unknown variable 'z'" in error for error in model.validate_input())


def test_binary_value_must_be_zero_or_one():
    model = OptimizationModel(
        name="binary",
        variables={"b": Variable("b", VariableDomain.BINARY, 0, 1)},
        objective=Objective({"b": 1.0}, "min"),
    )
    assert IndependentValidator().validate(model, {"b": 0.5}).valid is False


def test_extra_solution_variable_is_rejected():
    result = IndependentValidator().validate(
        sample_model(),
        {"x": 4.0, "y": 1.0, "unexpected": 1.0},
    )
    assert not result.valid
    assert any("Unexpected solution variables" in item for item in result.violations)


def test_negative_and_nonfinite_tolerances_are_rejected():
    with pytest.raises(ValueError):
        IndependentValidator(-1e-7)
    result = IndependentValidator().validate(
        sample_model(),
        {"x": 4.0, "y": 1.0},
        tolerance=math.inf,
    )
    assert not result.valid


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf"), True])
def test_nonfinite_or_boolean_bounds_are_rejected(bad):
    with pytest.raises(ValueError):
        Variable("x", lower_bound=bad)
