# Phase 5 Blocker Resolution Plan

**Status:** Sequenced owner and evidence actions only. This plan authorizes no contributor-module edits or integration implementation.

## Dependency path

```mermaid
flowchart LR
  P[Planner: Rini plan v1] -->|1. task IDs, criterion IDs and explicit model mapping| S[Optimization Solver: Bisal adapter]
  S -->|2. full result + independent validation + evidence refs| R[Runtime: Rafi; source required]
  R -->|3. exact artifact/run/task refs and execution outcomes| V[Verifier: intended owner/source required]
  V -->|4. per-criterion outcome + evidence/findings| R
  F[Frontend: Engineer2 main; Hirdi] -. approved API owner, auth and DTOs .-> R
  B[Tayef benchmark toolkit] -. data_kind + manifest provenance .-> R
```

All arrows are **proposed**. Runtime→verifier return is a callback/result path, not an approved API. Frontend and benchmark paths are adjacent concerns; neither establishes runtime capability.

## Pairwise prerequisites

### Planner → Optimization Solver

1. Rini and Bisal approve a versioned mapping keyed by stable planner `task_id`, with distinct criterion IDs and explicit request revision.
2. Domain owners supply variables, objective, constraints, units, bounds, assumptions and source refs. Never synthesize these from free-text criteria.
3. Define handling for each solver status; preserve raw `SolverResult`, diagnostics, independent validation and request/result checksums.
4. Validate criteria independently. Solver `OPTIMAL`/`FEASIBLE` is candidate evidence only; no single boolean may satisfy every criterion by default.
5. Add compatibility fixtures for malformed mapping, all solver outcomes, failed independent validation and missing evidence.

### Optimization Solver → Runtime

1. Rafi provides authoritative runtime source/API and confirms library or process invocation, supported dependencies and capability boundary.
2. Approve run/task/plan revision and attempt bindings, timeout/budget ownership and transport/contract errors versus solver domain statuses.
3. Define how complete solver output and validation evidence are stored, checksummed, retrieved and passed to verification.
4. Define if solver calls are repeatable/idempotent, what timeout returns, and whether partial feasible incumbents survive recovery.
5. Confirm environment compatibility against declared solver dependencies and lock an integration environment.

### Runtime → Verifier

1. Rihana confirms authoritative PLE verifier source and whether Engineer2’s narrow beam verifier is in-scope; reconcile “Riana”/“Rihana”.
2. Approve verifier request/response with run/task/plan IDs, criterion IDs, exact artifact revisions/checksums, evidence refs and verifier version.
3. Define `passed` only after required criteria pass; keep `unknown`, `failed`, warning, verifier error, timeout and missing evidence distinct.
4. Define artifact validation, access, immutability, retention and verification invalidation when an artifact changes.
5. Test pass/fail/unknown/error/timeout, mismatched IDs, stale artifact, warning, missing criteria and malformed evidence using owner-approved fixtures.

### Frontend → Backend API

1. Yousuf and Rafi name the API owner and approve base URLs, auth/security boundary, versioned endpoints/DTOs, IDs, status/error vocabularies and artifact/log access.
2. Hirdi confirms client/server boundary and frontend behavior for loading, partial, stale, unknown and unavailable data.
3. Synthetic demo values must remain visibly synthetic and separate from measured backend results.

### Benchmark/evidence path

Tayef/Abid approve a versioned manifest and ledger compatibility policy, task/evaluator/model/judge/config/harness revisions, raw-result checksums, command/environment, and `data_kind`. Existing synthetic demo records must not enter measured summaries. No prices may be inferred while authoritative price inputs are null.

## Ordered unblock actions

| Order | Required action | Responsible owner(s) | Completion evidence | Gate unlocked |
|---|---|---|---|---|
| 1 | Supply authoritative runtime repo/ref/commit, source map, dependencies and test instructions. | Rafi | Reviewed source availability entry and runtime contract owner named. | A, B, E |
| 2 | Identify intended PLE verifier and resolve Riana/Rihana identity; decide whether Engineer2 verifier is relevant. | Rihana, Yousuf | Written source/scope decision and verifier owner. | A, B |
| 3 | Record owners’ decisions for task, plan, solver, runtime, verifier, IDs, retry and evidence contracts. | Each listed producer/consumer owner; Yousuf records | Versioned approval/rejection entries with acceptance fixtures. | B, C |
| 4 | Resolve planner-to-solver model and per-criterion mapping, preserving solver results and evidence. | Rini, Bisal, domain owner, Rafi | Versioned mapping plus positive/negative fixtures. | D |
| 5 | Approve final status, retry, idempotency, cancellation, timeout, resume and artifact-binding rules. | Rafi, Rini, verifier owner | Transition table and reviewed test cases tied to IDs/artifact revisions. | D, F |
| 6 | Establish shared test environment and benchmark provenance policy, including synthetic labeling. | Component owners, Tayef, Abid | Reproducible lock/commands; manifest/ledger and data-kind acceptance checks. | E, F |
| 7 | Implement approved contract tests in the authorized integration workstream; then request Phase 6 implementation approval. | Owners; separately authorized implementers | Passing C-level producer-consumer test and reviewable diff. | G |

Do not begin the end-to-end build until these actions are recorded and gate states are updated. Phase 6 scope should be proposed after, not before, source and contract owners confirm the vertical slice.
