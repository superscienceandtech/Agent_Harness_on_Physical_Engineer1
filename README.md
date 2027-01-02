# Rini's PLE Vanguard planner

Starter implementation for the **Algorithms & Planning Engineer** assignment.
The screenshots assign Rini task decomposition, planning/execution strategies,
decision logic, bounded retry/recovery, and long-horizon execution. The first
milestones are a basic task planner (Dec 18) and multi-step planning/execution
(Dec 22).

## Current scope

- Typed `Goal`, `Subtask`, `Task`, `PlanStep`, `Plan`, and `TaskType` data
  structures, with the proposed contract in `docs/planner_data_model.md`.
- Explicit goal decomposition that namespaces child IDs and validates sibling
  dependencies; it does not generate task breakdowns from free-form prompts.
- Dependency validation (unique IDs, known dependencies, no self-dependency).
- Explicit prerequisite/dependent adjacency lists in `DependencyGraph`.
- Deterministic topological planning, with task ID as the tie breaker.
- Heap-based ready-task scheduling to scale better on wide plans.
- Explicit cycle errors instead of returning a partial plan.
- Per-step completion criteria evaluated from verifier booleans.
- Configurable retry/replan bounds and repeated-state loop detection.
- Callback-based runtime handoff adapter with a local mock demo.
- Resume support for host-persisted completed task IDs after interruption.
- Versioned resume-state serialization and a JSON Schema for persisted progress.
- Persistable retry/replan counters and loop fingerprints for restart-safe bounds.
- Host-supplied state fingerprints for loop detection across changing state.
- Versioned JSON plan serialization and validation for runtime exchange.
- Versioned JSON execution reports for host-side trace and handoff.
- JSON Schemas for goal requests, plans, verifier results, and completion
  responses in `schemas/`.
- Versioned goal/subtask JSON input contract for runtime-to-planner requests.
- `src/service.py` facade from goal request through plan response and verifier
  completion response.
- A small public-task evaluation and regression suite.
- A small runnable example in `examples/basic_plan.py`.
- An end-to-end JSON request/plan/verifier example in
  `examples/service_contract_demo.py`.
- A planner-to-optimization callback bridge and mock example in
  `src/optimization_handoff.py` and `examples/optimization_handoff_demo.py`,
  including mixed action/decision/verification dispatch.

The planner does not execute task actions, interpret evidence, or call external
tools. Completion and replan behavior is documented in
`docs/completion_and_replanning.md`; integration with the team's actual runtime
and broader benchmark coverage remain later milestones.

Five manually translated IPC Blocks instances and two IPC Logistics instances
pass their local action simulators. Their task orders reproduce across 20 input
rotations. Blocks plan lengths match a breadth-first shortest-plan baseline;
the injected dependency fault also documents guarded recovery. Results and
limits are in `docs/evaluation_report.md`. The mock runtime handoff contract is in
`docs/runtime_integration.md`; the local component workflow is described in
[integration/README.md](integration/README.md).

## Start on Windows

1. Install **Python 3.11 or newer** from [Python's Windows downloads page](https://www.python.org/downloads/windows/). Choose a stable 64-bit installer.
2. In the installer, select **Add python.exe to PATH**, then finish the install.
3. Open a new PowerShell window in this folder and check `python --version`.
4. Run the example with `python .\examples\basic_plan.py`.

No third-party Python packages are required for this starter. If `python` is
not recognized, close and reopen PowerShell; if it is still missing, rerun the
Python installer and enable the PATH option.

## Run the local examples and checks

To run all local examples, regression tests, evaluations, and the scaling
profile, double-click `RUN_PROJECT.bat` in File Explorer. You can also use this
PowerShell command:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_all.ps1
```

Rini's step-by-step Bangla instructions are in `START_HERE_BANGLA.md`.

```powershell
python .\examples\basic_plan.py
python .\examples\runtime_handoff_demo.py
python .\examples\resume_plan_demo.py
python .\examples\service_contract_demo.py
python .\examples\optimization_handoff_demo.py
python -m unittest discover -s tests -v
python .\evaluations\run_public_cases.py
python .\evaluations\run_logistics_case.py
python .\evaluations\profile_scaling.py
```

## Data model

```python
Goal("report", "Prepare the report")
Subtask("write", "Write the report", depends_on=("research",))
PlanStep(step_number=2, task_id="report.write", description="Write the report",
         task_type=TaskType.ACTION, depends_on=("report.research",))
```

Dependency edges point from prerequisite to dependent task. Independent tasks
are ordered by their task IDs, so the same input always yields the same plan.

## Final handover

See [Rini's milestone evidence](docs/rini_final_handover.md) and
[contract review](integration/CONTRACT_REVIEW.md) for the candidate integration,
remaining owner decisions and freeze guidance.

## Planner–solver candidate

The local solver workflow and per-criterion evidence checks are documented in [the candidate handover](docs/planner_solver_candidate.md). The solver and verifier contracts still require owner acceptance.

The proposed run and plan revision checkpoint is described in [the checkpoint handover](docs/run_checkpoint_candidate.md).
