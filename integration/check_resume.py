"""Check checkpoint resume with the supplied runtime and verifier."""

import unittest

from ple_runtime.ids import RunContext
from ple_runtime.lifecycle import TaskRun
from verifier import check_plan

from integration.resume_workflow import run_resume_demo
from src.planner import Goal, Subtask, build_plan, decompose_goal
from src.run_checkpoint import make_checkpoint
from src.team_integration import run_integrated


class ResumeIntegrationTests(unittest.TestCase):
    def test_resume_preserves_attempts_and_skips_verified_work(self):
        result = run_resume_demo()
        self.assertEqual(result["first_state"], "failed")
        self.assertEqual(result["resumed_state"], "done")
        self.assertEqual(result["executed_after_resume"], ["resume.double"])
        self.assertEqual(result["attempt_counts"]["resume.double"], 2)
        self.assertEqual(result["final_value"], 18)

    def test_invalid_checkpoint_never_executes(self):
        tasks = decompose_goal(Goal("g", "Example"), (
            Subtask("a", "First", completion_criteria=("done",)),))
        ctx = RunContext.create("g")
        checkpoint = make_checkpoint(build_plan(tasks), ctx.run_id, 1, [
            {"task_id": "g.a", "criterion_evidence": {"done": "local:1"}}])
        calls = []
        result = run_integrated(tasks, run=TaskRun(ctx, 10), check_plan=check_plan,
                                execute=lambda step: calls.append(step.task_id), verify=lambda *_: {},
                                checkpoint=checkpoint, plan_revision=2, verify_checkpoint=lambda *_: {})
        self.assertEqual(result["runtime_state"], "failed")
        self.assertEqual(calls, [])

    def test_unverified_checkpoint_never_executes(self):
        tasks = decompose_goal(Goal("g", "Example"), (
            Subtask("a", "First", completion_criteria=("done",)),))
        ctx = RunContext.create("g")
        checkpoint = make_checkpoint(build_plan(tasks), ctx.run_id, 1, [
            {"task_id": "g.a", "criterion_evidence": {"done": "local:1"}}])
        calls = []
        result = run_integrated(tasks, run=TaskRun(ctx, 10), check_plan=check_plan,
                                execute=lambda step: calls.append(step.task_id), verify=lambda *_: {},
                                checkpoint=checkpoint, verify_checkpoint=lambda *_: {"done": False})
        self.assertEqual(result["runtime_state"], "failed")
        self.assertEqual(calls, [])
