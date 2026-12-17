# Rini planner handoff

This folder contains Rini's standalone task-planning module and a mock runtime
handoff. It is ready for review and local use; it has not been pushed to a Git
remote or shared with the rest of the team.

## What's included

- `src/planner.py` — typed goals/tasks, dependency graph, deterministic planner,
  completion checks, retry and replan guard.
- `src/serialization.py` — versioned goal-request, plan, and verifier JSON
  serialization/validation.
- `src/resume_state.py` and `schemas/resume-state-v1.schema.json` — versioned
  completed-task state snapshots for host-managed resume.
- `schemas/replanner-state-v1.schema.json` — persistent bounded retry/replan state.
- `src/runtime_adapter.py` — callback-based adapter that keeps execution and
  verification in host-provided callbacks.
- `schemas/execution-report-v1.schema.json` — versioned runtime outcome format.
- `examples/` — basic planning and mock runtime/recovery examples.
- `examples/service_contract_demo.py` — complete JSON request/plan/verifier flow.
- `examples/resume_plan_demo.py` — resume a long plan from saved successful task IDs.
- `src/optimization_handoff.py` and `examples/optimization_handoff_demo.py` —
  injected optimizer callback bridge and mixed action/decision/verification
  workflow example.
- `evaluations/` and `reports/` — manually translated IPC Blocks cases and
  local latency profiles with environment and repeat metadata.
- `tests/` — 23 standard-library regression cases.
- `schemas/` — JSON Schemas for goal requests, plans, verification results, and
  completion responses.
- `PULL_REQUEST.md` — prepared review summary, validation notes, and limits.
- `STATUS.md` — milestone status, sharing blocker, and remaining integration work.
- `rini_planner_git_bundle.bundle` — portable copy of the prepared Git branch.
- `PUSH_BUNDLE_GUIDE.md` — steps for a team member with write access to push it.
- `docs/optimization_handoff.md` — proposed decision-task bridge to the team's
  optimization adapter.
- `START_HERE_BANGLA.md`, `RUN_PROJECT.bat`, and `run_all.ps1` — simple Windows
  run instructions and one-click/one-command local workflow.

## Run locally

From this folder in PowerShell:

```powershell
python .\examples\basic_plan.py
python .\examples\runtime_handoff_demo.py
python .\examples\resume_plan_demo.py
python .\examples\service_contract_demo.py
python .\examples\optimization_handoff_demo.py
python -m unittest discover -s tests -v
python .\evaluations\run_public_cases.py
python .\evaluations\profile_scaling.py
```

Or run all of the above with:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_all.ps1
```

## Integration boundary

The team's actual runtime and verifier source code were not present in the
workspace. The included runtime adapter is a mockable interface, not evidence
of integration with the team application. To complete that integration, a
reviewer needs to provide the runtime/verifier repository and confirm its
request, execution, and verification interfaces.

The IPC cases are manually translated into action subtasks and checked by a
small local simulator. They are not full PDDL parsing or a full IPC benchmark
run. The timing figures are local microbenchmarks, not end-to-end runtime data.
