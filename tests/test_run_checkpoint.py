"""Regression coverage for the proposed run-bound checkpoint."""

import unittest

from src.planner import Goal, PlanningError, Subtask, build_plan, decompose_goal
from src.run_checkpoint import make_checkpoint, restore_checkpoint
from src.runtime_adapter import run_plan


class RunCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.tasks = decompose_goal(Goal("g", "Example"), (
            Subtask("a", "First", completion_criteria=("a_done",)),
            Subtask("b", "Second", depends_on=("a",), completion_criteria=("b_done",)),
        ))
        self.plan = build_plan(self.tasks)
        self.records = [{"task_id": "g.a", "criterion_evidence": {"a_done": "evidence:1"}}]
        self.checkpoint = make_checkpoint(self.plan, "run-1", 1, self.records)

    def restore(self, payload=None, **overrides):
        args = {"plan": self.plan, "run_id": "run-1", "revision": 1,
                "verify": lambda step, refs: {key: ref == "evidence:1" for key, ref in refs.items()}}
        args.update(overrides)
        return restore_checkpoint(self.checkpoint if payload is None else payload, **args)

    def test_resume_executes_only_remaining_step(self):
        executed = []
        report = run_plan(self.tasks, resume_completed_task_ids=self.restore(),
                          execute=lambda step: executed.append(step.task_id) or True,
                          verify=lambda step, result: {key: result for key in step.completion_criteria})
        self.assertEqual(report.status, "completed")
        self.assertEqual(executed, ["g.b"])

    def test_different_run_revision_or_plan_is_rejected(self):
        changed = build_plan(decompose_goal(Goal("g", "Changed"), (
            Subtask("a", "First", completion_criteria=("a_done",)),)))
        for overrides in ({"run_id": "run-2"}, {"revision": 2}, {"plan": changed}):
            with self.subTest(overrides=overrides), self.assertRaises(PlanningError):
                self.restore(**overrides)

    def test_missing_or_unverified_evidence_is_rejected(self):
        with self.assertRaises(PlanningError):
            self.restore(verify=lambda step, refs: {})
        with self.assertRaises(PlanningError):
            make_checkpoint(self.plan, "run-1", 1, [{"task_id": "g.a", "criterion_evidence": {}}])

    def test_dependencies_and_duplicates_are_rejected(self):
        for records in (self.records * 2,
                        [{"task_id": "g.b", "criterion_evidence": {"b_done": "evidence:2"}}]):
            with self.subTest(records=records), self.assertRaises(PlanningError):
                make_checkpoint(self.plan, "run-1", 1, records)

    def test_records_are_restored_in_dependency_order(self):
        tasks = decompose_goal(Goal("g", "Example"), (
            Subtask("z", "First", completion_criteria=("z_done",)),
            Subtask("a", "Second", depends_on=("z",), completion_criteria=("a_done",)),
        ))
        plan = build_plan(tasks)
        records = [{"task_id": "g.a", "criterion_evidence": {"a_done": "evidence:1"}},
                   {"task_id": "g.z", "criterion_evidence": {"z_done": "evidence:1"}}]
        checkpoint = make_checkpoint(plan, "run-1", 1, records)
        self.assertEqual(self.restore(checkpoint, plan=plan), ("g.z", "g.a"))

    def test_malformed_version_and_revision_are_rejected(self):
        for changes in ({"schema_version": True}, {"plan_revision": True}, {"extra": 1}):
            with self.subTest(changes=changes), self.assertRaises(PlanningError):
                self.restore({**self.checkpoint, **changes})
