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


def test_dict_adapter_missing_objective_is_error():
    data = IntegrationAdapter().solve({"name": "bad", "variables": {}})
    assert data["status"] == SolverStatus.ERROR.value
    assert data["error"]
