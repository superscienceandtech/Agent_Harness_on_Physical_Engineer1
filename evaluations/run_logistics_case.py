"""Evaluate one manually translated IPC 1998 Logistics STRIPS instance."""

from __future__ import annotations

import copy
import json
import statistics
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.planner import Goal, Subtask, build_plan, decompose_goal


@dataclass
class LogisticsState:
    """Minimal state for the six deterministic Logistics STRIPS operators."""

    at: dict[str, str]
    in_vehicle: dict[str, str]
    in_city: dict[str, str]
    packages: frozenset[str]
    trucks: frozenset[str]
    airplanes: frozenset[str]
    airports: frozenset[str]

    def apply(self, action: tuple[str, ...]) -> None:
        name, *args = action
        if name == "load-truck":
            package, truck, location = args
            if (
                package not in self.packages
                or truck not in self.trucks
                or self.at.get(package) != location
                or self.at.get(truck) != location
            ):
                raise ValueError(f"load-truck precondition failed: {args}")
            del self.at[package]
            self.in_vehicle[package] = truck
        elif name == "load-airplane":
            package, airplane, location = args
            if (
                package not in self.packages
                or airplane not in self.airplanes
                or self.at.get(package) != location
                or self.at.get(airplane) != location
            ):
                raise ValueError(f"load-airplane precondition failed: {args}")
            del self.at[package]
            self.in_vehicle[package] = airplane
        elif name == "unload-truck":
            package, truck, location = args
            if (
                package not in self.packages
                or truck not in self.trucks
                or self.in_vehicle.get(package) != truck
                or self.at.get(truck) != location
            ):
                raise ValueError(f"unload-truck precondition failed: {args}")
            del self.in_vehicle[package]
            self.at[package] = location
        elif name == "unload-airplane":
            package, airplane, location = args
            if (
                package not in self.packages
                or airplane not in self.airplanes
                or self.in_vehicle.get(package) != airplane
                or self.at.get(airplane) != location
            ):
                raise ValueError(f"unload-airplane precondition failed: {args}")
            del self.in_vehicle[package]
            self.at[package] = location
        elif name == "drive-truck":
            truck, location_from, location_to, city = args
            if (
                truck not in self.trucks
                or self.at.get(truck) != location_from
                or self.in_city.get(location_from) != city
                or self.in_city.get(location_to) != city
            ):
                raise ValueError(f"drive-truck precondition failed: {args}")
            self.at[truck] = location_to
        elif name == "fly-airplane":
            airplane, location_from, location_to = args
            if (
                airplane not in self.airplanes
                or self.at.get(airplane) != location_from
                or location_from not in self.airports
                or location_to not in self.airports
            ):
                raise ValueError(f"fly-airplane precondition failed: {args}")
            self.at[airplane] = location_to
        else:
            raise ValueError(f"unknown Logistics STRIPS action: {name}")


@dataclass(frozen=True)
class LogisticsCase:
    case_id: str
    goal: Goal
    subtasks: tuple[Subtask, ...]
    action_by_id: dict[str, tuple[str, ...]]
    initial: LogisticsState
    goal_at: dict[str, str]
    source_problem: str


def make_instance_1() -> LogisticsCase:
    goal = Goal(
        "ipc1998_logistics_instance_1",
        "Deliver three packages to their specified locations",
    )
    actions = (
        ("load_p3", "Load package3 into truck1", ("load-truck", "package3", "truck1", "city1-1")),
        ("drive_p3", "Drive truck1 to city1-2", ("drive-truck", "truck1", "city1-1", "city1-2", "city1")),
        ("unload_p3", "Unload package3 at city1-2", ("unload-truck", "package3", "truck1", "city1-2")),
        ("load_p2", "Load package2 into truck1", ("load-truck", "package2", "truck1", "city1-2")),
        ("drive_p2", "Drive truck1 to city1-1", ("drive-truck", "truck1", "city1-2", "city1-1", "city1")),
        ("unload_p2", "Unload package2 at city1-1", ("unload-truck", "package2", "truck1", "city1-1")),
        ("load_p1_truck", "Load package1 into truck4", ("load-truck", "package1", "truck4", "city4-1")),
        ("drive_p1", "Drive truck4 to city4-2", ("drive-truck", "truck4", "city4-1", "city4-2", "city4")),
        ("unload_p1_truck", "Unload package1 at city4-2", ("unload-truck", "package1", "truck4", "city4-2")),
        ("fly_plane1", "Fly plane1 to city4-2", ("fly-airplane", "plane1", "city2-2", "city4-2")),
        ("load_p1_plane", "Load package1 into plane1", ("load-airplane", "package1", "plane1", "city4-2")),
        ("fly_p1", "Fly plane1 to city3-2", ("fly-airplane", "plane1", "city4-2", "city3-2")),
        ("unload_p1_plane", "Unload package1 at city3-2", ("unload-airplane", "package1", "plane1", "city3-2")),
    )
    subtasks: list[Subtask] = []
    action_by_id: dict[str, tuple[str, ...]] = {}
    previous: str | None = None
    for task_id, description, action in actions:
        subtasks.append(
            Subtask(
                subtask_id=task_id,
                description=description,
                depends_on=(previous,) if previous else (),
                completion_criteria=(f"verified:{task_id}",),
            )
        )
        action_by_id[task_id] = action
        previous = task_id

    locations = {
        f"city{city}-{suffix}": f"city{city}"
        for city in range(1, 6)
        for suffix in (1, 2)
    }
    return LogisticsCase(
        case_id="ipc1998_logistics_instance_1",
        goal=goal,
        subtasks=tuple(subtasks),
        action_by_id=action_by_id,
        initial=LogisticsState(
            at={
                "plane2": "city1-2",
                "plane1": "city2-2",
                "truck5": "city5-1",
                "truck4": "city4-1",
                "truck3": "city3-1",
                "truck2": "city2-1",
                "truck1": "city1-1",
                "package3": "city1-1",
                "package2": "city1-2",
                "package1": "city4-1",
            },
            in_vehicle={},
            in_city=locations,
            packages=frozenset({"package1", "package2", "package3"}),
            trucks=frozenset({f"truck{index}" for index in range(1, 6)}),
            airplanes=frozenset({"plane1", "plane2"}),
            airports=frozenset(f"city{city}-2" for city in range(1, 6)),
        ),
        goal_at={
            "package3": "city1-2",
            "package2": "city1-1",
            "package1": "city3-2",
        },
        source_problem=(
            "https://github.com/potassco/pddl-instances/blob/master/"
            "ipc-1998/domains/logistics-round-2-strips/instances/instance-1.pddl"
        ),
    )


def make_instance_2() -> LogisticsCase:
    goal = Goal(
        "ipc1998_logistics_instance_2",
        "Deliver packages 5, 4, and 3 to their specified locations",
    )
    actions = (
        ("p5_load", "Load package5 into truck5", ("load-truck", "package5", "truck5", "city2-1")),
        ("p5_drive", "Drive truck5 to city2-2", ("drive-truck", "truck5", "city2-1", "city2-2", "city2")),
        ("p5_truck_unload", "Unload package5 at city2-2", ("unload-truck", "package5", "truck5", "city2-2")),
        ("p5_plane_fly_in", "Fly plane1 to city2-2", ("fly-airplane", "plane1", "city3-2", "city2-2")),
        ("p5_plane_load", "Load package5 into plane1", ("load-airplane", "package5", "plane1", "city2-2")),
        ("p5_plane_fly_out", "Fly plane1 to city3-2", ("fly-airplane", "plane1", "city2-2", "city3-2")),
        ("p5_plane_unload", "Unload package5 at city3-2", ("unload-airplane", "package5", "plane1", "city3-2")),
        ("p4_plane_in", "Fly plane1 to city1-2", ("fly-airplane", "plane1", "city3-2", "city1-2")),
        ("p4_plane_load", "Load package4 into plane1", ("load-airplane", "package4", "plane1", "city1-2")),
        ("p4_plane_out", "Fly plane1 to city2-2", ("fly-airplane", "plane1", "city1-2", "city2-2")),
        ("p4_plane_unload", "Unload package4 at city2-2", ("unload-airplane", "package4", "plane1", "city2-2")),
        ("p4_final_load", "Load package4 into truck5", ("load-truck", "package4", "truck5", "city2-2")),
        ("p4_final_drive", "Drive truck5 to city2-1", ("drive-truck", "truck5", "city2-2", "city2-1", "city2")),
        ("p4_final_unload", "Unload package4 at city2-1", ("unload-truck", "package4", "truck5", "city2-1")),
        ("p3_truck_load", "Load package3 into truck4", ("load-truck", "package3", "truck4", "city1-1")),
        ("p3_truck_drive", "Drive truck4 to city1-2", ("drive-truck", "truck4", "city1-1", "city1-2", "city1")),
        ("p3_truck_unload", "Unload package3 at city1-2", ("unload-truck", "package3", "truck4", "city1-2")),
        ("p3_plane_in", "Fly plane1 to city1-2", ("fly-airplane", "plane1", "city2-2", "city1-2")),
        ("p3_plane_load", "Load package3 into plane1", ("load-airplane", "package3", "plane1", "city1-2")),
        ("p3_plane_out", "Fly plane1 to city2-2", ("fly-airplane", "plane1", "city1-2", "city2-2")),
        ("p3_plane_unload", "Unload package3 at city2-2", ("unload-airplane", "package3", "plane1", "city2-2")),
        ("p3_final_drive_in", "Drive truck5 to city2-2", ("drive-truck", "truck5", "city2-1", "city2-2", "city2")),
        ("p3_final_load", "Load package3 into truck5", ("load-truck", "package3", "truck5", "city2-2")),
        ("p3_final_drive_out", "Drive truck5 to city2-1", ("drive-truck", "truck5", "city2-2", "city2-1", "city2")),
        ("p3_final_unload", "Unload package3 at city2-1", ("unload-truck", "package3", "truck5", "city2-1")),
    )
    subtasks: list[Subtask] = []
    action_by_id: dict[str, tuple[str, ...]] = {}
    previous: str | None = None
    for task_id, description, action in actions:
        subtasks.append(
            Subtask(
                subtask_id=task_id,
                description=description,
                depends_on=(previous,) if previous else (),
                completion_criteria=(f"verified:{task_id}",),
            )
        )
        action_by_id[task_id] = action
        previous = task_id

    locations = {
        f"city{city}-{suffix}": f"city{city}"
        for city in range(1, 4)
        for suffix in (1, 2)
    }
    return LogisticsCase(
        case_id="ipc1998_logistics_instance_2",
        goal=goal,
        subtasks=tuple(subtasks),
        action_by_id=action_by_id,
        initial=LogisticsState(
            at={
                "plane1": "city3-2",
                "truck6": "city3-1",
                "truck5": "city2-1",
                "truck4": "city1-1",
                "truck3": "city3-2",
                "truck2": "city1-2",
                "truck1": "city2-2",
                "package5": "city2-1",
                "package4": "city1-2",
                "package3": "city1-1",
                "package2": "city2-2",
                "package1": "city2-1",
            },
            in_vehicle={},
            in_city=locations,
            packages=frozenset(f"package{index}" for index in range(1, 6)),
            trucks=frozenset(f"truck{index}" for index in range(1, 7)),
            airplanes=frozenset({"plane1"}),
            airports=frozenset(f"city{city}-2" for city in range(1, 4)),
        ),
        goal_at={
            "package5": "city3-2",
            "package4": "city2-1",
            "package3": "city2-1",
        },
        source_problem=(
            "https://github.com/potassco/pddl-instances/blob/master/"
            "ipc-1998/domains/logistics-round-2-strips/instances/instance-2.pddl"
        ),
    )


def evaluate(case: LogisticsCase) -> dict[str, object]:
    tasks = decompose_goal(case.goal, case.subtasks)
    plan = build_plan(tasks)
    planned_order = [step.task_id for step in plan.steps]
    order_checks = []
    for offset in range(20):
        rotation = offset % len(tasks)
        rotated_tasks = tasks[rotation:] + tasks[:rotation]
        order_checks.append([step.task_id for step in build_plan(rotated_tasks).steps])

    state = copy.deepcopy(case.initial)
    applied: list[str] = []
    failure = None
    for step in plan.steps:
        task_id = step.task_id.split(".", 1)[1]
        try:
            state.apply(case.action_by_id[task_id])
            applied.append(task_id)
        except (KeyError, ValueError) as error:
            failure = str(error)
            break
    goal_reached = all(state.at.get(package) == location for package, location in case.goal_at.items())
    latencies = []
    for _ in range(50):
        start = time.perf_counter_ns()
        build_plan(tasks)
        latencies.append(time.perf_counter_ns() - start)

    return {
        "case_id": case.case_id,
        "source_problem": case.source_problem,
        "result": "valid" if failure is None and goal_reached and len(applied) == plan.task_count else "invalid",
        "step_count": plan.task_count,
        "actions_applied": len(applied),
        "goal_reached": goal_reached,
        "failure": failure,
        "reproducibility_input_orders_checked": len(order_checks),
        "plan_order_reproducible": all(order == planned_order for order in order_checks),
        "planner_median_latency_us_50_runs": round(statistics.median(latencies) / 1000, 2),
        "planned_order": planned_order,
        "planned_actions": [
            {
                "task_id": task_id,
                "operator": case.action_by_id[task_id.split(".", 1)[1]][0],
                "arguments": list(case.action_by_id[task_id.split(".", 1)[1]][1:]),
            }
            for task_id in planned_order
        ],
    }


def evaluate_wrong_city_failure(case: LogisticsCase) -> dict[str, object]:
    """Confirm that the verifier rejects a truck drive across city boundaries."""

    state = copy.deepcopy(case.initial)
    invalid_action = ("drive-truck", "truck1", "city1-1", "city2-1", "city1")
    try:
        state.apply(invalid_action)
        failure = None
    except ValueError as error:
        failure = str(error)

    repaired_state = copy.deepcopy(case.initial)
    repaired_action = ("drive-truck", "truck1", "city1-1", "city1-2", "city1")
    try:
        repaired_state.apply(repaired_action)
        repaired_action_valid = True
    except ValueError:
        repaired_action_valid = False

    return {
        "case_id": "logistics_fault_injection_wrong_city_drive",
        "invalid_action_rejected": failure is not None,
        "invalid_reason": failure,
        "repaired_local_drive_valid": repaired_action_valid,
    }


def main() -> None:
    first_case = make_instance_1()
    results = [
        evaluate(first_case),
        evaluate(make_instance_2()),
        evaluate_wrong_city_failure(first_case),
    ]
    output = Path(__file__).resolve().parents[1] / "reports" / "logistics_public_evaluation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
    print(f"Saved report: {output}")


if __name__ == "__main__":
    main()
