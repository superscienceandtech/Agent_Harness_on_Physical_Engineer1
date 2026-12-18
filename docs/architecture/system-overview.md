# PLE Engineering Agent: System Overview

**Status:** Architecture proposal for review. Component boundaries and wire contracts below are not team-approved interfaces.

## Purpose and evidence boundary

The project aims to build an autonomous engineering agent that can turn a request into verified engineering deliverables. The `develop` base commit reviewed for this PR contains only a project title in `README.md`; this branch adds architecture documentation but does not contain a harness implementation, evaluator, or official competition specification. The architecture is therefore a proposed target, not a description of a working system.

Repository evidence on other branches is useful for integration planning but is not part of this branch: Tayef's research toolkit is on `feature/tayef-model-research`, and Rini's planner prototype and schemas are on `origin/codex/rini-planner`. The planner prototype orders explicit task graphs and exposes callback-based handoff examples; it is not an integrated tool runtime. Tayef's demo source and README describe generated examples as synthetic, but their raw records lack a synthetic flag. Neither source establishes end-to-end competition results.

## Proposed architecture

The system is organized around an orchestrator that owns a task run and passes versioned records between specialized modules. Each module reports structured outcomes and evidence. The orchestrator retains run state, enforces dependencies and budgets, routes failures, and decides whether a deliverable can be marked complete.

```mermaid
flowchart LR
  U[User request] --> I[Intake and parsing]
  I --> C[Context and file discovery]
  C --> P[Planning]
  P --> O[Run orchestrator]
  O --> M[Model adapter]
  O --> T[Tool execution runtime]
  O --> E[Engineering computation]
  M --> O
  T --> O
  E --> O
  O --> V[Independent verification]
  V -->|pass / findings| O
  O --> R[Recovery and replanning]
  R --> O
  O --> A[Artifact generation]
  A --> V
  O --> S[(Run state and evidence)]
  S --> B[Benchmark and reporting]
  O --> L[Logs and observability]
```

The diagram shows proposed responsibilities and information flow. It does not imply that any of these modules, beyond the isolated planner and research prototypes described above, are implemented or integrated in this branch.

## Architectural principles

1. **Contracts before integration:** agree on identifiers, schemas, ownership, and error semantics with each workstream before wiring modules together.
2. **Evidence travels with outputs:** preserve input references, assumptions, units, tool records, model metadata, verifier findings, and artifact locations.
3. **Independent checks:** do not treat model self-review as the sole verification of engineering calculations or deliverables.
4. **Bounded execution:** define time, tool, retry, token, and cost budgets, with a recorded stop reason when a budget is reached.
5. **Reproducible evaluation:** version the task set, harness revision, model configuration, judge, and scoring method for every result.
6. **Safe artifact handling:** restrict operations to explicitly authorized inputs and output locations; record generated and modified files.

## Proposed run lifecycle

1. Intake converts the request into a normalized goal and constraints, or records unresolved questions.
2. Discovery returns an input manifest with provenance and access outcomes.
3. Planning returns a dependency graph and completion criteria.
4. The orchestrator schedules eligible steps and records state before and after execution.
5. Model, tool, and computation modules produce outputs with structured metadata.
6. Verification checks criteria and evidence; failed criteria become findings.
7. Recovery may retry or replan within configured bounds, or stop with a reason.
8. Artifact generation validates required paths, formats, and contents.
9. The run report captures outcome, artifacts, verification, resource use, and provenance.
10. Benchmark tooling aggregates only records whose provenance and grading status are known.

## Current implementation evidence

- `develop` at the approved branch base contains only `README.md` with the project title.
- Rini's remote planner branch documents typed goals/tasks/plans, deterministic topological scheduling, bounded replanning, resume serialization, JSON schemas, and mock callback handoffs. Its documentation says free-form task decomposition and actual runtime/verifier integration are not present.
- Tayef's feature branch includes collection/report scripts, a failure taxonomy, a task catalog, and synthetic demo generation. The demo source and README identify the data as synthetic, but generated task records use `measured: true` and do not include a machine-readable synthetic flag. Its pricing configuration is unfilled, and the toolkit README mentions an external evaluator path not included in this branch.
- No official competition requirements or evaluator code were available in the audited checkout. Competition-specific assumptions must remain pending until verified against organizer materials.

## Decisions requiring team review

- Whether the orchestrator is a runtime service, a library in Rafi's backend, or both.
- Whether Rini's version-1 plan schema is adopted, revised, or kept as a planner-internal format.
- Which system owns canonical run state and artifact metadata.
- Which verifier evidence format Rihana will support and what constitutes completion.
- Whether model calls, tool calls, and deterministic engineering computations share one execution interface or have distinct interfaces.
- Which competition requirement source and evaluator revision are authoritative.
