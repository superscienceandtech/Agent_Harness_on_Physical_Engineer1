"""Evaluate manually translated IPC Blocks instances with the task planner.

This is a small adapter, not a general PDDL parser or IPC planner. It evaluates
the planner's task ordering against action sequences checked against the
Blocks-STRIPS action preconditions and goal relations.
"""

from __future__ import annotations

import copy
import json
import statistics
import sys
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.planner import (
    BoundedReplanner,
    Goal,
    PlanningError,
    Subtask,
    TaskType,
    build_plan,
    decompose_goal,
)


@dataclass
class BlocksState:
    on: dict[str, str]
    on_table: set[str]
    clear: set[str]
    holding: str | None = None

    def apply(self, action: tuple[str, ...]) -> None:
        name, *args = action
        if name == "pick-up":
            (block,) = args
            if block not in self.clear or block not in self.on_table or self.holding:
                raise ValueError(f"pick-up precondition failed for {block}")
            self.on_table.remove(block)
            self.clear.remove(block)
            self.holding = block
        elif name == "put-down":
            (block,) = args
            if self.holding != block:
                raise ValueError(f"put-down precondition failed for {block}")
            self.holding = None
            self.clear.add(block)
            self.on_table.add(block)
        elif name == "stack":
            block, support = args
            if self.holding != block or support not in self.clear:
                raise ValueError(f"stack precondition failed for {block} on {support}")
            self.holding = None
            self.clear.remove(support)
            self.clear.add(block)
            self.on[block] = support
        elif name == "unstack":
            block, support = args
            if self.on.get(block) != support or block not in self.clear or self.holding:
                raise ValueError(f"unstack precondition failed for {block} from {support}")
            del self.on[block]
            self.holding = block
            self.clear.remove(block)
            self.clear.add(support)
        else:
            raise ValueError(f"unknown Blocks-STRIPS action: {name}")


@dataclass(frozen=True)
class PublicCase:
    case_id: str
    source_problem: str
    goal: Goal
    subtasks: tuple[Subtask, ...]
    action_by_subtask: dict[str, tuple[str, ...]]
    initial_state: BlocksState
    goal_on: dict[str, str]


def make_case(
    case_id: str,
    source_problem: str,
    description: str,
    initial_state: BlocksState,
    goal_on: dict[str, str],
    actions: tuple[tuple[str, str, tuple[str, ...]], ...],
) -> PublicCase:
    goal = Goal(case_id, description)
    subtasks: list[Subtask] = []
    action_by_subtask: dict[str, tuple[str, ...]] = {}
    previous: str | None = None
    for subtask_id, task_description, action in actions:
        subtasks.append(
            Subtask(
                subtask_id=subtask_id,
                description=task_description,
                task_type=TaskType.ACTION,
                depends_on=(previous,) if previous else (),
                completion_criteria=(f"verified_effect:{subtask_id}",),
            )
        )
        action_by_subtask[subtask_id] = action
        previous = subtask_id
    return PublicCase(
        case_id=case_id,
        source_problem=source_problem,
        goal=goal,
        subtasks=tuple(subtasks),
        action_by_subtask=action_by_subtask,
        initial_state=initial_state,
        goal_on=goal_on,
    )


CASES = (
    make_case(
        case_id="ipc2000_blocks_instance_1",
        source_problem=(
            "https://github.com/potassco/pddl-instances/blob/master/"
            "ipc-2000/domains/blocks-strips-typed/instances/instance-1.pddl"
        ),
        description="Build tower D on C on B on A from four table blocks",
        initial_state=BlocksState(
            on={}, on_table={"A", "B", "C", "D"}, clear={"A", "B", "C", "D"}
        ),
        goal_on={"B": "A", "C": "B", "D": "C"},
        actions=(
            ("pick_b", "Pick up block B", ("pick-up", "B")),
            ("stack_b_a", "Stack B on A", ("stack", "B", "A")),
            ("pick_c", "Pick up block C", ("pick-up", "C")),
            ("stack_c_b", "Stack C on B", ("stack", "C", "B")),
            ("pick_d", "Pick up block D", ("pick-up", "D")),
            ("stack_d_c", "Stack D on C", ("stack", "D", "C")),
        ),
    ),
    make_case(
        case_id="ipc2000_blocks_instance_3",
        source_problem=(
            "https://github.com/potassco/pddl-instances/blob/master/"
            "ipc-2000/domains/blocks-strips-typed/instances/instance-3.pddl"
        ),
        description="Rebuild a tower A on B on C on D from C on B",
        initial_state=BlocksState(
            on={"C": "B"},
            on_table={"A", "B", "D"},
            clear={"A", "C", "D"},
        ),
        goal_on={"A": "B", "B": "C", "C": "D"},
        actions=(
            ("unstack_c_b", "Unstack C from B", ("unstack", "C", "B")),
            ("stack_c_d", "Stack C on D", ("stack", "C", "D")),
            ("pick_b", "Pick up B", ("pick-up", "B")),
            ("stack_b_c", "Stack B on C", ("stack", "B", "C")),
            ("pick_a", "Pick up A", ("pick-up", "A")),
            ("stack_a_b", "Stack A on B", ("stack", "A", "B")),
        ),
    ),
    make_case(
        case_id="ipc2000_blocks_instance_2",
        source_problem=(
            "https://github.com/potassco/pddl-instances/blob/master/"
            "ipc-2000/domains/blocks-strips-typed/instances/instance-2.pddl"
        ),
        description="Reorder tower B on C on A on D into D on C on A on B",
        initial_state=BlocksState(
            on={"B": "C", "C": "A", "A": "D"},
            on_table={"D"},
            clear={"B"},
        ),
        goal_on={"D": "C", "C": "A", "A": "B"},
        actions=(
            ("unstack_b_c", "Unstack B from C", ("unstack", "B", "C")),
            ("put_b_down", "Put B on the table", ("put-down", "B")),
            ("unstack_c_a", "Unstack C from A", ("unstack", "C", "A")),
            ("put_c_down", "Put C on the table", ("put-down", "C")),
            ("unstack_a_d", "Unstack A from D", ("unstack", "A", "D")),
            ("stack_a_b", "Stack A on B", ("stack", "A", "B")),
            ("pick_c", "Pick up C", ("pick-up", "C")),
            ("stack_c_a", "Stack C on A", ("stack", "C", "A")),
            ("pick_d", "Pick up D", ("pick-up", "D")),
            ("stack_d_c", "Stack D on C", ("stack", "D", "C")),
        ),
    ),
    make_case(
        case_id="ipc2000_blocks_instance_4",
        source_problem=(
            "https://github.com/potassco/pddl-instances/blob/master/"
            "ipc-2000/domains/blocks-strips-typed/instances/instance-4.pddl"
        ),
        description="Rearrange a five-block tower into a different tower",
        initial_state=BlocksState(
            on={"C": "E", "E": "B", "B": "A"},
            on_table={"A", "D"},
            clear={"C", "D"},
        ),
        goal_on={"A": "E", "E": "B", "B": "D", "D": "C"},
        actions=(
            ("unstack_c_e", "Unstack C from E", ("unstack", "C", "E")),
            ("put_c_down", "Put C on the table", ("put-down", "C")),
            ("pick_d", "Pick up D", ("pick-up", "D")),
            ("stack_d_c", "Stack D on C", ("stack", "D", "C")),
            ("unstack_e_b", "Unstack E from B", ("unstack", "E", "B")),
            ("put_e_down", "Put E on the table", ("put-down", "E")),
            ("unstack_b_a", "Unstack B from A", ("unstack", "B", "A")),
            ("stack_b_d", "Stack B on D", ("stack", "B", "D")),
            ("pick_e", "Pick up E", ("pick-up", "E")),
            ("stack_e_b", "Stack E on B", ("stack", "E", "B")),
            ("pick_a", "Pick up A", ("pick-up", "A")),
            ("stack_a_e", "Stack A on E", ("stack", "A", "E")),
        ),
    ),
    make_case(
        case_id="ipc2000_blocks_instance_5",
        source_problem=(
            "https://github.com/potassco/pddl-instances/blob/master/"
            "ipc-2000/domains/blocks-strips-typed/instances/instance-5.pddl"
        ),
        description="Rebuild five blocks as a tower in a new order",
        initial_state=BlocksState(
            on={"B": "A", "A": "D"},
            on_table={"D", "E", "C"},
            clear={"B", "E", "C"},
        ),
        goal_on={"D": "C", "C": "B", "B": "A", "A": "E"},
        actions=(
            ("unstack_b_a", "Unstack B from A", ("unstack", "B", "A")),
            ("put_b_down", "Put B on the table", ("put-down", "B")),
            ("unstack_a_d", "Unstack A from D", ("unstack", "A", "D")),
            ("stack_a_e", "Stack A on E", ("stack", "A", "E")),
            ("pick_b", "Pick up B", ("pick-up", "B")),
            ("stack_b_a", "Stack B on A", ("stack", "B", "A")),
            ("pick_c", "Pick up C", ("pick-up", "C")),
            ("stack_c_b", "Stack C on B", ("stack", "C", "B")),
            ("pick_d", "Pick up D", ("pick-up", "D")),
            ("stack_d_c", "Stack D on C", ("stack", "D", "C")),
        ),
    ),
)


def blocks_state_key(state: BlocksState) -> tuple[object, ...]:
    """Return a canonical key for one Blocks-STRIPS simulator state."""

    return (
        tuple(sorted(state.on.items())),
        tuple(sorted(state.on_table)),
        tuple(sorted(state.clear)),
        state.holding,
    )


def shortest_blocks_plan(case: PublicCase) -> tuple[tuple[tuple[str, ...], ...], int]:
    """Find an optimal four-operator plan by breadth-first state-space search."""

    blocks = set(case.initial_state.clear) | set(case.initial_state.on_table)
    blocks.update(case.initial_state.on)
    blocks.update(case.initial_state.on.values())

    initial = copy.deepcopy(case.initial_state)
    initial_key = blocks_state_key(initial)
    frontier = deque([initial])
    predecessor: dict[
        tuple[object, ...], tuple[tuple[object, ...], tuple[str, ...]] | None
    ] = {initial_key: None}
    expanded = 0

    while frontier:
        state = frontier.popleft()
        state_key = blocks_state_key(state)
        expanded += 1
        if all(state.on.get(block) == support for block, support in case.goal_on.items()):
            actions: list[tuple[str, ...]] = []
            cursor = state_key
            while predecessor[cursor] is not None:
                previous_key, action = predecessor[cursor]
                actions.append(action)
                cursor = previous_key
            actions.reverse()
            return tuple(actions), expanded

        applicable: list[tuple[str, ...]] = []
        if state.holding:
            held = state.holding
            applicable.append(("put-down", held))
            applicable.extend(
                ("stack", held, support)
                for support in state.clear
                if support != held
            )
        else:
            applicable.extend(
                ("pick-up", block)
                for block in state.clear & state.on_table
            )
            applicable.extend(
                ("unstack", block, support)
                for block, support in state.on.items()
                if block in state.clear
            )

        for action in sorted(applicable):
            next_state = copy.deepcopy(state)
            next_state.apply(action)
            next_key = blocks_state_key(next_state)
            if next_key in predecessor:
                continue
            predecessor[next_key] = (state_key, action)
            frontier.append(next_state)

    raise ValueError(f"no Blocks-STRIPS plan found for {case.case_id}")


def evaluate_case(case: PublicCase) -> dict[str, object]:
    tasks = decompose_goal(case.goal, case.subtasks)
    plan = build_plan(tasks)
    planned_order = [step.task_id for step in plan.steps]
    order_checks = []
    for offset in range(20):
        rotated_tasks = tasks[offset % len(tasks):] + tasks[:offset % len(tasks)]
        order_checks.append(
            [step.task_id for step in build_plan(rotated_tasks).steps]
        )
    plan_order_reproducible = all(order == planned_order for order in order_checks)
    optimal_actions, search_expansions = shortest_blocks_plan(case)
    state = copy.deepcopy(case.initial_state)
    applied: list[str] = []
    failure: str | None = None
    for step in plan.steps:
        subtask_id = step.task_id.split(".", 1)[1]
        try:
            state.apply(case.action_by_subtask[subtask_id])
            applied.append(subtask_id)
        except (KeyError, ValueError) as error:
            failure = str(error)
            break

    goal_reached = all(state.on.get(block) == support for block, support in case.goal_on.items())
    valid = failure is None and goal_reached and len(applied) == len(plan.steps)
    durations_ns = []
    for _ in range(50):
        start = time.perf_counter_ns()
        build_plan(tasks)
        durations_ns.append(time.perf_counter_ns() - start)

    return {
        "case_id": case.case_id,
        "source_problem": case.source_problem,
        "result": "valid" if valid else "invalid",
        "step_count": plan.task_count,
        "planned_order": planned_order,
        "reproducibility_input_orders_checked": len(order_checks),
        "plan_order_reproducible": plan_order_reproducible,
        "bfs_shortest_actions": [list(action) for action in optimal_actions],
        "bfs_optimal_step_count": len(optimal_actions),
        "planner_step_overhead": plan.task_count - len(optimal_actions),
        "bfs_states_expanded": search_expansions,
        "actions_applied": len(applied),
        "goal_reached": goal_reached,
        "failure": failure,
        "planner_median_latency_us_50_runs": round(statistics.median(durations_ns) / 1000, 2),
    }


def evaluate_fault_and_rework() -> dict[str, object]:
    """Record an omitted-edge fault and exercise guarded repair and retry."""

    goal = Goal("fault_case", "Place B on A")
    action_by_subtask = {"a_stack_b_a": ("stack", "B", "A"), "z_pick_b": ("pick-up", "B")}
    initial = BlocksState(on={}, on_table={"A", "B"}, clear={"A", "B"})

    broken = decompose_goal(
        goal,
        [
            Subtask("a_stack_b_a", "Stack B on A", completion_criteria=("on_b_a",)),
            Subtask("z_pick_b", "Pick up B", completion_criteria=("holding_b",)),
        ],
    )
    broken_plan = build_plan(broken)
    state = copy.deepcopy(initial)
    failure = None
    guard = BoundedReplanner(max_replans=1, max_attempts_per_task=2)
    for step in broken_plan.steps:
        subtask_id = step.task_id.split(".", 1)[1]
        guard.record_attempt(step.task_id)
        try:
            state.apply(action_by_subtask[subtask_id])
        except ValueError as error:
            failure = str(error)
            break

    repaired = decompose_goal(
        goal,
        [
            Subtask(
                "a_stack_b_a",
                "Stack B on A",
                depends_on=("z_pick_b",),
                completion_criteria=("on_b_a",),
            ),
            Subtask("z_pick_b", "Pick up B", completion_criteria=("holding_b",)),
        ],
    )
    fingerprint = "failed:stack_precondition:B:A"
    repaired_plan = guard.replan(fingerprint, repaired)
    repaired_state = copy.deepcopy(initial)
    for step in repaired_plan.steps:
        guard.record_attempt(step.task_id)
        repaired_state.apply(action_by_subtask[step.task_id.split(".", 1)[1]])

    try:
        guard.replan(fingerprint, repaired)
        repeat_fingerprint_blocked = False
    except PlanningError as error:
        repeat_fingerprint_blocked = "already been seen" in str(error)

    try:
        guard.record_attempt("fault_case.a_stack_b_a")
        attempt_limit_blocked = False
    except PlanningError as error:
        attempt_limit_blocked = "attempt limit reached" in str(error)

    return {
        "case_id": "fault_injection_missing_dependency",
        "initial_result": "invalid" if failure else "unexpectedly_valid",
        "invalid_order": [step.task_id for step in broken_plan.steps],
        "invalid_reason": failure,
        "rework": "Added pick-up prerequisite and replanned through BoundedReplanner",
        "reworked_order": [step.task_id for step in repaired_plan.steps],
        "reworked_goal_reached": repaired_state.on.get("B") == "A",
        "guarded_replan_count": guard.replan_count,
        "repeated_state_replan_blocked": repeat_fingerprint_blocked,
        "attempt_limit_blocked": attempt_limit_blocked,
    }


def main() -> None:
    results = [evaluate_case(case) for case in CASES]
    results.append(evaluate_fault_and_rework())
    output = Path(__file__).resolve().parents[1] / "reports" / "public_task_evaluation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    print(f"Saved report: {output}")


if __name__ == "__main__":
    main()
