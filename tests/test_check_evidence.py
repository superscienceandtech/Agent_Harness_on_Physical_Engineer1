import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from integration.check_evidence import check_reports


class EvidenceCheckTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for domain, public_name, fault in (
            ("blocks", "public_task_evaluation.json", {
                "case_id": "fault_injection_missing_dependency", "initial_result": "invalid",
                "reworked_goal_reached": True, "repeated_state_replan_blocked": True,
                "attempt_limit_blocked": True}),
            ("logistics", "logistics_public_evaluation.json", {
                "case_id": "logistics_fault_injection_wrong_city_drive",
                "invalid_action_rejected": True, "repaired_local_drive_valid": True}),
        ):
            self.write(public_name, [{"case_id": domain, "result": "valid",
                       "goal_reached": True, "plan_order_reproducible": True,
                       "step_count": 2, "actions_applied": 2}, fault])
            self.write(f"{domain}_component_integration.json", {"cases": [{
                "case_id": domain, "passed": True, "goal_reached": True,
                "plan_check_status": "PASS", "execution_status": "completed",
                "runtime_state": "done", "executed_steps": 2}]})
        self.write("component_profile.json", {"cases": [
            {"case_id": domain, "all_passed": True, "runs": 2}
            for domain in ("blocks", "logistics")]})
        solver = {"passed": True}
        for name, state, status, decision in (
            ("feasible_case", "done", "OPTIMAL", True),
            ("infeasible_case", "failed", "INFEASIBLE", False),
        ):
            solver[name] = {"result": {"runtime_state": state},
                            "solver_evidence": [{"solver_result": {"status": status}}],
                            "criterion_decisions": [{"criteria": {"criterion": decision}}]}
        self.write("solver_component_integration.json", solver)

    def write(self, name, data):
        (self.root / name).write_text(json.dumps(data), encoding="utf-8")

    def test_consistent_reports(self):
        self.assertEqual(check_reports(self.root), [])

    def test_mismatched_step_count(self):
        name = "blocks_component_integration.json"
        data = json.loads((self.root / name).read_text(encoding="utf-8"))
        data["cases"][0]["executed_steps"] = 3
        self.write(name, data)
        self.assertTrue(any("step counts disagree" in e for e in check_reports(self.root)))

    def test_missing_report(self):
        (self.root / "component_profile.json").unlink()
        self.assertTrue(any("component_profile.json" in e for e in check_reports(self.root)))

    def test_failed_fault_injection(self):
        name = "logistics_public_evaluation.json"
        data = json.loads((self.root / name).read_text(encoding="utf-8"))
        data[-1]["invalid_action_rejected"] = False
        self.write(name, data)
        self.assertTrue(any("fault-injection" in e for e in check_reports(self.root)))


if __name__ == "__main__":
    unittest.main()
