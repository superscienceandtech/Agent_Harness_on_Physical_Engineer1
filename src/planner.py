"""Typed task decomposition and deterministic planning baseline for Rini."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from heapq import heapify, heappop, heappush
from typing import Iterable


class TaskType(StrEnum):
    """Functional categories used to describe a planner task."""

    ACTION = "action"
    DECISION = "decision"
    VERIFICATION = "verification"
    RECOVERY = "recovery"


@dataclass(frozen=True)
class Goal:
    """Desired outcome that will be decomposed into tasks."""

    goal_id: str
    description: str

    def __post_init__(self) -> None:
        if not self.goal_id.strip():
            raise ValueError("goal_id must not be empty")
        if not self.description.strip():
            raise ValueError(f"goal {self.goal_id!r} needs a description")


@dataclass(frozen=True)
class Subtask:
    """A child task in an explicit goal breakdown.

    Dependencies refer to sibling subtask IDs and are namespaced during
    decomposition.
    """

    subtask_id: str
    description: str
    task_type: TaskType = TaskType.ACTION
    depends_on: tuple[str, ...] = ()
    completion_criteria: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.subtask_id.strip():
            raise ValueError("subtask_id must not be empty")
        if not self.description.strip():
            raise ValueError(f"subtask {self.subtask_id!r} needs a description")
        if len(set(self.depends_on)) != len(self.depends_on):
            raise ValueError(f"subtask {self.subtask_id!r} has duplicate dependencies")
        if any(not criterion.strip() for criterion in self.completion_criteria):
            raise ValueError("completion criteria must not be empty strings")


@dataclass(frozen=True)
class Task:
    """Planner task with a parent goal, type, prerequisites, and criteria."""

    task_id: str
    goal_id: str
    goal_description: str
    description: str
    task_type: TaskType = TaskType.ACTION
    depends_on: tuple[str, ...] = ()
    completion_criteria: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.task_id.strip():
            raise ValueError("task_id must not be empty")
        if not self.goal_id.strip() or not self.goal_description.strip():
            raise ValueError(f"task {self.task_id!r} needs its parent goal")
        if not self.description.strip():
            raise ValueError(f"task {self.task_id!r} needs a description")
        if len(set(self.depends_on)) != len(self.depends_on):
            raise ValueError(f"task {self.task_id!r} has duplicate dependencies")
        if any(not criterion.strip() for criterion in self.completion_criteria):
            raise ValueError("completion criteria must not be empty strings")


@dataclass(frozen=True)
class PlanStep:
    """One ordered task in a plan; step numbers are one based."""

    step_number: int
    task_id: str
    description: str
    task_type: TaskType
    depends_on: tuple[str, ...]
    completion_criteria: tuple[str, ...]


@dataclass(frozen=True)
class Plan:
    """Ordered plan produced for one goal."""

    goal_id: str
    goal_description: str
    steps: tuple[PlanStep, ...]

    @property
    def task_count(self) -> int:
        return len(self.steps)


@dataclass(frozen=True)
class StepCompletion:
    """Result of checking a step's criteria against verifier results."""

    task_id: str
    is_complete: bool
    unmet_criteria: tuple[str, ...]


@dataclass(frozen=True)
class DependencyGraph:
    """Validated task graph with prerequisite and dependent adjacency lists."""

    tasks: dict[str, Task]
    prerequisites: dict[str, tuple[str, ...]]
    dependents: dict[str, tuple[str, ...]]


class PlanningError(ValueError):
    """Raised when tasks do not form a valid dependency graph or plan."""


def decompose_goal(goal: Goal, subtasks: Iterable[Subtask]) -> tuple[Task, ...]:
    """Convert an explicit sibling-task breakdown into namespaced planner tasks.

    This deterministic boundary does not use a language model to invent tasks;
    a caller supplies the proposed breakdown and this function validates it.
    """

    children = tuple(subtasks)
    if not children:
        raise PlanningError(f"goal {goal.goal_id!r} must contain at least one subtask")

    ids = [child.subtask_id for child in children]
    if len(ids) != len(set(ids)):
        raise PlanningError("subtask IDs must be unique within their goal")
    full_ids = {child_id: f"{goal.goal_id}.{child_id}" for child_id in ids}
    tasks = tuple(
        Task(
            task_id=full_ids[child.subtask_id],
            goal_id=goal.goal_id,
            goal_description=goal.description,
            description=child.description,
            task_type=child.task_type,
            depends_on=tuple(
                full_ids.get(dependency, f"{goal.goal_id}.{dependency}")
                for dependency in child.depends_on
            ),
            completion_criteria=child.completion_criteria,
        )
        for child in children
    )
    build_dependency_graph(tasks)
    return tasks


def validate_tasks(tasks: Iterable[Task]) -> dict[str, Task]:
    """Index tasks by ID and reject duplicates, unknown links, and self-links."""

    by_id: dict[str, Task] = {}
    for task in tasks:
        if task.task_id in by_id:
            raise PlanningError(f"duplicate task_id: {task.task_id!r}")
        by_id[task.task_id] = task

    for task in by_id.values():
        for dependency in task.depends_on:
            if dependency not in by_id:
                raise PlanningError(
                    f"task {task.task_id!r} depends on unknown task {dependency!r}"
                )
            if dependency == task.task_id:
                raise PlanningError(f"task {task.task_id!r} depends on itself")
    return by_id


def build_dependency_graph(tasks: Iterable[Task]) -> DependencyGraph:
    """Build an explicit prerequisite/dependent graph from validated tasks."""

    by_id = validate_tasks(tasks)
    goal_pairs = {
        (task.goal_id, task.goal_description) for task in by_id.values()
    }
    if len(goal_pairs) > 1:
        raise PlanningError("one plan may contain tasks for only one goal")

    dependents: dict[str, list[str]] = {task_id: [] for task_id in by_id}
    prerequisites = {
        task_id: tuple(sorted(task.depends_on)) for task_id, task in by_id.items()
    }
    for task in by_id.values():
        for dependency in task.depends_on:
            dependents[dependency].append(task.task_id)

    return DependencyGraph(
        tasks=by_id,
        prerequisites=prerequisites,
        dependents={
            task_id: tuple(sorted(children))
            for task_id, children in dependents.items()
        },
    )


def build_plan(tasks: Iterable[Task]) -> Plan:
    """Return a stable topological plan, resolving ties by task ID.

    Raises PlanningError on dependency cycles. Repeated calls with the same
    task set produce the same order regardless of input ordering.
    """

    graph = build_dependency_graph(tasks)
    by_id = graph.tasks
    if by_id:
        first_task = next(iter(by_id.values()))
        goal_id = first_task.goal_id
        goal_description = first_task.goal_description
    else:
        raise PlanningError("cannot build a plan without tasks")

    remaining = {
        task_id: len(graph.prerequisites[task_id]) for task_id in by_id
    }
    ready = [task_id for task_id, count in remaining.items() if count == 0]
    heapify(ready)
    ordered: list[str] = []
    while ready:
        current = heappop(ready)
        ordered.append(current)
        for child_id in graph.dependents[current]:
            remaining[child_id] -= 1
            if remaining[child_id] == 0:
                heappush(ready, child_id)

    if len(ordered) != len(by_id):
        blocked = sorted(task_id for task_id, count in remaining.items() if count > 0)
        cycle_nodes = _find_cycle_nodes(graph, set(blocked))
        downstream = sorted(set(blocked) - cycle_nodes)
        details = f"dependency cycle detected in: {', '.join(sorted(cycle_nodes))}"
        if downstream:
            details += f"; blocked downstream tasks: {', '.join(downstream)}"
        raise PlanningError(details)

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
    return Plan(goal_id=goal_id, goal_description=goal_description, steps=steps)


def _find_cycle_nodes(graph: DependencyGraph, candidates: set[str]) -> set[str]:
    """Return only nodes in cyclic strongly connected components."""

    visited: set[str] = set()
    finish_order: list[str] = []
    for root in sorted(candidates):
        if root in visited:
            continue
        visited.add(root)
        stack = [(root, iter(child for child in graph.dependents[root] if child in candidates))]
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                finish_order.append(node)
                stack.pop()
            elif child not in visited:
                visited.add(child)
                stack.append(
                    (child, iter(next_child for next_child in graph.dependents[child]
                                 if next_child in candidates))
                )

    assigned: set[str] = set()
    cycle_nodes: set[str] = set()
    for root in reversed(finish_order):
        if root in assigned:
            continue
        component: set[str] = set()
        stack = [root]
        assigned.add(root)
        while stack:
            node = stack.pop()
            component.add(node)
            for parent in graph.prerequisites[node]:
                if parent in candidates and parent not in assigned:
                    assigned.add(parent)
                    stack.append(parent)
        if len(component) > 1 or any(
            node in graph.dependents[node] for node in component
        ):
            cycle_nodes.update(component)
    return cycle_nodes


def evaluate_step_completion(
    step: PlanStep,
    criterion_results: dict[str, bool],
) -> StepCompletion:
    """Mark a step complete only when every declared criterion passes.

    Missing verifier results count as unmet. An empty criteria list cannot
    complete a step, so callers must define at least one criterion per step.
    """

    unmet = tuple(
        criterion
        for criterion in step.completion_criteria
        if criterion_results.get(criterion) is not True
    )
    return StepCompletion(
        task_id=step.task_id,
        is_complete=bool(step.completion_criteria) and not unmet,
        unmet_criteria=unmet,
    )


class BoundedReplanner:
    """Limit retries and replan requests, rejecting repeated state fingerprints."""

    def __init__(self, max_replans: int = 3, max_attempts_per_task: int = 2) -> None:
        if max_replans < 0:
            raise ValueError("max_replans cannot be negative")
        if max_attempts_per_task < 1:
            raise ValueError("max_attempts_per_task must be at least one")
        self.max_replans = max_replans
        self.max_attempts_per_task = max_attempts_per_task
        self._replans = 0
        self._attempts: dict[str, int] = {}
        self._seen_state_fingerprints: set[str] = set()

    @property
    def replan_count(self) -> int:
        return self._replans

    def to_dict(self) -> dict[str, object]:
        """Return a stable snapshot so attempt and loop guards survive restarts."""

        return {
            "schema_version": 1,
            "max_replans": self.max_replans,
            "max_attempts_per_task": self.max_attempts_per_task,
            "replan_count": self._replans,
            "attempt_counts": dict(sorted(self._attempts.items())),
            "seen_state_fingerprints": sorted(self._seen_state_fingerprints),
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> BoundedReplanner:
        """Validate and restore the bounded retry/replan state."""

        if not isinstance(payload, Mapping):
            raise PlanningError("replanner state must be a JSON object")
        fields = {
            "schema_version",
            "max_replans",
            "max_attempts_per_task",
            "replan_count",
            "attempt_counts",
            "seen_state_fingerprints",
        }
        missing = fields - set(payload)
        unexpected = set(payload) - fields
        if missing or unexpected:
            details = []
            if missing:
                details.append("missing: " + ", ".join(sorted(missing)))
            if unexpected:
                details.append("unexpected: " + ", ".join(sorted(unexpected)))
            raise PlanningError("invalid replanner state fields (" + "; ".join(details) + ")")
        if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
            raise PlanningError("unsupported replanner state schema_version")

        max_replans = payload["max_replans"]
        max_attempts = payload["max_attempts_per_task"]
        replan_count = payload["replan_count"]
        if type(max_replans) is not int or max_replans < 0:
            raise PlanningError("max_replans must be a non-negative integer")
        if type(max_attempts) is not int or max_attempts < 1:
            raise PlanningError("max_attempts_per_task must be a positive integer")
        if type(replan_count) is not int or not 0 <= replan_count <= max_replans:
            raise PlanningError("replan_count must be within the configured limit")

        attempts = payload["attempt_counts"]
        if not isinstance(attempts, Mapping) or any(
            not isinstance(task_id, str)
            or not task_id.strip()
            or type(count) is not int
            or not 1 <= count <= max_attempts
            for task_id, count in attempts.items()
        ):
            raise PlanningError("attempt_counts must map task IDs to valid bounded counts")

        fingerprints = payload["seen_state_fingerprints"]
        if not isinstance(fingerprints, list) or any(
            not isinstance(value, str) or not value.strip()
            for value in fingerprints
        ):
            raise PlanningError("seen_state_fingerprints must be a list of non-empty strings")
        if len(fingerprints) != len(set(fingerprints)) or len(fingerprints) != replan_count:
            raise PlanningError("seen fingerprints must be unique and match replan_count")

        restored = cls(max_replans=max_replans, max_attempts_per_task=max_attempts)
        restored._replans = replan_count
        restored._attempts = dict(attempts)
        restored._seen_state_fingerprints = set(fingerprints)
        return restored

    def record_attempt(self, task_id: str) -> int:
        """Record one execution attempt and fail when its limit is exceeded."""

        if not task_id.strip():
            raise ValueError("task_id must not be empty")
        attempts = self._attempts.get(task_id, 0) + 1
        if attempts > self.max_attempts_per_task:
            raise PlanningError(
                f"attempt limit reached for task {task_id!r} "
                f"({self.max_attempts_per_task})"
            )
        self._attempts[task_id] = attempts
        return attempts

    def replan(self, state_fingerprint: str, tasks: Iterable[Task]) -> Plan:
        """Build one replacement plan unless bounded or repeated-state guards fire.

        The caller supplies a stable fingerprint of relevant execution state,
        such as sorted completed IDs plus the current failure code.
        """

        if not state_fingerprint.strip():
            raise ValueError("state_fingerprint must not be empty")
        if state_fingerprint in self._seen_state_fingerprints:
            raise PlanningError("replanning loop detected: state has already been seen")
        if self._replans >= self.max_replans:
            raise PlanningError(f"replan limit reached ({self.max_replans})")

        replacement = build_plan(tasks)
        self._seen_state_fingerprints.add(state_fingerprint)
        self._replans += 1
        return replacement
