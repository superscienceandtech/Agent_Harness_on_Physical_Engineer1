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
