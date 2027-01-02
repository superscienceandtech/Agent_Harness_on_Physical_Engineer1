"""Run translated Logistics cases through the local component workflow."""

from copy import deepcopy
from time import perf_counter_ns

from ple_runtime.ids import RunContext
from ple_runtime.lifecycle import TaskRun
from verifier import check_plan

from src.planner import decompose_goal
from src.team_integration import run_integrated


def snapshot(state):
    return {"at": dict(state.at), "in_vehicle": dict(state.in_vehicle)}


def expected_transition(before, action, state):
    """Calculate effects independently of LogisticsState.apply."""
    result = deepcopy(before)
    at, cargo = result["at"], result["in_vehicle"]
    name, *args = action
    if name in ("load-truck", "load-airplane", "unload-truck", "unload-airplane"):
        package, vehicle, location = args
        vehicles = state.trucks if name.endswith("truck") else state.airplanes
        if package not in state.packages or vehicle not in vehicles or at.get(vehicle) != location:
            raise ValueError("invalid transfer")
        if name.startswith("load-"):
            if at.get(package) != location or package in cargo:
                raise ValueError("invalid load")
            del at[package]
            cargo[package] = vehicle
        else:
            if cargo.get(package) != vehicle:
                raise ValueError("invalid unload")
            del cargo[package]
            at[package] = location
    elif name == "drive-truck":
        vehicle, origin, destination, city = args
        if (vehicle not in state.trucks or at.get(vehicle) != origin
                or state.in_city.get(origin) != city or state.in_city.get(destination) != city):
            raise ValueError("invalid drive")
        at[vehicle] = destination
    elif name == "fly-airplane":
        vehicle, origin, destination = args
        if (vehicle not in state.airplanes or at.get(vehicle) != origin
                or origin not in state.airports or destination not in state.airports):
            raise ValueError("invalid flight")
        at[vehicle] = destination
    else:
        raise ValueError(f"unknown action: {name}")
    return result


def run_logistics_case(case):
    state = deepcopy(case.initial)
    tasks = decompose_goal(case.goal, case.subtasks)
    actions = {f"{case.goal.goal_id}.{key}": value for key, value in case.action_by_id.items()}

    def execute(step):
        action = actions[step.task_id]
        before = snapshot(state)
        state.apply(action)
        return {"action": action, "before": before, "after": snapshot(state)}

    def verify(step, evidence):
        action = actions[step.task_id]
        try:
            valid = (evidence["action"] == action and evidence["after"]
                     == expected_transition(evidence["before"], action, state))
        except (ValueError, KeyError, TypeError):
            valid = False
        criterion = "verified:" + step.task_id.removeprefix(case.goal.goal_id + ".")
        return {criterion: valid} if criterion in step.completion_criteria else {}

    started = perf_counter_ns()
    result = run_integrated(tasks, run=TaskRun(RunContext.create(case.goal.goal_id), 30),
                            check_plan=check_plan, execute=execute, verify=verify)
    elapsed_us = round((perf_counter_ns() - started) / 1000, 2)
    reached = all(state.at.get(package) == location for package, location in case.goal_at.items())
    execution = result["execution"] or {}
    return {
        "case_id": case.case_id, "source_problem": case.source_problem,
        "runtime_state": result["runtime_state"],
        "plan_check_status": (result["plan_check"] or {}).get("status"),
        "execution_status": execution.get("status"),
        "executed_steps": len(execution.get("executed_task_ids", [])),
        "goal_reached": reached, "component_elapsed_us": elapsed_us,
        "passed": result["runtime_state"] == "done" and reached,
    }
