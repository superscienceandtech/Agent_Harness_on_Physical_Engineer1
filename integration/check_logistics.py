"""Component checks for the public Logistics workflow."""

import unittest
from unittest.mock import patch

from evaluations.run_logistics_case import LogisticsState, make_instance_1, make_instance_2
from integration.logistics_workflow import run_logistics_case


class LogisticsIntegrationTests(unittest.TestCase):
    def test_public_cases_complete(self):
        for make in (make_instance_1, make_instance_2):
            case = make()
            with self.subTest(case=case.case_id):
                result = run_logistics_case(case)
                self.assertTrue(result["passed"])
                self.assertEqual(result["executed_steps"], len(case.subtasks))

    def test_corrupted_effect_stops_execution(self):
        original = LogisticsState.apply

        def corrupt(state, action):
            original(state, action)
            state.at["truck1"] = "incorrect-location"

        with patch.object(LogisticsState, "apply", corrupt):
            result = run_logistics_case(make_instance_1())
        self.assertFalse(result["passed"])
        self.assertEqual(result["runtime_state"], "failed")
        self.assertEqual(result["executed_steps"], 1)
