# Contract Specifications — Phase 4 Review

**Important status:** The filename is retained as requested; this document does **not** claim that any contract is approved. All specifications below are **proposed**, and runtime/verifier contracts are **blocked** pending source intake and owner review. No owner confirmation was found in repository evidence.

## Status vocabulary

- **Implemented local API:** fields/behavior are visible in a contributor component.
- **Proposed:** an architecture specification exists but needs owner approval.
- **Blocked:** cannot be finalized because a component or owner contract is unavailable.
- **Owner-approved:** requires explicit recorded approval; none of the cross-module contracts below has this status.

## Common rules proposed for all v0.1 records

| Rule | Proposed specification |
|---|---|
| Envelope | JSON object with `contract` string and `contract_version` string. Component payload remains nested and versioned independently where it already has a schema. |
| IDs | Opaque, non-empty strings. Runtime assigns `run_id`; planner's task IDs remain stable and goal-namespaced as `<goal_id>.<subtask_id>` unless owners approve another mapping. |
| Strictness | Reject unknown fields at a strict versioned payload boundary. New optional fields require a schema-version change or an agreed extension envelope. |
| Errors | Keep transport/contract errors separate from domain outcomes. Never map timeout, unknown or malformed data to pass/success. |
| Provenance | Use references/checksums for inputs, artifacts and evidence; do not copy secrets into records. |
| Approval | Producer and consumer owners approve the same version and acceptance tests before integration. |

## Contract inventory

| Contract | Status | Producer → consumer | Owner(s) |
|---|---|---|---|
| Task request | Proposed; intake producer blocked | UI/intake → planner | Rafi, Hirdi/Reyad, Rini |
| Planner output | Existing local v1; shared contract proposed | Planner → runtime | Rini, Rafi |
| Optimization request | Existing local dictionary API; wrapper proposed | Planner/runtime → solver | Rini, Bisal, Rafi |
| Optimization result | Existing `SolverResult`; wrapper/evidence binding proposed | Solver → runtime/verifier | Bisal, Rafi, Rihana |
| Runtime execution request | Blocked | Planner/solver → runtime | Rafi, Rini, Bisal |
| Runtime execution result | Blocked | Runtime → planner/verifier/final result | Rafi, Rini, Rihana |
| Verifier request | Blocked | Runtime → verifier | Rafi, Rihana |
| Verifier result | Blocked; external narrow format is not adopted | Verifier → runtime/recovery | Rihana, Rafi, Rini |
| Task ID and run ID | Proposed semantics; no shared implementation | All components | Rafi, Rini, Rihana, Tayef |
| Evidence and provenance | Proposed; only partial module-local fields exist | All modules → state/reports | Rafi, Rihana, Tayef, Abid |

## 1. Task request — proposed v0.1

| Field | Type | Required | Validation / semantics |
|---|---|---:|---|
| `contract` | string | yes | Proposed constant `ple.task-request`. |
| `contract_version` | string | yes | Proposed `0.1`; unsupported versions rejected. |
| `request_id` | non-empty string | yes | Caller-provided idempotency/correlation token; uniqueness scope to be agreed. |
| `goal` | object | yes | `goal_id` and non-empty description; goal ID stable within request lineage. |
| `constraints` | array of typed constraint records | no | Each has ID, kind, value, units if relevant, source/evidence ref; exact kinds require intake owner. |
| `inputs` | array of evidence/input references | no | Each includes ref, media/type, provenance, checksum if available and access outcome. |
| `deliverables` | array of output specifications | no | Required path/type/acceptance criteria; artifact schema is still blocked. |
| `subtasks` | Rini v1 subtask array | conditional | Required if caller has already decomposed the goal; Rini v1 requires nonempty array and nonempty criteria. Free-form decomposition is not implemented in reviewed PLE refs. |
| `policy` | object | no | Budgets/allowed operations; runtime owner must define fields. |

Error semantics proposed: invalid shape/unsupported version → `CONTRACT_ERROR`; missing required goal/subtask data → `INVALID_REQUEST`; inaccessible input remains an explicit input status, not an empty successful manifest. **Status: proposed; blocked on intake/runtime owner review.**

## 2. Planner output — existing payload plus proposed wrapper

Rini plan v1 is the local payload: `schema_version: 1`, goal (`goal_id`, `description`), and ordered steps (`step_number`, `task_id`, `description`, `task_type`, `depends_on`, `completion_criteria`). The strict payload rejects extra fields. Preserve it unchanged inside a wrapper rather than silently extending v1.

Proposed wrapper required fields: `contract`, `contract_version`, `run_id`, `plan_id`, `plan_revision`, `planner_version`, `plan` (Rini v1). Optional: input-manifest refs and planning diagnostics. `plan_revision` should bind resume and outputs to exact plan bytes/content; hash algorithm and canonicalization need owner agreement. Unknown dependencies/cycles remain planner errors. **Status: local v1 implemented; wrapper proposed, unapproved.**

## 3–4. Optimization request/result

### Request

Current `IntegrationAdapter.solve(request)` supports:

- `problem_type="linear"` (default): required `name`, `variables`, `constraints`, `objective`; optional `timeout_seconds`, `parameters`.
- `assignment`: `costs` matrix.
- `resource_allocation`: `values`, `weights`, `capacity`.
- `schedule` / `single_machine_schedule`: `durations`, optional `deadlines`.

Linear variables specify domain and bounds; constraints specify name, coefficient map, sense and RHS; objective specifies coefficient map, sense and optional constant. Numeric inputs are validated by the module, but no versioned JSON schema or general units/engineering-domain contract exists. Proposed wrapper adds `contract`, `contract_version`, `run_id`, `task_id`, `request_id`, `solver_request`, `model_revision`, and source/assumption refs. Timeout and solver parameters remain subject to solver validation. **Status: local API implemented; shared request wrapper proposed.**

### Result

Current `SolverResult.to_dict()` includes `status`, `variables`, `objective_value`, `solver_name`, `solver_version`, `runtime_seconds`, `parameters`, `diagnostics`, `error`, and `independent_validation`. Proposed wrapper adds `run_id`, `task_id`, request hash, result ID, solver contract version, and evidence/artifact refs. Preserve original solver status and diagnostics exactly. `OPTIMAL`/`FEASIBLE` are candidates for verification only if independent validation is valid; neither alone establishes planner criterion completion. `INFEASIBLE`, `UNBOUNDED`, `TIMEOUT`, `UNKNOWN`, `INVALID_INPUT`, and `ERROR` must never map to verified pass. **Status: local result implemented; wrapper and criterion mapping proposed.**

## 5–8. Execution and verification records

| Record | Proposed required fields | Optional fields | Validation and errors | Status/owner |
|---|---|---|---|---|
| Runtime execution request | `contract`, `contract_version`, `run_id`, `plan_id`, `plan_revision`, `task_id`, `attempt`, `operation`, `input_refs`, `idempotency_key`, `deadline`/budget policy. | Parent task, solver result ref, trace context. | Task must exist in plan; operation permitted; prerequisites passed; attempt positive; duplicate idempotency key handled per policy. Contract/authorization errors distinct from operation outcomes. | Blocked: no Rafi runtime source. |
| Runtime execution result | Same IDs plus `status`, start/end timestamps, output/evidence refs, side-effect refs, structured error if any. | Usage counts, token/cost, diagnostics. | Status enum proposed in execution semantics doc; timeout/cancelled cannot be pass. Result must bind to request and exact attempt. | Blocked: no Rafi source. |
| Verifier request | `contract`, `contract_version`, `run_id`, `task_id`, `plan_revision`, criteria with stable IDs/descriptions, artifact refs/checksums, execution result ref, evidence refs. | Verification mode, deadline. | Reject wrong run/task/plan or criteria; missing evidence must be represented, not inferred. | Blocked: PLE verifier absent. |
| Verifier result | Same IDs, `verifier_id/version`, per-criterion outcome, overall status, findings, evidence refs, checked timestamp, structured verifier error. | Confidence/method metadata if owner defines it. | Criteria must bind to request. Unknown/error distinct from fail. Only all required verified pass can complete. | Blocked; external beam checker not adopted. |

## 9–10. Identity, evidence, provenance

- **`run_id`:** proposed as runtime-generated opaque string, unique per execution. A resumed execution retains the same run ID and increments/records attempt state. Runtime owner must approve uniqueness and retention rules.
- **`task_id`:** preserve Rini's `<goal_id>.<subtask_id>` within the plan unless owners approve a new form. Bind with `plan_id`/revision to avoid collisions across plans.
- **Evidence reference:** proposed fields `evidence_id`, `kind`, `uri/ref`, `sha256` when available, source/provenance, creation time, access scope, producing component/version and parent task/run IDs.
- **Benchmark provenance:** proposed `data_kind` (`measured`, `synthetic`, `replay`, `unknown`), task-set/evaluator revisions, harness commit/dirty flag, model/judge config, raw-result checksum and collection command/version. Missing `data_kind` is unknown and excluded from measured reports.
- **Status:** proposed; not approved. Owners must approve storage, redaction and retention semantics.

## Compatibility and acceptance tests

Compatibility expectation: existing Rini and Bisal local payloads remain intact behind adapters; no consumer assumes new wrapper fields are already emitted. Runtime/verifier changes require explicit schema versions and contract tests. Minimum tests per contract: valid round trip, missing/extra field, unsupported version, mismatched run/task IDs, missing evidence, timeout/unknown, malformed reference and backward-compatibility fixture. No cross-module contract test was created because runtime/verifier inputs and owner approvals are unavailable.
