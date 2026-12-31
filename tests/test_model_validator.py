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


@pytest.mark.parametrize("bad_binary", [0.5, 1.5, -0.5])
def test_binary_values_outside_zero_one_are_rejected(bad_binary):
    model = OptimizationModel(
        name="binary",
        variables={"b": Variable("b", VariableDomain.BINARY, 0, 1)},
        objective=Objective({"b": 1.0}, "min"),
    )
    assert IndependentValidator().validate(model, {"b": bad_binary}).valid is False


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


def test_large_integer_above_float_safe_range_is_rejected():
    with pytest.raises(ValueError, match="exceeds safely representable"):
        Variable("x", lower_bound=9007199254740993)


def test_invalid_model_components_are_validation_errors():
    model = OptimizationModel(
        name="malformed",
        variables={"x": "not-a-variable"},
        constraints=["not-a-constraint"],
        objective="not-an-objective",
    )
    errors = model.validate_input()
    assert any("Variable 'x' must be a Variable" in error for error in errors)
    assert "Constraints must be" not in " ".join(errors)
    assert "Each constraint must be a Constraint" in errors
    assert "Objective must be an Objective" in errors


@pytest.mark.parametrize(
    ("rhs", "lhs"),
    [
        (1.0, 1.5),
        (1_000_000_000_000.0, 1_000_000_000_050.0),
    ],
)
def test_independent_constraint_acceptance_is_absolute(rhs, lhs):
    model = OptimizationModel(
        name="constraint_scale",
        variables={"x": Variable("x", lower_bound=0.0)},
        constraints=[
            Constraint(
                "large" if rhs > 1_000 else "small",
                {"x": 1.0},
                "<=",
                rhs,
            )
        ],
        objective=Objective({"x": 1.0}, "min"),
    )
    result = IndependentValidator(1e-7).validate(model, {"x": lhs})
    assert not result.valid


def test_constraint_lhs_accumulation_overflow_is_rejected():
    model = OptimizationModel(
        name="lhs-accumulation-overflow",
        variables={
            "x": Variable("x", lower_bound=0.0, upper_bound=1e308),
            "y": Variable("y", lower_bound=0.0, upper_bound=1e308),
        },
        constraints=[
            Constraint("overflow", {"x": 1e308, "y": 1e308}, "<=", 1e308),
        ],
        objective=Objective({}, "min"),
    )
    result = IndependentValidator().validate(model, {"x": 1.0, "y": 1.0})
    assert result.valid is False
    assert any(
        "LHS accumulation is non-finite" in message
        for message in result.violations
    )


def test_objective_accumulation_overflow_is_rejected():
    model = OptimizationModel(
        name="objective-accumulation-overflow",
        variables={
            "x": Variable("x", lower_bound=0.0, upper_bound=1.0),
        },
        objective=Objective({"x": 1e308}, "min", constant=1e308),
    )
    result = IndependentValidator().validate(model, {"x": 1.0})
    assert result.valid is False
    assert any(
        "Objective value accumulation is non-finite" in message
        for message in result.violations
    )


def test_variable_upper_bound_comparison_overflow_is_rejected():
    model = OptimizationModel(
        name="bound-comparison-overflow",
        variables={
            "x": Variable("x", lower_bound=0.0, upper_bound=1e308),
        },
        objective=Objective({"x": 1.0}, "min"),
    )
    result = IndependentValidator(1e308).validate(model, {"x": 1e308})
    assert result.valid is False
    assert any(
        "upper-bound comparison is non-finite" in message
        for message in result.violations
    )


def test_constraint_multiplication_overflow_is_rejected():
    model = OptimizationModel(
        name="lhs-multiplication-overflow",
        variables={
            "x": Variable("x", lower_bound=0.0, upper_bound=1e308),
        },
        constraints=[
            Constraint("overflow", {"x": 1e308}, "<=", 1e308),
        ],
        objective=Objective({"x": 1.0}, "min"),
    )
    result = IndependentValidator().validate(model, {"x": 1e308})
    assert not result.valid
    assert any("LHS multiplication is non-finite" in item for item in result.violations)


def test_constraint_residual_overflow_is_rejected_when_residual_is_infinite():
    model = OptimizationModel(
        name="residual-overflow",
        variables={
            "x": Variable("x", lower_bound=-1e308, upper_bound=1e308),
        },
        constraints=[
            Constraint("overflow", {"x": 1.0}, "<=", 1e308),
        ],
        objective=Objective({"x": 1.0}, "min"),
    )
    result = IndependentValidator().validate(model, {"x": -1e308})
    assert not result.valid
    assert any("residual is non-finite" in item for item in result.violations)


def test_objective_overflow_is_rejected():
    model = OptimizationModel(
        name="objective-overflow",
        variables={
            "x": Variable("x", lower_bound=0.0, upper_bound=1e308),
        },
        objective=Objective({"x": 2.0}, "min"),
    )
    result = IndependentValidator().validate(model, {"x": 1e308})
    assert not result.valid
    assert any("Objective" in item and "non-finite" in item for item in result.violations)


def test_valid_string_and_enum_domains_are_accepted():
    string_domain = Variable("string-domain", domain="continuous")
    enum_domain = Variable("enum-domain", domain=VariableDomain.INTEGER)
    assert string_domain.domain == VariableDomain.CONTINUOUS
    assert enum_domain.domain == VariableDomain.INTEGER


@pytest.mark.parametrize("bad_domain", ["not-a-domain", 1, object()])
def test_invalid_variable_domains_are_rejected_safely(bad_domain):
    with pytest.raises(ValueError, match="Variable domain"):
        Variable("bad-domain", domain=bad_domain)
