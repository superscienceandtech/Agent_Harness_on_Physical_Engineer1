# Planner–Runtime Contract Proposal

**Version:** Proposal v0.1, 2026-12-19
**Status:** Unapproved; architecture-only. Rini and Rafi must accept or revise this before implementation.
**Compatibility target:** Rini planner schema/API v1 on `origin/codex/rini-planner`; no Rafi runtime implementation was present in `origin/feature/runtime` at review time.

## Verified planner boundary

Rini's `plan_goal_request(payload)` accepts a strict goal-request v1 with `schema_version`, `goal`, and caller-supplied `subtasks`; it returns plan v1 with ordered steps and completion criteria. The current planner does not derive subtasks from free-form text. `run_plan()` accepts Python `Task` objects and caller-provided `execute` and `verify` callbacks. It returns an `ExecutionReport` v1. This is a local callback prototype, not a runtime service API.

## Proposed ownership

- **Planner (Rini):** validate task graph, return deterministic plan, enforce planning invariants, expose planner-specific errors.
- **Runtime (Rafi):** own `run_id`, permissions, execution, tool/model invocation, durable state, budgets, event log, artifacts, and run-level terminal status.
- **Verifier (Rihana):** evaluate declared criteria against outputs/evidence; return findings and criterion outcomes.
- **Orchestrator/runtime adapter:** translate wire records to planner value objects and back; preserve task identity and reject contract drift.

## Proposed request/response envelope

Keep Rini's schema v1 unchanged as the planner-core payload. Wrap it with a runtime-owned envelope rather than adding fields to strict v1 objects:

```json
{
  "contract": "ple.planner-runtime",
  "contract_version": "0.1",
  "run_id": "stable-run-id",
  "goal_request": { "schema_version": 1, "goal": {}, "subtasks": [] },
  "execution_policy": {
    "deadline_utc": null,
    "max_model_calls": null,
    "max_tool_calls": null,
    "max_cost_usd": null,
    "max_replans": 3,
    "max_attempts_per_task": 2
  },
  "input_manifest_ref": null
}
```

The numbers above are example fields, not selected production limits. A policy value of `null` means unspecified and must not be interpreted as unlimited without an explicit owner decision.

The planner response should preserve the existing plan v1 as a payload and add runtime correlation outside it:

```json
{
  "contract": "ple.planner-runtime",
  "contract_version": "0.1",
  "run_id": "stable-run-id",
  "plan": { "schema_version": 1, "goal": {}, "steps": [] },
  "planner_revision": "implementation revision or version"
}
```

The runtime adapter must map a plan step to an execution request containing `run_id`, `goal_id`, `task_id`, `step_number`, `depends_on`, `completion_criteria`, operation payload, scoped input refs, and idempotency key. Exact operation payload and tool authorization are runtime-owned and unresolved.

## Proposed execution result

The runtime should return one event/result per attempted step plus a terminal run report. Required logical fields:

- Correlation: `run_id`, `goal_id`, `task_id`, `step_number`, `attempt`, plan revision.
- Outcome: `status` (`succeeded`, `failed`, `timed_out`, `blocked`, `cancelled`), structured error category/retryability, start/end times.
- Outputs: result reference, artifact refs/checksums, side-effect manifest.
- Usage: model/tool calls, token counts and cost when available, wall time.
- Verification: verifier result reference and completion decision.

This extends Rini's current report; it should not be silently added to strict `execution-report-v1`. A new compatible outer envelope or versioned v2 is required after owner review.

## Dependency and completion rules

1. Runtime does not execute a task until every prerequisite ID is completed under the agreed completion rule.
2. Only verifier-approved criteria can mark a task complete; execution success alone is insufficient.
3. A failed/unknown verification does not satisfy dependents.
4. Attempts are recorded before side-effecting execution; retries of side-effecting operations require an idempotency decision.
5. Replanning receives a state snapshot and failure record; it cannot erase prior attempts, findings, or artifacts.
6. Resume state must bind completed task IDs to `run_id`, plan revision/hash, and verification/artifact evidence refs before skipping work.
7. Runtime owns hard budgets and terminal stop; planner's replan/attempt guard is an additional bounded control, not the only execution limit.

## Error mapping proposal

Preserve planner `PlanningError` as a typed boundary error and map it into runtime outcomes: invalid request/plan → `invalid_plan`; dependency not satisfied → `blocked`; retry/replan limit exhausted → `stopped`; callback/tool failure → structured execution error; integration/schema mismatch → `contract_error`. This mapping is proposed and needs Rini/Rafi agreement.

## Acceptance checklist for owner review

- Confirm whether runtime calls `plan_goal_request` or consumes `Plan` objects directly.
- Confirm task IDs are `<goal_id>.<subtask_id>` across logs, storage, verifier, and evaluator.
- Agree on when a step is considered complete and how unknown verification is represented.
- Agree on runtime-owned status and error enums, timestamps, budget semantics, and cancellation.
- Define tool request/output and artifact-ref formats, permissions, and idempotency.
- Define plan revision/hash and resume integrity rules.
- Add contract tests with an adapter fixture; no end-to-end claim until actual Rafi runtime is available.
