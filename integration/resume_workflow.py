"""Local interruption and resume example with persisted planner state."""

from pathlib import Path
from tempfile import TemporaryDirectory
import time

from ple_runtime.ids import RunContext
from ple_runtime.lifecycle import TaskRun
from verifier import check_plan

from src.planner import BoundedReplanner, Goal, Subtask, build_plan, decompose_goal
from src.run_checkpoint import make_checkpoint
from src.local_run_store import load_run_snapshot, save_run_snapshot
from src.team_integration import run_integrated


def run_resume_demo():
    tasks = decompose_goal(Goal("resume", "Calculate a two-step result"), (
        Subtask("sum", "Add 4 and 5", completion_criteria=("sum_correct",)),
        Subtask("double", "Double the sum", depends_on=("sum",),
                completion_criteria=("double_correct",)),
    ))
    plan = build_plan(tasks)
    ctx = RunContext.create(plan.goal_id)
    guard = BoundedReplanner(max_replans=1, max_attempts_per_task=2)
    values, evidence, executed = {}, {}, []

    def execute(step):
        executed.append(step.task_id)
        if step.task_id == "resume.sum":
            values[step.task_id] = 4 + 5
        else:
            values[step.task_id] = 2 * values["resume.sum"]
        return values[step.task_id]

    def verify(step, value):
        expected = 9 if step.task_id == "resume.sum" else 18
        return {step.completion_criteria[0]: value == expected}

    def first_verify(step, value):
        if step.task_id == "resume.double":
            return {"double_correct": False}
        return verify(step, value)

    first_run = TaskRun(ctx, 10)
    first = run_integrated(tasks, run=first_run, check_plan=check_plan,
                           execute=execute, verify=first_verify, replanner=guard)
    completed = first["execution"]["completed_task_ids"]
    for task_id in completed:
        criterion = "sum_correct" if task_id == "resume.sum" else "double_correct"
        evidence[f"local:{task_id}"] = [task_id, criterion, values[task_id]]
    records = [{"task_id": task_id, "criterion_evidence": {
        "sum_correct" if task_id == "resume.sum" else "double_correct": f"local:{task_id}"
    }} for task_id in completed]
    checkpoint = make_checkpoint(plan, ctx.run_id, 1, records)
    def verify_saved(step, refs, saved_evidence):
        return {criterion: saved_evidence.get(ref) == [
            step.task_id, criterion, 9 if step.task_id == "resume.sum" else 18
        ] for criterion, ref in refs.items()}

    with TemporaryDirectory() as directory:
        path = Path(directory) / "run.json"
        save_run_snapshot(path, checkpoint=checkpoint, replanner=guard, evidence=evidence,
                          deadline_utc=time.time() + first_run.remaining())
        restored = load_run_snapshot(path, plan=plan, run_id=ctx.run_id, revision=1,
                                     verify=verify_saved)

    executed.clear()
    resumed = run_integrated(
        tasks, run=TaskRun(ctx, restored.remaining_seconds), check_plan=check_plan, execute=execute, verify=verify,
        checkpoint=checkpoint, plan_revision=1,
        verify_checkpoint=lambda step, refs: verify_saved(step, refs, restored.evidence),
        replanner=restored.replanner,
    )
    return {"first_state": first["runtime_state"], "resumed_state": resumed["runtime_state"],
            "executed_after_resume": executed, "attempt_counts": resumed["execution"]["attempt_counts"],
            "final_value": values.get("resume.double")}
