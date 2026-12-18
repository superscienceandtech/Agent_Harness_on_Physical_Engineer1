# Runtime–Verifier Contract Proposal

**Version:** Proposal v0.1, 2026-12-19
**Status:** Unapproved. No Rihana verifier implementation or test catalogue was present in the inspected `origin/feature/verification` ref.
**Prototype compatibility:** Rini's verification schema v1 and runtime callback use boolean criterion maps only.

## Verified prototype behavior

Rini's verification request/result schema is `{schema_version: 1, task_id, criteria: {name: boolean}}`. The planner binds the result to the expected task. Unknown criterion names are rejected; omitted declared criteria remain unmet. `run_plan()` passes a step and execution result to a verifier callback that returns `Mapping[str, bool]`.

This format has no evidence references, findings, verifier identity/version, timestamps, or `unknown` outcome. Do not interpret it as the final QA contract.

## Proposed request

Runtime calls verification with a versioned request containing:

- `run_id`, `goal_id`, `task_id`, `plan_revision`, and `attempt`.
- Declared criteria, preferably stable criterion IDs and human-readable descriptions.
- Output/artifact references and checksums, execution record, and required source/evidence references.
- Requested verification mode/check set and deadline, if supported.

Sensitive artifacts should be passed by authorized references, not copied into the API payload by default.

## Proposed response

```json
{
  "contract": "ple.runtime-verifier",
  "contract_version": "0.1",
  "run_id": "stable-run-id",
  "task_id": "goal.task",
  "verifier": { "name": "verifier-id", "version": "version-or-revision" },
  "overall": "fail",
  "criteria": [
    {
      "criterion_id": "required-output-valid",
      "outcome": "pass",
      "finding_ids": [],
      "evidence_refs": ["artifact://ref"]
    }
  ],
  "findings": [],
  "checked_at": "RFC3339 timestamp"
}
```

Allowed criterion outcomes: `pass`, `fail`, `unknown`. `unknown` covers unavailable evidence or verifier error; a separate structured error field must distinguish those causes. `overall` is derived: `pass` only when all required criteria pass; `fail` when any criterion fails; `unknown` when none fail but one or more are unknown. The precise aggregation rule needs Rihana's approval.

Each finding should contain stable `finding_id`, severity, category, concise message, and evidence refs. Evidence refs should identify artifact/log/calculation inputs with provenance and access control. Do not rely on free-text assertions alone for engineering checks.

## Runtime behavior

1. Runtime submits immutable references to the exact artifact/result revision being checked.
2. Verifier validates task ID and criterion IDs against the plan; unknown IDs cause a contract error, not an implicit pass.
3. Missing or inaccessible evidence returns `unknown` with a reason.
4. Runtime maps only `overall: pass` to verified completion. `fail` routes to bounded recovery or stop; `unknown` routes to repair/evidence acquisition or stop.
5. Runtime stores the full request/response or safe references, verifier version, elapsed time, and relevant errors.
6. Re-verification after artifact change creates a new verification record tied to the new artifact checksum; do not overwrite prior evidence.

## Transition from Rini's boolean adapter

For an initial bridge, the adapter may convert `true` → `pass` and `false` → `fail`; absent booleans become `unknown`. It must attach the criterion key and task ID and mark evidence as unavailable if none was returned. This translation is lossy and cannot establish independent evidence. Keep it explicitly labeled as compatibility mode until the verifier implements the richer response.

## Test catalogue required from verifier owner

No catalogue was found in the reviewed verifier ref. Proposed minimum categories: each criterion pass/fail/unknown; missing and extra criterion IDs; wrong task/run/plan revision; missing, inaccessible, stale, or checksum-mismatched evidence; malformed artifact; verifier timeout/crash; deterministic repeat; severity aggregation; artifact changed after verification; and no false completion on unknown. Tests and expected outcomes require Rihana's ownership and approval.
