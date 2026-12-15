from __future__ import annotations

import unittest

from evaluations.run_public_cases import CASES, evaluate_case, evaluate_fault_and_rework
from src.planner import (
    BoundedReplanner,
    Goal,
    PlanningError,
    Subtask,
    Task,
    TaskType,
    build_plan,
    decompose_goal,
    evaluate_step_completion,
)
from src.runtime_adapter import run_plan
from src.service import check_step_result, plan_goal_request
from src.serialization import (
    goal_request_from_dict,
    goal_request_to_dict,
    plan_from_dict,
    plan_to_dict,
    verification_from_dict,
    verification_to_dict,
)


class PlannerRegressionTests(unittest.TestCase):
    def test_plan_is_stable_for_reordered_input(self) -> None:
        goal = Goal("g", "sample")
        tasks = decompose_goal(
            goal,
            [
                Subtask("b", "second", depends_on=("a",)),
                Subtask("a", "first"),
                Subtask("c", "independent"),
            ],
        )
        forward = build_plan(tasks)
        reverse = build_plan(reversed(tasks))
        self.assertEqual(
            [step.task_id for step in forward.steps],
            [step.task_id for step in reverse.steps],
        )

    def test_unknown_dependency_is_rejected(self) -> None:
        tasks = [Task("g.a", "g", "goal", "task", depends_on=("g.missing",))]
        with self.assertRaisesRegex(PlanningError, "unknown task"):
            build_plan(tasks)

    def test_dependency_cycle_is_rejected(self) -> None:
        tasks = [
            Task("g.a", "g", "goal", "A", depends_on=("g.b",)),
            Task("g.b", "g", "goal", "B", depends_on=("g.a",)),
            Task("g.c", "g", "goal", "C", depends_on=("g.b",)),
        ]
        with self.assertRaisesRegex(
            PlanningError,
            "cycle detected in: g.a, g.b; blocked downstream tasks: g.c",
        ):
            build_plan(tasks)

    def test_duplicate_task_id_is_rejected(self) -> None:
        tasks = [
            Task("g.a", "g", "goal", "first"),
            Task("g.a", "g", "goal", "duplicate"),
        ]
        with self.assertRaisesRegex(PlanningError, "duplicate task_id"):
            build_plan(tasks)

    def test_mixed_goals_are_rejected(self) -> None:
        tasks = [
            Task("g1.a", "g1", "goal one", "first"),
            Task("g2.b", "g2", "goal two", "second"),
        ]
        with self.assertRaisesRegex(PlanningError, "only one goal"):
            build_plan(tasks)

    def test_step_completion_requires_all_criteria(self) -> None:
        goal = Goal("g", "sample")
        step = build_plan(
            decompose_goal(
                goal,
                [Subtask("a", "verify", TaskType.VERIFICATION,
                         completion_criteria=("result_saved", "result_checked"))],
            )
        ).steps[0]
        result = evaluate_step_completion(
            step, {"result_saved": True, "result_checked": False}
        )
        self.assertFalse(result.is_complete)
        self.assertEqual(result.unmet_criteria, ("result_checked",))
        self.assertTrue(
            evaluate_step_completion(
                step, {"result_saved": True, "result_checked": True}
            ).is_complete
        )

    def test_step_without_criteria_cannot_be_complete(self) -> None:
        step = build_plan(decompose_goal(Goal("g", "sample"), [Subtask("a", "do it")])).steps[0]
        result = evaluate_step_completion(step, {})
        self.assertFalse(result.is_complete)

    def test_replanner_bounds_attempts_and_detects_repeated_state(self) -> None:
        goal = Goal("g", "sample")
        tasks = decompose_goal(goal, [Subtask("a", "do it")])
        guard = BoundedReplanner(max_replans=1, max_attempts_per_task=1)
        self.assertEqual(guard.record_attempt("g.a"), 1)
        with self.assertRaisesRegex(PlanningError, "attempt limit"):
            guard.record_attempt("g.a")
        guard.replan("state-a", tasks)
        with self.assertRaisesRegex(PlanningError, "loop detected"):
            guard.replan("state-a", tasks)
        with self.assertRaisesRegex(PlanningError, "replan limit"):
            guard.replan("state-b", tasks)

    def test_public_blocks_cases_reach_their_goals(self) -> None:
        for case in CASES:
            with self.subTest(case=case.case_id):
                self.assertEqual(evaluate_case(case)["result"], "valid")

    def test_invalid_dependency_is_recorded_then_reworked(self) -> None:
        result = evaluate_fault_and_rework()
        self.assertEqual(result["initial_result"], "invalid")
        self.assertTrue(result["reworked_goal_reached"])

    def test_runtime_adapter_runs_and_verifies_steps(self) -> None:
        tasks = decompose_goal(
            Goal("runtime", "Finish a checked task"),
            [
                Subtask("work", "Do work", completion_criteria=("work_done",)),
                Subtask(
                    "check",
                    "Check work",
                    task_type=TaskType.VERIFICATION,
                    depends_on=("work",),
                    completion_criteria=("check_passed",),
                ),
            ],
        )
        report = run_plan(
            tasks,
            execute=lambda step: True,
            verify=lambda step, result: {
                criterion: result is True for criterion in step.completion_criteria
            },
        )
        self.assertEqual(report.status, "completed")
        self.assertEqual(len(report.completed_task_ids), 2)

    def test_runtime_adapter_reworks_failure_and_completes(self) -> None:
        goal = Goal("runtime", "Finish a checked task")
        tasks = decompose_goal(
            goal,
            [
                Subtask("work", "Do work", completion_criteria=("work_done",)),
                Subtask(
                    "check",
                    "Check work",
                    depends_on=("work",),
                    completion_criteria=("check_passed",),
                ),
            ],
        )
        work_attempts = 0

        def execute(step):
            nonlocal work_attempts
            if step.task_id.endswith(".work"):
                work_attempts += 1
                return work_attempts > 1
            return True

        def rework(current, failed, completion, completed):
            return decompose_goal(
                goal,
                [
                    Subtask("work", "Do work", completion_criteria=("work_done",)),
                    Subtask(
                        "recover",
                        "Repair the failed output",
                        task_type=TaskType.RECOVERY,
                        depends_on=("work",),
                        completion_criteria=("recovery_done",),
                    ),
                    Subtask(
                        "check",
                        "Check work",
                        depends_on=("recover",),
                        completion_criteria=("check_passed",),
                    ),
                ],
            )

        report = run_plan(
            tasks,
            execute=execute,
            verify=lambda step, result: {
                criterion: result is True for criterion in step.completion_criteria
            },
            replan_callback=rework,
        )
        self.assertEqual(report.status, "completed")
        self.assertEqual(report.replan_count, 1)
        self.assertEqual(work_attempts, 2)

    def test_runtime_fingerprint_can_include_changed_external_state(self) -> None:
        goal = Goal("runtime", "Complete after state changes")
        tasks = decompose_goal(
            goal,
            [Subtask("work", "Do work", completion_criteria=("work_done",))],
        )
        attempts = 0

        def execute(step):
            nonlocal attempts
            attempts += 1
            return attempts >= 3

        report = run_plan(
            tasks,
            execute=execute,
            verify=lambda step, result: {"work_done": result is True},
            replanner=BoundedReplanner(max_replans=2, max_attempts_per_task=3),
            replan_callback=lambda current, failed, completion, completed: current,
            fingerprint_state=lambda current, failed, completion, completed: (
                f"attempt={attempts}|unmet={','.join(completion.unmet_criteria)}"
            ),
        )
        self.assertEqual(report.status, "completed")
        self.assertEqual(report.replan_count, 2)
        self.assertEqual(attempts, 3)

    def test_runtime_adapter_stops_for_replan_if_not_configured(self) -> None:
        tasks = decompose_goal(
            Goal("runtime", "Finish work"),
            [Subtask("work", "Do work", completion_criteria=("work_done",))],
        )
        report = run_plan(
            tasks,
            execute=lambda step: False,
            verify=lambda step, result: {"work_done": result is True},
        )
        self.assertEqual(report.status, "needs_replan")
        self.assertEqual(report.unmet_criteria, ("work_done",))

    def test_plan_json_round_trip(self) -> None:
        plan = build_plan(
            decompose_goal(
                Goal("wire", "Round-trip a plan"),
                [
                    Subtask(
                        "first",
                        "First step",
                        completion_criteria=("first_done",),
                    ),
                    Subtask(
                        "second",
                        "Second step",
                        depends_on=("first",),
                        completion_criteria=("second_done",),
                    ),
                ],
            )
        )
        self.assertEqual(plan_from_dict(plan_to_dict(plan)), plan)

    def test_plan_json_rejects_forward_dependency(self) -> None:
        plan = build_plan(
            decompose_goal(
                Goal("wire", "Reject invalid order"),
                [
                    Subtask("first", "First", completion_criteria=("first_done",)),
                    Subtask(
                        "second",
                        "Second",
                        depends_on=("first",),
                        completion_criteria=("second_done",),
                    ),
                ],
            )
        )
        payload = plan_to_dict(plan)
        payload["steps"].reverse()
        for index, step in enumerate(payload["steps"], start=1):
            step["step_number"] = index
        with self.assertRaisesRegex(PlanningError, "must appear before"):
            plan_from_dict(payload)

    def test_plan_json_rejects_unsupported_version(self) -> None:
        plan = build_plan(
            decompose_goal(
                Goal("wire", "Versioned plan"),
                [Subtask("first", "First", completion_criteria=("first_done",))],
            )
        )
        payload = plan_to_dict(plan)
        payload["schema_version"] = 99
        with self.assertRaisesRegex(PlanningError, "unsupported plan schema_version"):
            plan_from_dict(payload)

    def test_verification_json_round_trip_and_step_binding(self) -> None:
        message = verification_to_dict(
            "wire.first", {"first_done": True, "has_evidence": False}
        )
        task_id, criteria = verification_from_dict(
            message, expected_task_id="wire.first"
        )
        self.assertEqual(task_id, "wire.first")
        self.assertEqual(criteria, {"first_done": True, "has_evidence": False})

    def test_verification_json_rejects_wrong_step(self) -> None:
        message = verification_to_dict("wire.first", {"first_done": True})
        with self.assertRaisesRegex(PlanningError, "does not match expected"):
            verification_from_dict(message, expected_task_id="wire.second")

    def test_verification_json_rejects_non_boolean_result(self) -> None:
        message = {
            "schema_version": 1,
            "task_id": "wire.first",
            "criteria": {"first_done": "yes"},
        }
        with self.assertRaisesRegex(PlanningError, "booleans"):
            verification_from_dict(message)

    def test_goal_request_json_round_trip(self) -> None:
        goal = Goal("request", "Execute a structured request")
        subtasks = (
            Subtask(
                "first",
                "First step",
                completion_criteria=("first_done",),
            ),
            Subtask(
                "second",
                "Second step",
                depends_on=("first",),
                completion_criteria=("second_done",),
            ),
        )
        message = goal_request_to_dict(goal, subtasks)
        self.assertEqual(goal_request_from_dict(message), (goal, subtasks))

    def test_goal_request_rejects_unknown_sibling_dependency(self) -> None:
        message = {
            "schema_version": 1,
            "goal": {"goal_id": "request", "description": "Sample"},
            "subtasks": [
                {
                    "subtask_id": "first",
                    "description": "First step",
                    "task_type": "action",
                    "depends_on": ["missing"],
                    "completion_criteria": ["first_done"],
                }
            ],
        }
        with self.assertRaisesRegex(PlanningError, "unknown task"):
            goal_request_from_dict(message)

    def test_service_request_to_plan_to_verifier_response(self) -> None:
        request = goal_request_to_dict(
            Goal("service", "Complete a service call"),
            [
                Subtask(
                    "work",
                    "Do work",
                    completion_criteria=("work_done", "evidence_saved"),
                )
            ],
        )
        response = plan_goal_request(request)
        plan = plan_from_dict(response)
        step = plan.steps[0]
        result = check_step_result(
            step,
            verification_to_dict(
                step.task_id,
                {"work_done": True, "evidence_saved": True},
            ),
        )
        self.assertTrue(result["is_complete"])
        self.assertEqual(result["unmet_criteria"], [])


if __name__ == "__main__":
    unittest.main()
