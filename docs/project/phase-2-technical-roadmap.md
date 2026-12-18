# Phase 2 Technical Roadmap

**Status:** Proposed sequence from the 2026-12-19 integration review. Shared implementation work requires Yousuf's approval and the relevant module owner's agreement.

## Phase 2 objective

Move from architecture-only documentation to owner-reviewed, testable boundaries. This phase does not merge contributor branches, rewrite modules, or claim system integration.

## Work sequence

| Step | Work | Owner(s) | Exit evidence | Gate |
|---|---|---|---|---|
| 1. Confirm sources | Identify authoritative repos/refs for Rafi runtime and Rihana verifier/tests; verify official competition requirements/evaluator. | Rafi, Rihana, Yousuf, Abid | Exact refs, requirement source register, module/test inventory. | No contract freeze before source identification. |
| 2. Review planner contract | Walk Rini v1 schemas and callback adapter against runtime needs; decide stable IDs, run wrapper, completion criteria, error mapping, resume binding. | Rini, Rafi, Yousuf | Recorded decisions for D-03–D-08; approved version strategy. | Preserve Rini module unchanged until approval. |
| 3. Review verifier contract | Inspect verifier implementation and tests; define criterion IDs, pass/fail/unknown, findings, evidence refs, completion aggregation. | Rihana, Rafi, Rini | Test catalogue and agreed request/response schema. | No runtime completion on unknown/unverified. |
| 4. Review benchmark provenance | Approve run manifest and task result fields; add machine-readable synthetic provenance plan; verify prices and evaluator metadata. | Tayef, Abid, Yousuf | Contract decision, provenance source, migration plan, synthetic-data guard design. | Do not consume demo data as measured evidence. |
| 5. Contract test design | Define producer/consumer fixtures for plan, execution, verifier, resume, benchmark, and failure cases. | Relevant owners; Rihana QA coordination | Contract test cases and expected outcomes, owned by modules. | Tests must reflect approved contracts. |
| 6. Adapter implementation proposal | Scope the minimum adapter needed between planner and actual runtime/verifier. | Rafi, Rini, Rihana | Reviewable implementation plan with file ownership and compatibility strategy. | Seek explicit approval before changing shared code. |
| 7. Controlled integration | Implement only after approval; integrate one boundary at a time and capture traces, artifacts, errors, and budgets. | Each module owner | Integration tests and traceable run reports. | No direct merge or cross-owner edits without approval. |
| 8. Measured baseline | Run verified public dev tasks with frozen config, actual evaluator, machine-readable provenance, and synthetic exclusion. | Tayef, Rafi, Yousuf | Raw task results, run manifest, reproducible analysis, limitations. | No performance claims before evidence review. |

## Immediate architecture outputs

- [Integration compatibility matrix](../architecture/integration-compatibility-matrix.md)
- [Planner–runtime contract proposal](../architecture/planner-runtime-contract-proposal.md)
- [Runtime–verifier contract proposal](../architecture/runtime-verifier-contract-proposal.md)
- [Benchmark metadata contract](../research/benchmark-metadata-contract.md)
- [Unresolved decisions register](../architecture/unresolved-decisions-register.md)

All are proposals for owner review. The only verified implementation in this set is the isolated planner prototype and Tayef's experiment toolkit on their respective refs; no Rafi runtime or Rihana verifier implementation was available in the inspected refs.
