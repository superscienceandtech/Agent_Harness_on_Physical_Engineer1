import pytest

from ple_optimization.cp_sat import (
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
    assert result.status in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE, SolverStatus.TIMEOUT)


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
