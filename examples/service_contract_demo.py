"""Show the JSON contract between a host runtime and Rini's planner."""

from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.serialization import plan_from_dict, verification_to_dict
from src.service import check_step_result, plan_goal_request


def main() -> None:
    request = {
        "schema_version": 1,
        "goal": {
            "goal_id": "research_report",
            "description": "Prepare a reviewed research report",
        },
        "subtasks": [
            {
                "subtask_id": "collect",
                "description": "Collect authorized source material",
                "task_type": "action",
                "depends_on": [],
                "completion_criteria": ["sources_recorded"],
            },
            {
                "subtask_id": "draft",
                "description": "Write a report draft from the sources",
                "task_type": "action",
                "depends_on": ["collect"],
                "completion_criteria": ["draft_saved", "claims_cited"],
            },
        ],
    }

    plan_payload = plan_goal_request(request)
    plan = plan_from_dict(plan_payload)
    first_step = plan.steps[0]
    verifier_payload = verification_to_dict(
        first_step.task_id,
        {criterion: True for criterion in first_step.completion_criteria},
    )
    completion_payload = check_step_result(first_step, verifier_payload)

    print("REQUEST")
    print(json.dumps(request, indent=2))
    print("\nPLAN")
    print(json.dumps(plan_payload, indent=2))
    print("\nVERIFIER RESULT")
    print(json.dumps(verifier_payload, indent=2))
    print("\nCOMPLETION RESPONSE")
    print(json.dumps(completion_payload, indent=2))


if __name__ == "__main__":
    main()
