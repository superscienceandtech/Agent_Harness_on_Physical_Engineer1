"""Reproducible comparison of the heap planner and sorted-list reference."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import platform
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.planner import Plan, PlanStep, Task, build_dependency_graph, build_plan


TASK_SIZES = (100, 500, 1500)
WARMUP_COUNT = 3
MEASURED_REPEATS = 15


def sorted_list_reference(tasks: list[Task]) -> Plan:
    """Reference scheduler matching the earlier pop(0)+sort strategy."""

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


def make_tasks(size: int, shape: str) -> list[Task]:
    """Create deterministic independent, chain, or three-layer DAGs."""

    if shape not in {"independent", "chain", "three_layer"}:
        raise ValueError(f"unknown graph shape: {shape}")
    width = (size + 2) // 3
    tasks: list[Task] = []
    for index in range(size):
        if shape == "chain" and index:
            dependencies = (f"profile.t{index - 1:05d}",)
        elif shape == "three_layer" and index >= width:
            dependencies = (f"profile.t{index - width:05d}",)
        else:
            dependencies = ()
        tasks.append(
            Task(
                task_id=f"profile.t{index:05d}",
                goal_id="profile",
                goal_description=f"Order {size} tasks in a {shape} graph",
                description=f"{shape} task {index}",
                depends_on=dependencies,
            )
        )
    return tasks


def _percentile(values: list[int], fraction: float) -> float:
    ordered = sorted(values)
    position = round((len(ordered) - 1) * fraction)
    return ordered[position] / 1000


def profile(size: int, shape: str) -> dict[str, object]:
    tasks = make_tasks(size, shape)
    schedulers = {
        "heap": build_plan,
        "sorted_list_reference": sorted_list_reference,
    }
    plans = {name: scheduler(tasks) for name, scheduler in schedulers.items()}
    orders = {
        name: tuple(step.task_id for step in plan.steps)
        for name, plan in plans.items()
    }
    if orders["heap"] != orders["sorted_list_reference"]:
        raise AssertionError(f"scheduler order differs for {shape} graph with {size} tasks")

    timings: dict[str, list[int]] = {name: [] for name in schedulers}
    for scheduler in schedulers.values():
        for _ in range(WARMUP_COUNT):
            scheduler(tasks)

    names = tuple(schedulers)
    for repeat in range(MEASURED_REPEATS):
        order = names if repeat % 2 == 0 else tuple(reversed(names))
        for name in order:
            started = time.perf_counter_ns()
            schedulers[name](tasks)
            timings[name].append(time.perf_counter_ns() - started)

    heap_median = statistics.median(timings["heap"]) / 1000
    reference_median = statistics.median(timings["sorted_list_reference"]) / 1000
    return {
        "graph_shape": shape,
        "task_count": size,
        "warmup_count_per_scheduler": WARMUP_COUNT,
        "measured_repeats_per_scheduler": MEASURED_REPEATS,
        "orders_identical": True,
        "heap_median_us": round(heap_median, 2),
        "heap_p25_us": round(_percentile(timings["heap"], 0.25), 2),
        "heap_p75_us": round(_percentile(timings["heap"], 0.75), 2),
        "sorted_list_reference_median_us": round(reference_median, 2),
        "reference_p25_us": round(_percentile(timings["sorted_list_reference"], 0.25), 2),
        "reference_p75_us": round(_percentile(timings["sorted_list_reference"], 0.75), 2),
        "reference_over_heap_speedup": round(reference_median / heap_median, 2),
    }


def main() -> None:
    result = {
        "schema_version": 2,
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "environment": {
            "python_version": sys.version.split()[0],
            "python_implementation": sys.implementation.name,
            "platform": platform.system(),
            "platform_release": platform.release(),
            "machine": platform.machine(),
            "processor": platform.processor() or None,
        },
        "scope": "planner-only; local deterministic DAGs; no runtime or solver calls",
        "method": (
            "Compare the heap scheduler with a sorted-list reference on identical "
            "plans. Confirm identical task order, warm up each scheduler, alternate "
            "measurement order, and report medians plus p25/p75."
        ),
        "results": [
            profile(size, shape)
            for shape in ("independent", "chain", "three_layer")
            for size in TASK_SIZES
        ],
        "limitations": [
            "Single-machine microbenchmark; results vary with interpreter and system load.",
            "The sorted-list implementation is a local reference for the prior queue strategy, not a captured production binary.",
            "Synthetic DAGs measure planner ordering only, not end-to-end agent performance.",
        ],
    }
    output = Path(__file__).resolve().parents[1] / "reports" / "scaling_profile.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"Saved profile: {output}")


if __name__ == "__main__":
    main()
