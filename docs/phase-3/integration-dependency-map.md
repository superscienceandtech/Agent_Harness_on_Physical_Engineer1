# Integration Dependency Map

**Audit status:** The diagram is a proposed dependency order. It is not evidence of an existing integrated system.

```mermaid
flowchart LR
  U[Structured synthetic task fixture<br/>intake implementation missing] --> P[Rini planner<br/>implemented on feature/planner]
  P --> O[Bisal optimization solver<br/>implemented on feature/optimization<br/>optional decision task]
  P --> R[Rafi runtime<br/>missing in available refs]
  O --> R
  R --> V[Rihana verifier interface<br/>missing in PLE refs]
  V -. external candidate only .-> X[Separate beam verifier<br/>Agent_Harness_on_Physical_Engineer2]
  V --> F[Recovery controller<br/>planner callback prototype only]
  F --> R
  R --> A[Artifact generator<br/>missing]
  A --> V
  R --> B[Tayef benchmark collector<br/>standalone, paths/provenance need repair]
  B --> Q[Reports and research evidence]
  H[Hirdi/Reyad frontend<br/>missing in available refs] -. proposed API .-> R
```

## Dependency notes

| Dependency | State | Gate before next stage |
|---|---|---|
| Intake → planner | Planner can accept structured goal+subtasks; no intake producer exists. | Decide whether first slice uses a structured fixture or whether an intake parser is in scope. Do not claim free-form decomposition if fixture-driven. |
| Planner → optimization solver | Planner's `OptimizationHandoff` can call an injected solver keyed by task ID; Bisal's adapter has a separate dictionary contract. | Owners agree request mapping, result preservation, status handling, validation evidence and dependency semantics. |
| Planner/solver → runtime | Runtime implementation unavailable. | Rafi supplies source/API, ownership, state model and test evidence. |
| Runtime → verifier | No PLE verifier; separate repo has one narrow beam checker. | Rihana confirms intended module and interface; agree boolean/tri-state/findings/evidence mapping. |
| Runtime/verifier → recovery | Rini has a local bounded callback guard; no controller/runtime integration. | Define retryable classes, idempotency, hard budgets, state and stop semantics. |
| Runtime → artifacts | No generator. | Define deliverables and artifact manifest/checksum validation. |
| Runtime → benchmark | Tayef collector expects external evaluator output; path assumptions/provenance need correction. | Confirm official evaluator, metadata envelope and synthetic exclusion before measured runs. |
| Frontend → backend | Both implementations absent. | Agree API after runtime contract, not before. |

## Critical path

Confirm actual runtime and verifier owners → approve minimal request/plan/execution/verification envelopes → implement a synthetic vertical slice → test failures and artifacts → add solver handoff → repair benchmark provenance and run a measured baseline if authorized → add frontend integration. Optimization and frontend work are not prerequisites for the smallest intake/planner/runtime/verifier slice.
