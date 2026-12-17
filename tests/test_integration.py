from ple_optimization.integration import IntegrationAdapter
from ple_optimization.result import SolverStatus


def test_dict_adapter_feasible_result():
    request = {
        "name": "adapter_example",
        "variables": {
            "x": {"domain": "continuous", "lower_bound": 0, "upper_bound": 10},
            "y": {"domain": "continuous", "lower_bound": 0, "upper_bound": 10},
        },
        "constraints": [
            {"name": "total", "coefficients": {"x": 1, "y": 1}, "sense": ">=", "rhs": 3}
        ],
        "objective": {
            "coefficients": {"x": 1, "y": 2},
            "sense": "min",
            "constant": 0,
        },
    }
    data = IntegrationAdapter().solve(request)
    assert data["status"] == SolverStatus.OPTIMAL.value
    assert data["independent_validation"]["valid"] is True


def test_dict_adapter_missing_objective_is_invalid_input():
    data = IntegrationAdapter().solve({"name": "bad", "variables": {}})
    assert data["status"] == SolverStatus.INVALID_INPUT.value
    assert data["error"]


def test_dict_adapter_invalid_domain_is_invalid_input():
    data = IntegrationAdapter().solve(
        {
            "name": "bad_domain",
            "variables": {
                "x": {"domain": "not-a-domain", "lower_bound": 0, "upper_bound": 1},
            },
            "objective": {"coefficients": {"x": 1}},
        }
    )
    assert data["status"] == SolverStatus.INVALID_INPUT.value


def test_dict_adapter_timeout_can_be_overridden():
    request = {
        "name": "timeout_override",
        "variables": {
            "x": {"domain": "continuous", "lower_bound": 0, "upper_bound": 1},
        },
        "objective": {"coefficients": {"x": 1}},
    }
    data = IntegrationAdapter(timeout_seconds=30).solve(
        request,
        timeout_seconds=0.01,
    )
    assert data["status"] == SolverStatus.OPTIMAL.value


def test_dict_adapter_synthetic_beam_selection():
    data = IntegrationAdapter().solve(
        {
            "name": "synthetic_beam_selection",
            "variables": {
                "width": {"domain": "continuous", "lower_bound": 0.1, "upper_bound": 2},
                "height": {"domain": "continuous", "lower_bound": 0.1, "upper_bound": 3},
            },
            "constraints": [
                {
                    "name": "section_capacity",
                    "coefficients": {"width": 2, "height": 1},
                    "sense": ">=",
                    "rhs": 2,
                },
                {
                    "name": "height_limit",
                    "coefficients": {"height": 1},
                    "sense": "<=",
                    "rhs": 2.5,
                },
            ],
            "objective": {"coefficients": {"width": 4, "height": 7}, "sense": "min"},
        }
    )
    assert data["status"] == SolverStatus.OPTIMAL.value
    assert data["independent_validation"]["valid"] is True
    assert data["objective_value"] >= 0


def test_dict_adapter_infeasible_problem():
    data = IntegrationAdapter().solve(
        {
            "name": "synthetic_infeasible",
            "variables": {
                "x": {"domain": "continuous", "lower_bound": 0, "upper_bound": 1},
            },
            "constraints": [
                {"name": "at_least_two", "coefficients": {"x": 1}, "sense": ">=", "rhs": 2},
            ],
            "objective": {"coefficients": {"x": 1}, "sense": "min"},
        }
    )
    assert data["status"] == SolverStatus.INFEASIBLE.value


def test_dict_adapter_malformed_coefficients_are_invalid_input():
    data = IntegrationAdapter().solve(
        {
            "name": "bad_coefficients",
            "variables": {"x": {"domain": "continuous"}},
            "constraints": [],
            "objective": {"coefficients": ["not", "an", "object"]},
        }
    )
    assert data["status"] == SolverStatus.INVALID_INPUT.value


def test_assignment_problem_type_is_adapter_supported():
    data = IntegrationAdapter().solve(
        {
            "problem_type": "assignment",
            "costs": [[4, 1, 3], [2, 0, 5], [3, 2, 2]],
        }
    )
    assert data["status"] == SolverStatus.OPTIMAL.value
    assert data["independent_validation"]["valid"] is True
    assert data["objective_value"] == 5


def test_resource_allocation_problem_type_is_adapter_supported():
    data = IntegrationAdapter().solve(
        {
            "problem_type": "resource_allocation",
            "values": [6, 10, 12],
            "weights": [1, 2, 3],
            "capacity": 5,
        }
    )
    assert data["status"] == SolverStatus.OPTIMAL.value
    assert data["objective_value"] == 22


def test_schedule_problem_type_is_adapter_supported():
    data = IntegrationAdapter().solve(
        {
            "problem_type": "schedule",
            "durations": [2, 1, 3],
            "deadlines": [6, 6, 6],
        }
    )
    assert data["status"] == SolverStatus.OPTIMAL.value
    assert data["objective_value"] == 6


def test_unknown_problem_type_is_invalid_input():
    data = IntegrationAdapter().solve(
        {"problem_type": "not_a_supported_problem"}
    )
    assert data["status"] == SolverStatus.INVALID_INPUT.value
