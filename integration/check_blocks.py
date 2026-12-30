"""Component checks for the public Blocks workflow."""

import unittest
from unittest.mock import patch

from evaluations.run_public_cases import BlocksState, CASES
from integration.blocks_workflow import run_blocks_case


class BlocksIntegrationTests(unittest.TestCase):
    def test_public_cases_complete(self):
        for case in CASES:
            with self.subTest(case=case.case_id):
                result = run_blocks_case(case)
                self.assertTrue(result["passed"])
                self.assertEqual(result["executed_steps"], len(case.subtasks))

    def test_corrupted_effect_stops_execution(self):
        original = BlocksState.apply

        def corrupt(state, action):
            original(state, action)
            state.clear.clear()

        with patch.object(BlocksState, "apply", corrupt):
            result = run_blocks_case(CASES[0])
        self.assertFalse(result["passed"])
        self.assertEqual(result["runtime_state"], "failed")
        self.assertEqual(result["executed_steps"], 1)
