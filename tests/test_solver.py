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
        (1, SolverStatus.TIMEOUT),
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
