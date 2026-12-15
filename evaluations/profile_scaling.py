"""Compare the stable heap scheduler with its earlier sorted-list baseline."""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.planner import (
    Plan,
    PlanStep,
    Task,
    build_dependency_graph,
    build_plan,
)


def sorted_list_reference(tasks: list[Task]) -> Plan:
    """Reference scheduler matching the previous pop(0)+sort strategy."""

    graph = build_dependency_graph(tasks)
    by_id = graph.tasks
    first = next(iter(by_id.values()))
    remaining = {task_id: len(graph.prerequisites[task_id]) for task_id in by_id}
    ready = sorted(task_id for task_id, count in remaining.items() if count == 0)
    ordered: list[str] = []
    while ready:
        current = ready.pop(0)
        ordered.append(current)
        for child_id in graph.dependents[current]:
            remaining[child_id] -= 1
            if remaining[child_id] == 0:
                ready.append(child_id)
        ready.sort()
    if len(ordered) != len(by_id):
        raise ValueError("profile graph unexpectedly contains a cycle")
    steps = tuple(
        PlanStep(
            step_number=index,
            task_id=task_id,
            description=by_id[task_id].description,
            task_type=by_id[task_id].task_type,
            depends_on=graph.prerequisites[task_id],
            completion_criteria=by_id[task_id].completion_criteria,
        )
        for index, task_id in enumerate(ordered, start=1)
    )
    return Plan(first.goal_id, first.goal_description, steps)


def profile(size: int, repeats: int = 11) -> dict[str, object]:
    tasks = [
        Task(
            task_id=f"profile.t{index:05d}",
            goal_id="profile",
            goal_description=f"Order {size} independent tasks",
            description=f"Independent task {index}",
        )
        for index in range(size)
    ]
    heap_plan = build_plan(tasks)
    list_plan = sorted_list_reference(tasks)
    heap_order = [step.task_id for step in heap_plan.steps]
    list_order = [step.task_id for step in list_plan.steps]
    if heap_order != list_order:
        raise AssertionError(f"scheduler order differs for size {size}")

    timings: dict[str, list[int]] = {"heap": [], "sorted_list_reference": []}
    for _ in range(repeats):
        for name, scheduler in (
            ("heap", build_plan),
            ("sorted_list_reference", sorted_list_reference),
        ):
            started = time.perf_counter_ns()
            scheduler(tasks)
            timings[name].append(time.perf_counter_ns() - started)
    heap_us = statistics.median(timings["heap"]) / 1000
    list_us = statistics.median(timings["sorted_list_reference"]) / 1000
    return {
        "task_count": size,
        "repeat_count": repeats,
        "orders_identical": True,
        "heap_median_us": round(heap_us, 2),
        "sorted_list_reference_median_us": round(list_us, 2),
        "reference_over_heap_speedup": round(list_us / heap_us, 2),
    }


def main() -> None:
    result = {
        "scope": "planner-only; independent-task DAGs; one local machine",
        "sizes": [profile(size) for size in (100, 500, 1500)],
        "note": "Microbenchmark only; timings are environment-dependent.",
    }
    output = Path(__file__).resolve().parents[1] / "reports" / "scaling_profile.json"
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"Saved profile: {output}")


if __name__ == "__main__":
    main()
