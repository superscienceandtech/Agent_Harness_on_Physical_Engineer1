"""Example domain bindings for a real linear allocation solver."""

from math import isfinite

from src.criterion_handoff import CriterionHandoff
from src.planner import Goal, Subtask, TaskType, decompose_goal


def allocation_request():
    return {
        "name": "allocation_demo", "problem_type": "linear",
        "variables": {"units": {"domain": "continuous", "lower_bound": 0, "upper_bound": 10}},
        "constraints": [{"name": "minimum", "coefficients": {"units": 1}, "sense": ">=", "rhs": 3}],
        "objective": {"coefficients": {"units": 2}, "sense": "min"},
    }


def make_workflow(*, infeasible=False):
    from ple_optimization.integration import IntegrationAdapter, model_from_dict
    from ple_optimization.validator import IndependentValidator

    def feasible(request, result):
        model = model_from_dict(request)
        values = result.get("variables")
        return (isinstance(values, dict)
                and IndependentValidator().validate(model, values).valid)

    def objective_within_limit(request, result):
        # The example's domain limit is six units of objective cost.
        values = result.get("variables")
        if not isinstance(values, dict) or type(values.get("units")) not in (int, float):
            return False
        cost = 2 * values["units"]
        reported = result.get("objective_value")
        return (isfinite(cost) and type(reported) in (int, float)
                and isfinite(reported) and abs(reported - cost) <= 1e-7 and cost <= 6 + 1e-7)

    tasks = decompose_goal(Goal("allocation", "Choose a resource allocation"), (
        Subtask("solve", "Solve the allocation model", task_type=TaskType.DECISION,
                completion_criteria=("model_feasible", "cost_within_limit")),
    ))
    request = allocation_request()
    if infeasible:
        request["constraints"][0]["rhs"] = 12
    handoff = CriterionHandoff(
        {"allocation.solve": request}, IntegrationAdapter().solve,
        {"allocation.solve": {"model_feasible": feasible, "cost_within_limit": objective_within_limit}},
    )
    return tasks, handoff
