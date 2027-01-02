"""Check consistency of saved local evaluation reports without rerunning workflows."""

import argparse
import json
from pathlib import Path


def check_reports(reports_dir):
    errors = []

    def load(name):
        try:
            data = json.loads((reports_dir / name).read_text(encoding="utf-8"))
            if data is None:
                errors.append(f"{name}: report is null")
            return data
        except (OSError, ValueError) as exc:
            errors.append(f"{name}: {exc}")
            return None

    def index(rows, name):
        result = {}
        if not isinstance(rows, list) or not rows:
            errors.append(f"{name}: expected a nonempty case list")
            return result
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("case_id"), str):
                errors.append(f"{name}: case without a string case_id")
                continue
            key = row["case_id"]
            if key in result:
                errors.append(f"{name}: duplicate case {key}")
            result[key] = row
        return result

    all_cases = set()
    for domain in ("blocks", "logistics"):
        public_name = ("public_task_evaluation.json" if domain == "blocks"
                       else "logistics_public_evaluation.json")
        component_name = f"{domain}_component_integration.json"
        public = load(public_name)
        component = load(component_name)
        if public is None or component is None:
            continue
        public = index(public, public_name)
        component = index(component.get("cases") if isinstance(component, dict)
                          else None, component_name)
        fault_id = ("fault_injection_missing_dependency" if domain == "blocks"
                    else "logistics_fault_injection_wrong_city_drive")
        fault = public.pop(fault_id, {})
        if domain == "blocks":
            fault_ok = (fault.get("initial_result") == "invalid"
                        and fault.get("reworked_goal_reached") is True
                        and fault.get("repeated_state_replan_blocked") is True
                        and fault.get("attempt_limit_blocked") is True)
        else:
            fault_ok = (fault.get("invalid_action_rejected") is True
                        and fault.get("repaired_local_drive_valid") is True)
        if not fault_ok:
            errors.append(f"{domain}: fault-injection evidence did not pass")
        if public.keys() != component.keys():
            errors.append(f"{domain}: public and component case IDs differ")
        all_cases.update(component)
        for key in sorted(public.keys() & component.keys()):
            a, b = public[key], component[key]
            if a.get("result") != "valid" or a.get("goal_reached") is not True:
                errors.append(f"{key}: public evaluation did not reach a valid goal")
            if a.get("plan_order_reproducible") is not True:
                errors.append(f"{key}: public order is not reproducible")
            if (b.get("passed") is not True or b.get("goal_reached") is not True
                    or b.get("plan_check_status") != "PASS"
                    or b.get("execution_status") != "completed"
                    or b.get("runtime_state") != "done"):
                errors.append(f"{key}: component workflow did not pass")
            if (a.get("step_count") is None
                    or a.get("step_count") != b.get("executed_steps")
                    or a.get("actions_applied") != a.get("step_count")):
                errors.append(f"{key}: step counts disagree")

    profile = load("component_profile.json")
    if isinstance(profile, dict):
        cases = index(profile.get("cases"), "component_profile.json")
        if set(cases) != all_cases:
            errors.append("component profile: case IDs differ from integration reports")
        for key, row in cases.items():
            if row.get("all_passed") is not True or not isinstance(row.get("runs"), int) or row["runs"] < 1:
                errors.append(f"{key}: profile has no passing run set")
    elif profile is not None:
        errors.append("component_profile.json: expected an object")

    solver = load("solver_component_integration.json")
    if isinstance(solver, dict):
        if solver.get("passed") is not True:
            errors.append("solver: overall report did not pass")
        for name, state, status, decision in (
            ("feasible_case", "done", "OPTIMAL", True),
            ("infeasible_case", "failed", "INFEASIBLE", False),
        ):
            try:
                case = solver[name]
                if case["result"]["runtime_state"] != state:
                    errors.append(f"solver {name}: unexpected runtime state")
                if case["solver_evidence"][0]["solver_result"]["status"] != status:
                    errors.append(f"solver {name}: unexpected solver status")
                criteria = case["criterion_decisions"][0]["criteria"]
                if not criteria or any(value is not decision for value in criteria.values()):
                    errors.append(f"solver {name}: unexpected criterion decisions")
            except (KeyError, IndexError, TypeError, AttributeError):
                errors.append(f"solver {name}: incomplete evidence")
    elif solver is not None:
        errors.append("solver_component_integration.json: expected an object")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports-dir", type=Path,
                        default=Path(__file__).resolve().parents[1] / "reports")
    args = parser.parse_args()
    errors = check_reports(args.reports_dir)
    print("\n".join(errors) if errors else "Saved local reports are consistent.")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
