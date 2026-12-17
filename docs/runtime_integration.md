# Runtime and verifier integration contract

No project runtime or verifier source code was present in this workspace. A
callback-based adapter is available in `src/runtime_adapter.py`, and
`examples/runtime_handoff_demo.py` shows the flow with local mock callbacks.
This is a handoff/demo boundary, not integration with the team's actual runtime.

## Proposed data flow

1. The runtime sends a goal request to `plan_goal_request`; it validates the
   request, decomposes tasks, builds the plan, and returns versioned plan JSON.
2. The runtime may execute a step only after every `depends_on` task is marked
   complete.
3. The verifier returns versioned criterion booleans; `check_step_result`
   binds them to the expected task ID and returns a completion response.
4. After a failed or invalid result, the runtime constructs a normalized state
   fingerprint and updated tasks, then calls `BoundedReplanner.replan`. It must
   stop or hand off when the guard raises `PlanningError`.

`run_plan` builds a default fingerprint from completed IDs, the failed step, and
unmet criteria. A host runtime with richer state should pass `fingerprint_state`
to include normalized environment facts or failure codes; omit volatile values
so equivalent states remain detectable as loops.

Run the isolated mock handoff demo with:

```powershell
python .\examples\runtime_handoff_demo.py
```

It simulates one failed draft, adds a recovery step in a replacement plan, then
passes verification. Its callbacks do not access network services or external
tools.

## Fields to record at the integration boundary

- `goal_id`, `task_id`, and `step_number` for stable trace correlation.
- Prerequisite task IDs and verifier results for each step.
- Replan count, per-task attempt count, and state fingerprint.
- Plan creation latency, executed step count, and end-to-end task latency.

`ExecutionReport.to_dict()` returns the versioned JSON runtime outcome described
by `schemas/execution-report-v1.schema.json`; `ExecutionReport.from_dict()`
validates reports received back from a host. Hosts can persist the report next
to the resume-state snapshot for later review.

## Required integration checks

- Verify the runtime and planner agree on identifiers and whether prerequisite
  IDs are goal-namespaced.
- Confirm verifier results use the exact criterion keys from the plan.
- Confirm failed steps do not count as completed and downstream steps remain
  blocked.
- Confirm repeated state fingerprints and exhausted limits stop execution.
- Measure planner-only and end-to-end latency separately.

The runtime owners must confirm the contract before wiring it into their code.
The workspace's planner module remains isolated and has no external tool
execution capability.

The JSON wire format is version 1. It requires non-empty completion criteria
and checks that every prerequisite appears earlier than the dependent step.
The service rejects verifier keys that are not declared by the step; missing
keys remain unmet criteria and cannot complete the step.
Request, plan, verifier, and completion-response schemas are in
`schemas/goal-request-v1.schema.json`, `schemas/plan-v1.schema.json`,
`schemas/verification-v1.schema.json`, and
`schemas/completion-response-v1.schema.json`. See `src/service.py` for the
runtime facade and `src/serialization.py` for the underlying validation.
