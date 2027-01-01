"""Check criterion binding independently of the optional solver package."""

import unittest

from src.criterion_handoff import CriterionHandoff
from src.planner import Goal, Subtask, TaskType, build_plan, decompose_goal


class CriterionBindingTests(unittest.TestCase):
    def setUp(self):
        tasks = decompose_goal(Goal("demo", "Allocate"), (
            Subtask("solve", "Solve", task_type=TaskType.DECISION,
                    completion_criteria=("feasible", "budget", "missing")),
        ))
        self.step = build_plan(tasks).steps[0]
        self.handoff = CriterionHandoff(
            {"demo.solve": {"limit": 5}},
            lambda request: {"status": "OPTIMAL", "amount": 7},
            {"demo.solve": {
                "feasible": lambda request, result: result["amount"] >= 0,
                "budget": lambda request, result: result["amount"] <= request["limit"],
            }},
        )

    def test_independent_decisions_and_missing_check(self):
        evidence = self.handoff.execute(self.step)
        self.assertEqual(self.handoff.verify(self.step, evidence),
                         {"feasible": True, "budget": False, "missing": False})

    def test_wrong_task_revision_and_status_do_not_pass(self):
        evidence = self.handoff.execute(self.step)
        for altered in ({**evidence, "task_id": "other.solve"},
                        {**evidence, "request_digest": "wrong"},
                        {**evidence, "solver_result": {"status": "TIMEOUT"}}):
            with self.subTest(evidence=altered):
                self.assertFalse(any(self.handoff.verify(self.step, altered).values()))
