"""Demonstrate planner decision steps with a mock optimization adapter."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.planner import BoundedReplanner, Goal, Subtask, TaskType, decompose_goal
from src.runtime_adapter import run_plan
from src.optimization_handoff import OptimizationHandoff


goal = Goal("allocation", "Choose a feasible resource allocation")
tasks = decompose_goal(
    goal,
    [
        Subtask(
            "solve",
            "Minimize resource use while meeting minimum output",
            task_type=TaskType.DECISION,
            completion_criteria=("validated_solution_available",),
        )
    ],
)

requests = {
    "allocation.solve": {
        "name": "allocate_resources",
        "variables": {
            "resource_a": {
                "domain": "continuous",
                "lower_bound": 0,
                "upper_bound": 10,
            }
        },
        "constraints": [
            {
                "name": "minimum_output",
                "coefficients": {"resource_a": 1},
                "sense": ">=",
                "rhs": 3,
            }
        ],
        "objective": {"coefficients": {"resource_a": 1}, "sense": "min"},
    }
}


def mock_solver(request):
    # The real host replaces this callback with IntegrationAdapter.solve.
    return {
        "status": "OPTIMAL",
        "variables": {"resource_a": 3.0},
        "objective_value": 3.0,
        "independent_validation": {"valid": True, "violations": []},
    }


handoff = OptimizationHandoff(requests, mock_solver)
report = run_plan(
    tasks,
    execute=handoff.execute,
    verify=handoff.verify,
)

print(f"Planner status: {report.status}")
print(f"Completed decision tasks: {len(report.completed_task_ids)}")

infeasible_handoff = OptimizationHandoff(
    requests,
    lambda request: {
        "status": "INFEASIBLE",
        "independent_validation": None,
    },
)
failed_report = run_plan(
    tasks,
    execute=infeasible_handoff.execute,
    verify=infeasible_handoff.verify,
)
print(f"Infeasible solver result: {failed_report.status}")

bad_request = {
    **requests["allocation.solve"],
    "constraints": [
        {**requests["allocation.solve"]["constraints"][0], "rhs": 12}
    ],
}


def solve_feasibility_model(request):
    if request["constraints"][0]["rhs"] > request["variables"]["resource_a"]["upper_bound"]:
        return {"status": "INFEASIBLE", "independent_validation": None}
    return mock_solver(request)


recovery_handoff = OptimizationHandoff(
    {"allocation.solve": bad_request},
    solve_feasibility_model,
)


def revise_request(current_tasks, failed_step, completion, completed_ids):
    corrected_request = {
        **bad_request,
        "constraints": [
            {**bad_request["constraints"][0], "rhs": 3}
        ],
    }
    recovery_handoff.replace_request(failed_step.task_id, corrected_request)
    return current_tasks


recovered_report = run_plan(
    tasks,
    execute=recovery_handoff.execute,
    verify=recovery_handoff.verify,
    replanner=BoundedReplanner(max_replans=1, max_attempts_per_task=2),
    replan_callback=revise_request,
)
print(
    "Recovered after bounded replanning: "
    f"{recovered_report.status} ({recovered_report.replan_count} replan)"
)
