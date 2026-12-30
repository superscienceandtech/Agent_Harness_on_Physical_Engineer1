"""Run public Blocks cases through the runtime and candidate plan checker."""

from copy import deepcopy
from time import perf_counter_ns

from ple_runtime.ids import RunContext
from ple_runtime.lifecycle import TaskRun
from verifier import check_plan

from src.planner import decompose_goal
from src.team_integration import run_integrated


def snapshot(state):
    return {
        "on": dict(state.on),
        "on_table": sorted(state.on_table),
        "clear": sorted(state.clear),
        "holding": state.holding,
    }


def expected_transition(before, action):
    """Independently calculate the expected state for one Blocks action."""
    result = deepcopy(before)
    on = result["on"]
    table = set(result["on_table"])
    clear = set(result["clear"])
    held = result["holding"]
    name, *args = action
    if name == "pick-up":
        block, = args
        if held is not None or block not in table or block not in clear:
            raise ValueError("pick-up precondition failed")
        table.remove(block)
        clear.remove(block)
        result["holding"] = block
    elif name == "put-down":
        block, = args
        if held != block:
            raise ValueError("put-down precondition failed")
        table.add(block)
        clear.add(block)
        result["holding"] = None
    elif name == "stack":
        block, support = args
        if held != block or support not in clear or block == support:
            raise ValueError("stack precondition failed")
        on[block] = support
        clear.remove(support)
        clear.add(block)
        result["holding"] = None
    elif name == "unstack":
        block, support = args
        if held is not None or on.get(block) != support or block not in clear:
            raise ValueError("unstack precondition failed")
        del on[block]
        clear.remove(block)
        clear.add(support)
        result["holding"] = block
    else:
        raise ValueError(f"unknown action: {name}")
    result["on_table"] = sorted(table)
    result["clear"] = sorted(clear)
    return result


def run_blocks_case(case):
    """Execute a translated case and verify each observed state transition."""
    state = deepcopy(case.initial_state)
    tasks = decompose_goal(case.goal, case.subtasks)
    actions = {f"{case.goal.goal_id}.{key}": value
               for key, value in case.action_by_subtask.items()}

    def execute(step):
        action = actions[step.task_id]
        before = snapshot(state)
        state.apply(action)
        return {"action": action, "before": before, "after": snapshot(state)}

    def verify(step, evidence):
        action = actions[step.task_id]
        try:
            valid = (evidence["action"] == action and
                     evidence["after"] == expected_transition(evidence["before"], action))
        except (ValueError, KeyError, TypeError):
            valid = False
        expected_criterion = f"verified_effect:{step.task_id.removeprefix(case.goal.goal_id + '.')}"
        return {expected_criterion: valid} if expected_criterion in step.completion_criteria else {}

    started = perf_counter_ns()
    result = run_integrated(
        tasks, run=TaskRun(RunContext.create(case.goal.goal_id), 30),
        check_plan=check_plan, execute=execute, verify=verify,
    )
    elapsed_us = round((perf_counter_ns() - started) / 1000, 2)
    goal_reached = all(state.on.get(block) == support
                       for block, support in case.goal_on.items())
    execution = result["execution"] or {}
    return {
        "case_id": case.case_id,
        "source_problem": case.source_problem,
        "runtime_state": result["runtime_state"],
        "plan_check_status": (result["plan_check"] or {}).get("status"),
        "execution_status": execution.get("status"),
        "executed_steps": len(execution.get("executed_task_ids", [])),
        "goal_reached": goal_reached,
        "component_elapsed_us": elapsed_us,
        "passed": result["runtime_state"] == "done" and goal_reached,
    }
