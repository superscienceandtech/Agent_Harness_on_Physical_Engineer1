# Execution and Verification Semantics

**Status:** Proposed state model; blocked on Rafi runtime and Rihana verifier source/owner confirmation. No status behavior is approved by this document.

## Status domains

Keep task execution, verification, and final task status as separate fields. The requested lifecycle is mapped as follows:

| Status | Meaning | May satisfy dependencies? |
|---|---|---:|
| `pending` | Accepted but not started; prerequisite/budget checks may still block. | No |
| `running` | Operation started; attempt and start time recorded. | No |
| `passed` | Required operation and all required verification criteria passed for the current artifact revision. | Yes |
| `failed` | Operation or required criterion failed with known failure evidence. | No |
| `unknown` | Outcome/evidence cannot establish pass or fail, including verifier warning until reviewed. | No |
| `timeout` | Deadline/budget elapsed; preserve any partial result separately. | No |
| `cancelled` | Explicitly stopped before verified completion. | No |

An execution result can be successful while verification remains pending; it must not set final task status to `passed`. External verifier `WARNING` should map to `unknown` in a candidate adapter unless owner-defined review resolves it; never map it directly to pass.

## Proposed transitions

```text
pending -> running | cancelled
running -> pending (retry authorized) | failed | unknown | timeout | cancelled
running -> passed only after required verifier criteria all pass
failed/unknown/timeout -> pending only after an authorized recovery decision
failed/unknown/timeout/cancelled -> terminal run result or bounded recovery
passed -> terminal for the bound plan/artifact revision
```

An artifact change after verification invalidates the pass binding and requires a new verification record. No transition may silently convert `unknown`, `timeout`, or `cancelled` into `passed`.

## Retry, idempotency and recovery

- Runtime owns retry scheduling, operation cancellation, total wall-clock/cost/tool budgets and durable attempts. Rini's `BoundedReplanner` bounds planner attempts/replans but does not cancel an already-running action.
- Each execution request carries `attempt` and an idempotency key or explicit `not_idempotent` handling. Whether a given tool supports idempotency is tool-owner data, not an architecture default.
- Retry only when error category is retryable and operation policy permits it. Do not retry unchanged `INVALID_INPUT`, verifier contract mismatch or deterministic model/formulation errors automatically.
- Record original failure, each retry, changed inputs/policy, result, verifier findings and artifact refs. Never overwrite failure history.
- If a replan changes task identity or plan content, bind the replacement plan revision and retained completed work explicitly.

## Resume and identity

Proposed: runtime assigns opaque unique `run_id`; planner retains `<goal_id>.<subtask_id>` task IDs within a plan; a `plan_id` plus content revision/hash disambiguates revisions. Resume state must bind run, plan revision, completed task IDs, verification record IDs and artifact checksums. Rini's current resume v1 stores goal ID and completed task IDs only, so it is insufficient as a complete runtime resume contract without an owner-approved extension.

## Verification request/result semantics

Proposed request binds `run_id`, `task_id`, plan revision, criteria, exact artifact/evidence refs and checksums, execution result ref and verifier request ID. Proposed result carries verifier ID/version, per-criterion `pass|fail|unknown`, overall outcome, findings, evidence refs, timestamp and structured verifier errors. Only all required criteria `pass` can produce task `passed`.

Rini v1 currently returns booleans keyed by criterion names; the external beam verifier returns overall PASS/FAIL/WARNING plus findings. No approved conversion exists. A migration adapter must define missing criteria, warning, verifier error and evidence behavior and be tested by both owners before use.

## Artifact and evidence binding

Every artifact/evidence ref should identify immutable content or checksum, type, producer/version, creation time, source provenance and access scope. A verifier must identify exactly which revision it checked. Missing/unreadable evidence yields `unknown`; malformed artifact can yield `failed`; a verifier crash is an error/unknown, not pass. Exact severity and terminal policy remain owner decisions.

## Acceptance cases

Required tests after owners agree: pass flow; fail flow; missing evidence/unknown; verifier warning; runtime error; timeout with and without partial result; cancellation race; retry allowed/disallowed; duplicate side-effect attempt; replan loop; exhausted retry budget; process resume against same plan; stale plan/artifact resume rejection; and verification invalidation after artifact change. These are proposed test cases, not tests run in this phase.
