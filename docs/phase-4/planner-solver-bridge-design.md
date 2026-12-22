# Planner–Solver Bridge Design

**Status:** Proposed adapter design; not owner-approved and not implemented in this phase.

## Source behavior inspected

- Rini's planner marks a task `decision` and includes opaque `completion_criteria` strings. `OptimizationHandoff` holds a task-ID-to-request mapping and calls an injected solver callback. Its current `verify` helper maps one acceptance boolean to every criterion.
- Bisal's `IntegrationAdapter.solve(dict)` accepts either a linear model dictionary or one of the CP-SAT problem types and returns a JSON-serializable `SolverResult` dictionary.
- Neither module is integrated into PLE `develop`; no runtime implementation is present.

## Proposed flow

```mermaid
sequenceDiagram
  participant P as Planner
  participant A as Proposed decision adapter
  participant S as Bisal solver adapter
  participant R as Runtime
  participant V as Approved verifier (not available)
  P->>A: decision PlanStep + stable task_id
  A->>A: resolve task_id to versioned solver request and criterion bindings
  A->>S: solver request + timeout policy
  S-->>A: SolverResult (status, solution, diagnostics, validation)
  A-->>R: execution result preserving full SolverResult and refs
  R->>V: criteria + result/evidence/artifact refs
  V-->>R: criterion outcomes/findings
  R-->>P: verified completion or failed/unknown result
```

The adapter may be in-process initially or use a serialized API. The choice is blocked until Rafi confirms runtime architecture. The diagram represents proposed ownership and data flow only.

## Request transformation

The planner's decision task does **not** contain enough information to construct an optimization problem. A separate owner-supplied mapping is required:

```json
{
  "bridge_version": "0.1",
  "run_id": "runtime-assigned-id",
  "task_id": "goal.choose_design",
  "solver_request": {
    "problem_type": "linear",
    "name": "synthetic-sizing-example",
    "variables": {"x": {"domain": "continuous", "lower_bound": 0, "upper_bound": 10}},
    "constraints": [{"name": "min_requirement", "coefficients": {"x": 1}, "sense": ">=", "rhs": 3}],
    "objective": {"coefficients": {"x": 1}, "sense": "min"},
    "timeout_seconds": 2
  },
  "criterion_bindings": [
    {"criterion_id": "solution_valid", "check_ref": "owner-defined-check"},
    {"criterion_id": "design_requirements_met", "check_ref": "owner-defined-check"}
  ]
}
```

This is a synthetic shape example, not an approved API. The objective, constraints, units, assumptions and criterion bindings must come from the responsible engineering/planning owners. Do not derive an objective or hard constraint from free-text criterion names. The actual request should be immutable or checksum-bound for reproducibility.

## Result mapping and evidence preservation

Preserve the complete solver result, not only a Boolean:

- `status` and raw solver status/diagnostics.
- `variables`, `objective_value`, solver name/version, runtime and effective parameters.
- `independent_validation` including `valid`, violations, residuals and recomputed objective.
- Request hash, run/task IDs and solver/result revision.

The current optimizer bridge checks `status in {OPTIMAL, FEASIBLE}` and `independent_validation.valid is true`, then returns the same Boolean for every planner criterion. Proposed behavior removes that automatic blanket mapping. A verifier should evaluate each criterion against explicit evidence. A solver-accepted status is evidence for verification, not a final verified pass.

## Status and error mapping proposal

| Solver status | Proposed bridge handling | Recovery implication |
|---|---|---|
| `OPTIMAL` | Preserve candidate solution and validation; submit for verification. | No automatic retry. |
| `FEASIBLE` | Preserve candidate and optimality limitation; submit only if the task policy accepts feasible results. | Policy/criterion owner decides. |
| `INFEASIBLE` | Return non-success with diagnostics; do not pass criteria. | Replan only if inputs/constraints can change and owner policy allows. |
| `UNBOUNDED` | Treat as formulation/limit issue; non-success. | Review model; do not retry unchanged. |
| `TIMEOUT` | Preserve timeout, incumbent if returned, and elapsed time. Never mark pass. | Retry only with explicit budget and idempotency policy; otherwise unknown/stopped. |
| `UNKNOWN` | Preserve as unresolved solver outcome. | Unknown; no dependent task unblocks. |
| `INVALID_INPUT` | Contract/data validation error. | Do not retry unchanged; return actionable error. |
| `ERROR` | Preserve exception/error metadata and solver context. | Runtime decides bounded recovery; no pass. |

## Acceptance tests proposed

Once owners approve the bridge, use synthetic tests for: valid linear request/result binding; assignment path; malformed task mapping; missing criterion binding; OPTIMAL with validation true; FEASIBLE policy allowed/disallowed; infeasible; unbounded; timeout; unknown; invalid input; error; independent validation false; result evidence retained; wrong run/task ID; and retry-on-timeout policy. Until then these are test requirements, not executed contract tests.

## Ownership and blockers

Rini owns task/criteria semantics; Bisal owns solver payload/result guarantees; Rafi owns runtime invocation, timeouts, run state and side effects; Rihana owns independent verifier criteria/evidence. No owner approval or shared bridge implementation exists in reviewed refs. Do not modify either contributor module from the architecture branch.
