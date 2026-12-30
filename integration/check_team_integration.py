"""Integration checks against the runtime and verifier supplied to run_local."""

import time
import unittest

from ple_runtime.ids import RunContext
from ple_runtime.lifecycle import TaskRun
from verifier import check_plan
from src.planner import Goal, Subtask, decompose_goal
from src.team_integration import run_integrated


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tasks = decompose_goal(Goal("g", "Synthetic workflow"), (
            Subtask("a", "First", completion_criteria=("a_ok",)),
            Subtask("b", "Second", depends_on=("a",), completion_criteria=("b_ok",)),
        ))

    def run_case(self, verify, *, run=None, execute=None, checker=check_plan):
        return run_integrated(
            self.tasks, run=run or TaskRun(RunContext.create("g"), 10),
            check_plan=checker, execute=execute or (lambda step: step.task_id),
            verify=verify,
        )

    def test_real_plan_and_runtime(self):
        result = self.run_case(lambda step, _: {step.completion_criteria[0]: True})
        self.assertEqual(result["plan_check"]["status"], "PASS")
        self.assertEqual(result["runtime_state"], "done")
        self.assertEqual(result["execution"]["completed_task_ids"], ["g.a", "g.b"])

    def test_failed_criterion_blocks_dependents(self):
        result = self.run_case(lambda *_: {"a_ok": False})
        self.assertEqual(result["runtime_state"], "failed")
        self.assertEqual(result["execution"]["executed_task_ids"], ["g.a"])
        self.assertEqual(result["execution"]["completed_task_ids"], [])

    def test_structural_failure_prevents_execution(self):
        calls = []
        result = self.run_case(lambda *_: {}, checker=lambda _: {"status": "FAIL"},
                               execute=lambda step: calls.append(step.task_id))
        self.assertEqual(result["runtime_state"], "failed")
        self.assertEqual(calls, [])

    def test_cancellation(self):
        run = TaskRun(RunContext.create("g"), 10)
        run.cancel()
        result = self.run_case(lambda *_: {}, run=run)
        self.assertEqual(result["runtime_state"], "cancelled")

    def test_deadline(self):
        run = TaskRun(RunContext.create("g"), 0.01)
        result = self.run_case(lambda *_: {"a_ok": True}, run=run,
                               execute=lambda _: time.sleep(0.03))
        self.assertEqual(result["runtime_state"], "timed_out")


if __name__ == "__main__":
    unittest.main()
