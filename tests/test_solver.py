import pytest
from types import SimpleNamespace

from ple_optimization.model import (
    Constraint,
    Objective,
    OptimizationModel,
    Variable,
    VariableDomain,
)
from ple_optimization.result import SolverStatus
from ple_optimization.solver import OptimizationEngine


def test_known_continuous_optimum():
    model = OptimizationModel(
        name="continuous",
        variables={
            "x": Variable("x", lower_bound=0.0),
            "y": Variable("y", lower_bound=0.0),
        },
        constraints=[
            Constraint("total", {"x": 1.0, "y": 1.0}, ">=", 5.0),
            Constraint("ratio", {"x": 2.0, "y": 1.0}, "<=", 12.0),
        ],
        objective=Objective({"x": 1.0, "y": 3.0}, "min", 2.0),
    )
    result = OptimizationEngine().solve(model)
    assert result.status == SolverStatus.OPTIMAL
    assert result.variables["x"] == pytest.approx(5.0, abs=1e-6)
    assert result.variables["y"] == pytest.approx(0.0, abs=1e-6)
    assert result.objective_value == pytest.approx(7.0, abs=1e-6)
    assert result.independent_validation["valid"] is True


def test_known_integer_optimum():
    model = OptimizationModel(
        name="knapsack",
        variables={
            "a": Variable("a", VariableDomain.INTEGER, 0, 4),
            "b": Variable("b", VariableDomain.INTEGER, 0, 4),
        },
        constraints=[Constraint("capacity", {"a": 2.0, "b": 3.0}, "<=", 7.0)],
        objective=Objective({"a": 5.0, "b": 4.0}, "max"),
    )
    result = OptimizationEngine().solve(model)
    assert result.status == SolverStatus.OPTIMAL
    assert result.variables["a"] == pytest.approx(3.0)
    assert result.variables["b"] == pytest.approx(0.0)
    assert result.objective_value == pytest.approx(15.0)


def test_binary_selection():
    model = OptimizationModel(
        name="binary",
        variables={
            "a": Variable("a", VariableDomain.BINARY, 0, 1),
            "b": Variable("b", VariableDomain.BINARY, 0, 1),
        },
        constraints=[Constraint("one", {"a": 1.0, "b": 1.0}, "=", 1.0)],
        objective=Objective({"a": 3.0, "b": 1.0}, "min"),
    )
    result = OptimizationEngine().solve(model)
    assert result.status == SolverStatus.OPTIMAL
    assert result.variables == pytest.approx({"a": 0.0, "b": 1.0})
    assert result.objective_value == pytest.approx(1.0)


def test_infeasible_model():
    model = OptimizationModel(
        name="infeasible",
        variables={"x": Variable("x", lower_bound=0.0, upper_bound=1.0)},
        constraints=[Constraint("too_high", {"x": 1.0}, ">=", 2.0)],
        objective=Objective({"x": 1.0}, "min"),
    )
    result = OptimizationEngine().solve(model)
    assert result.status == SolverStatus.INFEASIBLE
    assert not result.is_success()


def test_unbounded_model():
    model = OptimizationModel(
        name="unbounded",
        variables={"x": Variable("x", lower_bound=0.0)},
        objective=Objective({"x": -1.0}, "min"),
    )
    result = OptimizationEngine().solve(model)
    assert result.status == SolverStatus.UNBOUNDED
    assert not result.is_success()


def test_invalid_empty_model():
    result = OptimizationEngine().solve(OptimizationModel(name="empty"))
    assert result.status == SolverStatus.INVALID_INPUT
    assert not result.is_success()


def test_invalid_timeout():
    model = OptimizationModel(
        name="timeout",
        variables={"x": Variable("x", lower_bound=0.0)},
        objective=Objective({"x": 1.0}, "min"),
    )
    result = OptimizationEngine().solve(model, timeout_seconds=-1)
    assert result.status == SolverStatus.INVALID_INPUT


def test_unknown_variable_is_invalid():
    model = OptimizationModel(
        name="bad",
        variables={"x": Variable("x")},
        constraints=[Constraint("bad", {"z": 1.0}, "<=", 10.0)],
        objective=Objective({"x": 1.0}, "min"),
    )
    result = OptimizationEngine().solve(model)
    assert result.status == SolverStatus.INVALID_INPUT


@pytest.mark.parametrize(
    ("scipy_status", "expected_status"),
    [
        (1, SolverStatus.UNKNOWN),
        (2, SolverStatus.INFEASIBLE),
        (3, SolverStatus.UNBOUNDED),
        (4, SolverStatus.UNKNOWN),
    ],
)
def test_scipy_status_mapping(monkeypatch, scipy_status, expected_status):
    import ple_optimization.solver as solver_module

    model = OptimizationModel(
        name="mock_status",
        variables={"x": Variable("x", lower_bound=0)},
        objective=Objective({"x": 1.0}, "min"),
    )
    mock_result = SimpleNamespace(
        success=False,
        status=scipy_status,
        message="mock solver status",
    )
    monkeypatch.setattr(solver_module, "linprog", lambda **kwargs: mock_result)

    result = OptimizationEngine().solve(model)
    assert result.status == expected_status


@pytest.mark.parametrize(
    ("message", "expected_status"),
    [
        ("Time limit reached.", SolverStatus.TIMEOUT),
        ("Iteration limit reached.", SolverStatus.UNKNOWN),
        ("Node limit reached.", SolverStatus.UNKNOWN),
        ("Solver reached a limit.", SolverStatus.UNKNOWN),
    ],
)
def test_status_one_limit_messages_without_incumbent(
    monkeypatch,
    message,
    expected_status,
):
    import ple_optimization.solver as solver_module

    model = OptimizationModel(
        name="limited",
        variables={"x": Variable("x", lower_bound=0, upper_bound=10)},
        objective=Objective({"x": 1.0}, "min"),
    )
    mock_result = SimpleNamespace(
        success=False,
        status=1,
        message=message,
        x=None,
    )
    monkeypatch.setattr(solver_module, "linprog", lambda **kwargs: mock_result)

    result = OptimizationEngine().solve(model)
    assert result.status == expected_status


def test_valid_status_one_incumbent_is_feasible(monkeypatch):
    import ple_optimization.solver as solver_module

    model = OptimizationModel(
        name="incumbent",
        variables={"x": Variable("x", lower_bound=0, upper_bound=10)},
        objective=Objective({"x": 3.0}, "min", 2.0),
    )
    mock_result = SimpleNamespace(
        success=False,
        status=1,
        message="Time limit reached.",
        x=[4.0],
    )
    monkeypatch.setattr(solver_module, "linprog", lambda **kwargs: mock_result)

    result = OptimizationEngine().solve(model)
    assert result.status == SolverStatus.FEASIBLE
    assert result.objective_value == pytest.approx(14.0)
    assert result.independent_validation["valid"] is True
    assert result.independent_validation["objective_value"] == pytest.approx(14.0)


def test_invalid_status_one_incumbent_is_rejected(monkeypatch):
    import ple_optimization.solver as solver_module

    model = OptimizationModel(
        name="invalid-incumbent",
        variables={"x": Variable("x", lower_bound=0, upper_bound=1)},
        objective=Objective({"x": 1.0}, "min"),
    )
    mock_result = SimpleNamespace(
        success=False,
        status=1,
        message="Node limit reached.",
        x=[2.0],
    )
    monkeypatch.setattr(solver_module, "linprog", lambda **kwargs: mock_result)

    result = OptimizationEngine().solve(model)
    assert result.status == SolverStatus.UNKNOWN
    assert result.independent_validation["valid"] is False
    assert "Independent validation failed" in result.error


@pytest.mark.parametrize("invalid_value", [float("nan"), float("inf")])
def test_status_one_nonfinite_incumbent_is_rejected(monkeypatch, invalid_value):
    import ple_optimization.solver as solver_module

    model = OptimizationModel(
        name="nonfinite-incumbent",
        variables={"x": Variable("x", lower_bound=0, upper_bound=1)},
        objective=Objective({"x": 1.0}, "min"),
    )
    mock_result = SimpleNamespace(
        success=False,
        status=1,
        message="Time limit reached.",
        x=[invalid_value],
    )
    monkeypatch.setattr(solver_module, "linprog", lambda **kwargs: mock_result)

    result = OptimizationEngine().solve(model)
    assert result.status == SolverStatus.UNKNOWN
    assert result.status != SolverStatus.FEASIBLE
    assert result.independent_validation["valid"] is False
    assert "Independent validation failed" in result.error


def test_status_one_incumbent_with_incorrect_value_count_is_rejected(monkeypatch):
    import ple_optimization.solver as solver_module

    model = OptimizationModel(
        name="wrong-candidate-length",
        variables={"x": Variable("x", lower_bound=0, upper_bound=1)},
        objective=Objective({"x": 1.0}, "min"),
    )
    mock_result = SimpleNamespace(
        success=False,
        status=1,
        message="Time limit reached.",
        x=[0.5, 0.25],
    )
    monkeypatch.setattr(solver_module, "linprog", lambda **kwargs: mock_result)

    result = OptimizationEngine().solve(model)
    assert result.status == SolverStatus.UNKNOWN
    assert "2 candidate values; expected 1" in result.error


def test_solver_feasibility_tolerance_is_separate_from_validation():
    engine = OptimizationEngine(
        tolerance=1e-8,
        solver_feasibility_tolerance=1e-6,
    )
    assert engine.tolerance == 1e-8
    assert engine.solver_feasibility_tolerance == 1e-6


@pytest.mark.parametrize("timeout", [True, "30", float("nan"), float("inf"), 0, -1])
def test_malformed_direct_engine_timeout_is_invalid_input(timeout):
    model = OptimizationModel(
        name="timeout",
        variables={"x": Variable("x", lower_bound=0.0)},
        objective=Objective({"x": 1.0}, "min"),
    )
    result = OptimizationEngine().solve(model, timeout_seconds=timeout)
    assert result.status == SolverStatus.INVALID_INPUT


def test_direct_engine_rejects_non_model_input():
    result = OptimizationEngine().solve({"not": "a model"})
    assert result.status == SolverStatus.INVALID_INPUT


@pytest.mark.parametrize("tolerance", [0, 1e-11, -1e-7])
def test_solver_rejects_below_minimum_highs_feasibility_tolerance(tolerance):
    with pytest.raises(ValueError, match="at least"):
        OptimizationEngine(solver_feasibility_tolerance=tolerance)


@pytest.mark.parametrize("tolerance", [1e-10, 1e-7, 1e-1])
def test_solver_accepts_supported_highs_feasibility_tolerance(tolerance):
    engine = OptimizationEngine(solver_feasibility_tolerance=tolerance)
    assert engine.solver_feasibility_tolerance == tolerance


def test_solver_rejects_above_maximum_highs_feasibility_tolerance():
    with pytest.raises(ValueError, match="at most"):
        OptimizationEngine(solver_feasibility_tolerance=1e-1 + 1e-4)


def test_zero_independent_validation_tolerance_is_accepted():
    engine = OptimizationEngine(tolerance=0)
    assert engine.tolerance == 0


@pytest.mark.parametrize("tolerance", [1e-11, 1e-12])
def test_below_highs_range_independent_validation_tolerance_is_accepted(tolerance):
    engine = OptimizationEngine(tolerance=tolerance)
    assert engine.tolerance == tolerance
    assert engine.solver_feasibility_tolerance == 1e-10


@pytest.mark.parametrize(
    ("tolerance", "expected"),
    [
        (0, 1e-10),
        (1e-9, 1e-9),
        (1.0, 1e-1),
    ],
)
def test_derived_solver_tolerance_is_clamped_to_highs_range(tolerance, expected):
    engine = OptimizationEngine(tolerance=tolerance)
    assert engine.solver_feasibility_tolerance == expected
