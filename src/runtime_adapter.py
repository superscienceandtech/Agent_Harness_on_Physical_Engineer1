"""Runtime boundary that connects plans to caller-provided executor/verifier.

This module is an integration adapter, not an executor for external tools. The
host application supplies callbacks for its own allowed actions and verifier.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from time import perf_counter_ns
from typing import Any

from .planner import (
    BoundedReplanner,
    PlanStep,
    PlanningError,
    StepCompletion,
    Task,
    build_plan,
    evaluate_step_completion,
)


Executor = Callable[[PlanStep], Any]
Verifier = Callable[[PlanStep, Any], Mapping[str, bool]]
ReplanCallback = Callable[
    [tuple[Task, ...], PlanStep, StepCompletion, tuple[str, ...]], Iterable[Task]
]
FingerprintBuilder = Callable[
    [tuple[Task, ...], PlanStep, StepCompletion, tuple[str, ...]], str
]


@dataclass(frozen=True)
class ExecutionReport:
    status: str
    completed_task_ids: tuple[str, ...]
    executed_task_ids: tuple[str, ...]
    failed_task_id: str | None
    unmet_criteria: tuple[str, ...]
    replan_count: int
    planned_step_count: int
    attempt_counts: dict[str, int]
    planner_latency_us: float
    message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a versioned JSON-compatible runtime report."""

        return {
            "schema_version": 1,
            "status": self.status,
            "completed_task_ids": list(self.completed_task_ids),
            "executed_task_ids": list(self.executed_task_ids),
            "failed_task_id": self.failed_task_id,
            "unmet_criteria": list(self.unmet_criteria),
            "replan_count": self.replan_count,
            "planned_step_count": self.planned_step_count,
            "attempt_counts": dict(self.attempt_counts),
            "planner_latency_us": self.planner_latency_us,
            "message": self.message,
        }


def run_plan(
    tasks: Iterable[Task],
    *,
    execute: Executor,
    verify: Verifier,
    resume_completed_task_ids: Iterable[str] = (),
    replanner: BoundedReplanner | None = None,
    replan_callback: ReplanCallback | None = None,
    fingerprint_state: FingerprintBuilder | None = None,
) -> ExecutionReport:
    """Run plan steps through injected callbacks and verify every completion.

    Completed tasks are retained across replans and skipped in replacement
    plans. A failed step stops execution unless a replan callback is provided.
    Any external action is entirely controlled by the supplied ``execute``
    callback; this adapter itself performs no tool or network operations.
    """

    guard = replanner or BoundedReplanner()
    active_tasks = tuple(tasks)
    completed: set[str] = set()
    resume_values = tuple(resume_completed_task_ids)
    invalid_resume_values = [
        value
        for value in resume_values
        if not isinstance(value, str) or not value.strip()
    ]
    saved_completed = {
        value
        for value in resume_values
        if isinstance(value, str) and value.strip()
    }
    executed: list[str] = []
    attempts: dict[str, int] = {}
    planned_steps = 0
    planner_time_ns = 0

    def make_plan(task_set: Iterable[Task]):
        nonlocal planned_steps, planner_time_ns
        started = perf_counter_ns()
        result = build_plan(task_set)
        planner_time_ns += perf_counter_ns() - started
        planned_steps += result.task_count
        return result

    try:
        plan = make_plan(active_tasks)
    except PlanningError as error:
        return ExecutionReport(
            status="invalid_plan",
            completed_task_ids=(),
            executed_task_ids=(),
            failed_task_id=None,
            unmet_criteria=(),
            replan_count=guard.replan_count,
            planned_step_count=planned_steps,
            attempt_counts=attempts,
            planner_latency_us=round(planner_time_ns / 1000, 2),
            message=str(error),
        )

    if invalid_resume_values:
        return ExecutionReport(
            status="invalid_plan",
            completed_task_ids=(),
            executed_task_ids=(),
            failed_task_id=None,
            unmet_criteria=(),
            replan_count=guard.replan_count,
            planned_step_count=planned_steps,
            attempt_counts=attempts,
            planner_latency_us=round(planner_time_ns / 1000, 2),
            message="saved completed task IDs must be non-empty strings",
        )

    unknown_completed = saved_completed - {step.task_id for step in plan.steps}
    if unknown_completed:
        return ExecutionReport(
            status="invalid_plan",
            completed_task_ids=(),
            executed_task_ids=(),
            failed_task_id=None,
            unmet_criteria=(),
            replan_count=guard.replan_count,
            planned_step_count=planned_steps,
            attempt_counts=attempts,
            planner_latency_us=round(planner_time_ns / 1000, 2),
            message=(
                "saved completed task IDs are absent from the current plan: "
                + ", ".join(sorted(unknown_completed))
            ),
        )
    inconsistent_completed = {
        step.task_id: tuple(
            dependency for dependency in step.depends_on
            if dependency not in saved_completed
        )
        for step in plan.steps
        if step.task_id in saved_completed
        and any(dependency not in saved_completed for dependency in step.depends_on)
    }
    if inconsistent_completed:
        details = "; ".join(
            f"{task_id} is missing completed prerequisites: {', '.join(missing)}"
            for task_id, missing in sorted(inconsistent_completed.items())
        )
        return ExecutionReport(
            status="invalid_plan",
            completed_task_ids=(),
            executed_task_ids=(),
            failed_task_id=None,
            unmet_criteria=(),
            replan_count=guard.replan_count,
            planned_step_count=planned_steps,
            attempt_counts=attempts,
            planner_latency_us=round(planner_time_ns / 1000, 2),
            message="saved completion state is inconsistent: " + details,
        )
    completed.update(saved_completed)

    while True:
        replan_requested = False
        for step in plan.steps:
            if step.task_id in completed:
                continue
            missing = tuple(dependency for dependency in step.depends_on if dependency not in completed)
            if missing:
                return ExecutionReport(
                    status="blocked",
                    completed_task_ids=tuple(sorted(completed)),
                    executed_task_ids=tuple(executed),
                    failed_task_id=step.task_id,
                    unmet_criteria=(),
                    replan_count=guard.replan_count,
                    planned_step_count=planned_steps,
                    attempt_counts=attempts,
                    planner_latency_us=round(planner_time_ns / 1000, 2),
                    message=f"prerequisites are incomplete: {', '.join(missing)}",
                )

            try:
                attempts[step.task_id] = guard.record_attempt(step.task_id)
            except PlanningError as error:
                return ExecutionReport(
                    status="stopped",
                    completed_task_ids=tuple(sorted(completed)),
                    executed_task_ids=tuple(executed),
                    failed_task_id=step.task_id,
                    unmet_criteria=(),
                    replan_count=guard.replan_count,
                    planned_step_count=planned_steps,
                    attempt_counts=attempts,
                    planner_latency_us=round(planner_time_ns / 1000, 2),
                    message=str(error),
                )

            executed.append(step.task_id)
            callback_error = None
            try:
                execution_result = execute(step)
                criterion_results = dict(verify(step, execution_result))
                completion = evaluate_step_completion(step, criterion_results)
            except Exception as error:
                callback_error = f"{type(error).__name__}: {error}"
                failed_criteria = step.completion_criteria or ("<callback failed>",)
                completion = StepCompletion(
                    task_id=step.task_id,
                    is_complete=False,
                    unmet_criteria=failed_criteria,
                )
            if completion.is_complete:
                completed.add(step.task_id)
                continue

            if replan_callback is None:
                return ExecutionReport(
                    status="needs_replan",
                    completed_task_ids=tuple(sorted(completed)),
                    executed_task_ids=tuple(executed),
                    failed_task_id=step.task_id,
                    unmet_criteria=completion.unmet_criteria,
                    replan_count=guard.replan_count,
                    planned_step_count=planned_steps,
                    attempt_counts=attempts,
                    planner_latency_us=round(planner_time_ns / 1000, 2),
                    message=(
                        f"executor/verifier callback failed: {callback_error}"
                        if callback_error
                        else "step did not meet every completion criterion"
                    ),
                )

            completed_snapshot = tuple(sorted(completed))
            try:
                if fingerprint_state is not None:
                    fingerprint = fingerprint_state(
                        active_tasks, step, completion, completed_snapshot
                    )
                else:
                    fingerprint = (
                        f"completed={','.join(completed_snapshot)}|"
                        f"failed={step.task_id}|"
                        f"unmet={','.join(completion.unmet_criteria)}"
                    )
                active_tasks = tuple(
                    replan_callback(
                        active_tasks,
                        step,
                        completion,
                        tuple(sorted(completed)),
                    )
                )
                started = perf_counter_ns()
                plan = guard.replan(fingerprint, active_tasks)
                planner_time_ns += perf_counter_ns() - started
                planned_steps += plan.task_count
            except PlanningError as error:
                return ExecutionReport(
                    status="stopped",
                    completed_task_ids=tuple(sorted(completed)),
                    executed_task_ids=tuple(executed),
                    failed_task_id=step.task_id,
                    unmet_criteria=completion.unmet_criteria,
                    replan_count=guard.replan_count,
                    planned_step_count=planned_steps,
                    attempt_counts=attempts,
                    planner_latency_us=round(planner_time_ns / 1000, 2),
                    message=(
                        f"executor/verifier callback failed ({callback_error}); {error}"
                        if callback_error
                        else str(error)
                    ),
                )
            except Exception as error:
                return ExecutionReport(
                    status="stopped",
                    completed_task_ids=tuple(sorted(completed)),
                    executed_task_ids=tuple(executed),
                    failed_task_id=step.task_id,
                    unmet_criteria=completion.unmet_criteria,
                    replan_count=guard.replan_count,
                    planned_step_count=planned_steps,
                    attempt_counts=attempts,
                    planner_latency_us=round(planner_time_ns / 1000, 2),
                    message=(
                        f"replanning callback failed ({callback_error}); "
                        f"{type(error).__name__}: {error}"
                        if callback_error
                        else f"replan setup failed: {type(error).__name__}: {error}"
                    ),
                )
            replan_requested = True
            break

        if replan_requested:
            continue
        return ExecutionReport(
            status="completed",
            completed_task_ids=tuple(sorted(completed)),
            executed_task_ids=tuple(executed),
            failed_task_id=None,
            unmet_criteria=(),
            replan_count=guard.replan_count,
            planned_step_count=planned_steps,
            attempt_counts=attempts,
            planner_latency_us=round(planner_time_ns / 1000, 2),
        )
