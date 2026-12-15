# Planner task types and data model

This is the proposed contract for Rini's Dec 12–14 planning design work. It
captures the role assignment and implementation needs; it has not been reviewed
with Yousuf, so treat the contract as a clear draft rather than a team-approved
API.

## Task types

| Type | Meaning | Current planner behavior |
| --- | --- | --- |
| `action` | Perform a bounded unit of work. | Scheduled after its prerequisites. |
| `decision` | Select a branch using an explicit condition. | Represented as a task; branch execution is future work. |
| `verification` | Check an output or state against a requirement. | Scheduled like any other task. |
| `recovery` | Repair, retry, or replan after a failure. | Category reserved for bounded recovery work later. |

`task_type` labels purpose. The baseline planner does not execute actions,
evaluate decision conditions, or perform recovery.

## Records

### Goal

- `goal_id: str` — stable identifier for the desired outcome.
- `description: str` — human-readable outcome.

### Subtask

- `subtask_id: str` — unique within the goal.
- `description: str` — one bounded unit of work.
- `task_type: TaskType` — action, decision, verification, or recovery.
- `depends_on: tuple[str, ...]` — prerequisite sibling IDs.

### Task

- `task_id: str` — namespaced as `<goal_id>.<subtask_id>`.
- `goal_id: str` and `goal_description: str` — parent goal reference and label.
- `description: str` — task detail.
- `task_type: TaskType` — purpose label.
- `depends_on: tuple[str, ...]` — prerequisite task IDs after namespacing.

### PlanStep

- `step_number: int` — one-based position in the generated plan.
- `task_id: str` — the task represented by this step.
- `description: str` and `task_type: TaskType` — task details.
- `depends_on: tuple[str, ...]` — prerequisites retained for the executor.

### Plan

- `goal_id: str` and `goal_description: str` — plan objective.
- `steps: tuple[PlanStep, ...]` — deterministic topological order.
- `task_count: int` — derived from the number of steps.

### DependencyGraph

- `tasks: dict[str, Task]` — task records indexed by ID.
- `prerequisites: dict[str, tuple[str, ...]]` — incoming prerequisite IDs.
- `dependents: dict[str, tuple[str, ...]]` — outgoing dependent IDs.

## Invariants and baseline behavior

1. IDs and descriptions cannot be blank; task IDs are unique.
2. Dependencies must refer to tasks in the same plan. Self-links and duplicate
   dependencies are rejected.
3. One plan covers one goal. A dependency cycle raises `PlanningError`.
4. Every task with no remaining prerequisite is ready. Ready tasks are selected
   by ascending task ID, giving repeatable output independent of input order.
5. Goal decomposition is explicit: the caller supplies subtasks. This baseline
   does not generate tasks from a free-form request.
6. Completion criteria, bounded replanning, and loop detection are implemented
   in `src/planner.py`. Persistent step status and action execution belong to
   the runtime layer and are not implemented here.

## Proposed interface for runtime alignment

```python
goal = Goal("planner_mvp", "Build a deterministic planning baseline")
subtasks = [
    Subtask("schema", "Define the shared data records", TaskType.ACTION),
    Subtask(
        "check_graph",
        "Validate prerequisites",
        TaskType.VERIFICATION,
        depends_on=("schema",),
    ),
]
tasks = decompose_goal(goal, subtasks)
plan = build_plan(tasks)
```

The runtime/verifier should consume `Plan.steps` in order, use `task_id` as the
stable step reference, and retain `depends_on` when reporting progress. The
runtime handshake with Yousuf remains to be confirmed outside this workspace.
