"""Local snapshot persistence and resume checks."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.local_run_store import load_run_snapshot, save_run_snapshot
from src.planner import BoundedReplanner, Goal, PlanningError, Subtask, build_plan, decompose_goal
from src.run_checkpoint import make_checkpoint


class LocalRunStoreTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "run.json"
        self.plan = build_plan(decompose_goal(Goal("g", "Example"), (
            Subtask("a", "First", completion_criteria=("done",)),)))
        self.checkpoint = make_checkpoint(self.plan, "run-1", 1, [
            {"task_id": "g.a", "criterion_evidence": {"done": "ref:1"}}])
        self.guard = BoundedReplanner(max_attempts_per_task=2)
        self.guard.record_attempt("g.a")

    def save(self, **overrides):
        args = {"checkpoint": self.checkpoint, "replanner": self.guard,
                "evidence": {"ref:1": "verified"}, "deadline_utc": 200.0}
        args.update(overrides)
        save_run_snapshot(self.path, **args)

    def load(self, **overrides):
        args = {"plan": self.plan, "run_id": "run-1", "revision": 1, "now": 150.0,
                "verify": lambda step, refs, evidence: {key: evidence.get(ref) == "verified"
                                                        for key, ref in refs.items()}}
        args.update(overrides)
        return load_run_snapshot(self.path, **args)

    def test_round_trip_preserves_budget_and_guard(self):
        self.save()
        restored = self.load()
        self.assertEqual(restored.completed_task_ids, ("g.a",))
        self.assertEqual(restored.remaining_seconds, 50)
        self.assertEqual(restored.replanner.record_attempt("g.a"), 2)

    def test_expired_or_mismatched_runs_are_rejected(self):
        self.save()
        for args in ({"now": 200}, {"run_id": "other"}, {"revision": 2}):
            with self.subTest(args=args), self.assertRaises(PlanningError):
                self.load(**args)

    def test_missing_evidence_and_in_flight_work_block_resume(self):
        self.save(evidence={})
        with self.assertRaises(PlanningError):
            self.load()
        self.save(in_flight_task_ids=("g.a",))
        with self.assertRaisesRegex(PlanningError, "reconciliation"):
            self.load()

    def test_failed_serialization_preserves_previous_snapshot(self):
        self.save()
        with self.assertRaises((TypeError, ValueError)):
            self.save(evidence={"bad": float("nan")})
        self.assertEqual(self.load().completed_task_ids, ("g.a",))
