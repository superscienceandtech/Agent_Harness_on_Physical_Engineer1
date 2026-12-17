# Step completion and bounded replanning

This extends the planner baseline with the Dec 19–22 execution-safety design.
The planner still does not run task actions itself; a runtime or verifier reports
whether each declared criterion passed.

## Completion rules

- Every `Subtask` can declare one or more stable completion-criterion names.
- The criteria are copied to the resulting `Task` and `PlanStep`.
- `evaluate_step_completion(step, results)` returns complete only when every
  criterion maps to `True` in the verifier result map.
- A missing criterion or a `False` result leaves the step incomplete and is
  returned in `unmet_criteria`.
- A step with no criteria stays incomplete. Define at least one criterion for
  each executable task.

The planner does not interpret free-text evidence. The verifier owns that
judgment and returns boolean results keyed by the criterion names.

## Retry and replan guard

`BoundedReplanner` defaults to at most three replacement plans and two attempts
per task. A caller can choose smaller limits for a specific workflow.

```python
guard = BoundedReplanner(max_replans=3, max_attempts_per_task=2)
attempt_number = guard.record_attempt("planner_mvp.build_deterministic_planner")
replacement = guard.replan(
    "completed:define_schema|failed:dependency_check",
    updated_tasks,
)
```

- `record_attempt(task_id)` increments that task's count and raises
  `PlanningError` before an attempt can exceed its configured bound.
- `replan(fingerprint, tasks)` refuses an empty fingerprint, an already-seen
  fingerprint, or a request after the replan limit. On acceptance, it generates
  a new deterministic plan and records the fingerprint.
- If the host's state-fingerprint or replan callback raises an exception,
  `run_plan` returns a `stopped` report with the callback error instead of
  letting the exception escape the runtime boundary.
- Fingerprints must describe the relevant execution state in a stable form.
  Include completed task IDs and a normalized failure/result code. If the
  runtime omits relevant state, loop detection can miss a repeated situation;
  if it includes volatile values, it can fail to recognize one.
- These limits bound planner requests and per-task attempts. They do not stop
  the wall clock or cancel an already-running external action.

## Resume after interruption

The host can pass saved successful task IDs through
`resume_completed_task_ids` when calling `run_plan`. Those steps are skipped,
and their dependents may continue once all other prerequisites are complete.
Saved IDs must belong to the current plan; unknown IDs produce an
`invalid_plan` report. Saved IDs must be non-empty strings, and every completed
task's prerequisites must also be present in saved state. The host owns durable
storage and should persist an ID only after its verifier confirms every
completion criterion. `src/resume_state.py` provides a versioned JSON-compatible
snapshot format; `schemas/resume-state-v1.schema.json` defines its wire shape.
The host still owns writing and reading that snapshot from a file or database.
Persist `BoundedReplanner.to_dict()` alongside it and restore with
`BoundedReplanner.from_dict()` to preserve per-task attempt limits, replan
counts, and seen fingerprints across process restarts. Its shape is defined by
`schemas/replanner-state-v1.schema.json`.

## Deliberate boundaries

The guard reports a limit or loop through `PlanningError`; the caller decides
whether to stop, request human review, or return a failure. It does not silently
retry, mark tasks complete, call tools, or execute generated plans.
