import pytest
from types import SimpleNamespace

from ortools.sat.python import cp_model

from ple_optimization.cp_sat import (
    _map_cp_status,
    solve_assignment,
    solve_resource_allocation,
    solve_single_machine_schedule,
)
from ple_optimization.result import SolverStatus


def test_assignment_known_optimum():
    result = solve_assignment(
        [
            [4.0, 1.0, 3.0],
            [2.0, 0.0, 5.0],
            [3.0, 2.0, 2.0],
        ]
    )
    assert result.status == SolverStatus.OPTIMAL
    assert result.objective_value == pytest.approx(5.0)
    assert result.independent_validation["valid"] is True
    assert sum(result.variables.values()) == pytest.approx(3.0)


@pytest.mark.parametrize(
    "costs",
    [
        [],
        [[]],
        [[1.0], [2.0, 3.0]],
        [[float("nan")]],
        [[-1.0]],
    ],
)
def test_assignment_invalid_input(costs):
    result = solve_assignment(costs)
    assert result.status == SolverStatus.INVALID_INPUT
    assert not result.is_success()


def test_assignment_timeout_must_be_positive():
    result = solve_assignment([[1.0]], timeout_seconds=0)
    assert result.status == SolverStatus.INVALID_INPUT


def test_assignment_short_timeout_maps_without_solver_api_error():
    result = solve_assignment([[1.0, 2.0], [3.0, 4.0]], timeout_seconds=0.000001)
    assert result.status in (
        SolverStatus.OPTIMAL,
        SolverStatus.FEASIBLE,
        SolverStatus.TIMEOUT,
        SolverStatus.UNKNOWN,
    )


def test_assignment_rejects_rectangular_matrix():
    result = solve_assignment([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]])
    assert result.status == SolverStatus.INVALID_INPUT


def test_assignment_rejects_boolean_cost():
    result = solve_assignment([[True]])
    assert result.status == SolverStatus.INVALID_INPUT


def test_resource_allocation_known_optimum():
    result = solve_resource_allocation(
        values=[6.0, 10.0, 12.0],
        weights=[1.0, 2.0, 3.0],
        capacity=5.0,
    )
    assert result.status == SolverStatus.OPTIMAL
    assert result.objective_value == pytest.approx(22.0)
    assert result.independent_validation["valid"] is True


def test_resource_allocation_invalid_dimensions():
    result = solve_resource_allocation([1.0], [1.0, 2.0], 3.0)
    assert result.status == SolverStatus.INVALID_INPUT


def test_single_machine_schedule_minimizes_makespan():
    result = solve_single_machine_schedule([2, 1, 3])
    assert result.status == SolverStatus.OPTIMAL
    assert result.objective_value == pytest.approx(6.0)
    assert result.independent_validation["valid"] is True


def test_single_machine_schedule_deadline_infeasible():
    result = solve_single_machine_schedule([4, 3], [3, 6])
    assert result.status == SolverStatus.INFEASIBLE


def test_assignment_rejects_precision_finer_than_supported_policy():
    result = solve_assignment([[0.1234567891]])
    assert result.status == SolverStatus.INVALID_INPUT
    assert "unsupported precision" in result.error


def test_assignment_preserves_supported_decimal_precision():
    result = solve_assignment([[0.123456789]])
    assert result.status == SolverStatus.OPTIMAL
    assert result.objective_value == pytest.approx(0.123456789, abs=1e-9)


def test_assignment_rejects_large_coefficients():
    result = solve_assignment([[9_223_372_036_854_775_808]])
    assert result.status == SolverStatus.INVALID_INPUT
    assert "too large" in result.error or "safely representable" in result.error


@pytest.mark.parametrize(
    ("call", "expected_error"),
    [
        (lambda: solve_assignment([[1.0]], timeout_seconds="1"), "Timeout"),
        (lambda: solve_assignment([[1.0]], timeout_seconds=True), "Timeout"),
        (lambda: solve_resource_allocation([1.0], [1.0], "5"), "Capacity"),
        (lambda: solve_resource_allocation([1.0], [1.0], float("nan")), "Capacity"),
        (lambda: solve_single_machine_schedule([1], timeout_seconds=float("inf")), "Timeout"),
    ],
)
def test_direct_cp_sat_malformed_inputs_are_structured(call, expected_error):
    result = call()
    assert result.status == SolverStatus.INVALID_INPUT
    assert expected_error in result.error


def test_schedule_rejects_horizon_overflow():
    result = solve_single_machine_schedule([9_223_372_036_854_775_808])
    assert result.status == SolverStatus.INVALID_INPUT
    assert "too large" in result.error


def test_assignment_rejects_large_integer_without_float_precision_loss():
    result = solve_assignment([[9007199254740993]])
    assert result.status == SolverStatus.INVALID_INPUT
    assert "exceeds safely representable" in result.error


def test_resource_objective_overflow_is_rejected():
    values = [9_000_000_000_000_000.0] * 1025
    result = solve_resource_allocation(
        values,
        [1.0] * len(values),
        1.0,
    )
    assert result.status == SolverStatus.INVALID_INPUT
    assert "Resource objective sum is too large" in result.error


def test_resource_weight_sum_overflow_is_rejected():
    weights = [9_000_000_000_000_000.0] * 1025
    result = solve_resource_allocation(
        [1.0] * len(weights),
        weights,
        9_000_000_000_000_000.0,
    )
    assert result.status == SolverStatus.INVALID_INPUT
    assert "Resource weight sum" in result.error
    assert "too large" in result.error


def test_boolean_duration_is_rejected():
    result = solve_single_machine_schedule([True])
    assert result.status == SolverStatus.INVALID_INPUT
    assert "Every duration must be a positive integer" in result.error


def test_decimal_duration_is_rejected():
    result = solve_single_machine_schedule([1.5])
    assert result.status == SolverStatus.INVALID_INPUT
    assert "Every duration must be a positive integer" in result.error


def test_boolean_deadline_is_rejected():
    result = solve_single_machine_schedule([1], [True])
    assert result.status == SolverStatus.INVALID_INPUT
    assert "Every deadline must be a non-negative integer" in result.error


def test_decimal_deadline_is_rejected():
    result = solve_single_machine_schedule([1], [1.5])
    assert result.status == SolverStatus.INVALID_INPUT
    assert "Every deadline must be a non-negative integer" in result.error


def test_deadline_exceeds_cp_sat_integer_limit_is_rejected():
    result = solve_single_machine_schedule(
        [1],
        [9_223_372_036_854_775_808],
    )
    assert result.status == SolverStatus.INVALID_INPUT
    assert "deadline is too large" in result.error


def test_cp_sat_direct_unknown_mapping():
    solver = SimpleNamespace(wall_time=1.0)
    assert _map_cp_status(
        cp_model.UNKNOWN,
        solver,
        timeout_seconds=30.0,
    ) == SolverStatus.UNKNOWN


def test_cp_sat_unknown_is_not_timeout_at_95_percent_heuristic():
    solver = SimpleNamespace(wall_time=9.5)
    assert _map_cp_status(
        cp_model.UNKNOWN,
        solver,
        timeout_seconds=10.0,
    ) == SolverStatus.UNKNOWN


def test_cp_sat_feasible_mapping_is_preserved():
    solver = SimpleNamespace(wall_time=10.0)
    assert _map_cp_status(
        cp_model.FEASIBLE,
        solver,
        timeout_seconds=10.0,
    ) == SolverStatus.FEASIBLE


@pytest.mark.parametrize(
    ("cp_status", "expected_status"),
    [
        (cp_model.OPTIMAL, SolverStatus.OPTIMAL),
        (cp_model.INFEASIBLE, SolverStatus.INFEASIBLE),
        (cp_model.MODEL_INVALID, SolverStatus.INVALID_INPUT),
    ],
)
def test_cp_sat_primary_status_mappings(cp_status, expected_status):
    solver = SimpleNamespace(wall_time=1.0)
    assert _map_cp_status(
        cp_status,
        solver,
        timeout_seconds=30.0,
    ) == expected_status
