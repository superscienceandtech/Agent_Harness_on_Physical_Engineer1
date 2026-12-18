# Unresolved Decisions Register

**Snapshot:** 2026-12-19. “Verified” indicates source/ref inspection, not approval. Decisions remain open until an owner records an answer and affected contract versions are updated.

| ID | Decision / question | Evidence today | Needed from | Impact if unresolved | Proposed next action |
|---|---|---|---|---|---|
| D-01 | Which official competition requirements and evaluator revision are authoritative? | No official spec/evaluator in the audited `develop` base. | Yousuf / Abid | Task, scoring, data and submission design may be wrong. | Add source register with revision/date and exact requirements before benchmark lock. |
| D-02 | Which branch is the current authoritative Rafi runtime? | Inspected `origin/feature/runtime` is initial README-only commit. | Rafi | Cannot confirm runtime APIs, state or test behavior. | Provide repo/ref and handoff/API docs or runnable module. |
| D-03 | Is Rini's planner contract v1 adopted? | Strict schemas and prototype exist on `origin/codex/rini-planner`; its docs say proposed. | Rini, Rafi, Yousuf | Adapter/version drift and duplicate task schemas. | Review planner-runtime proposal; decide preserve-v1 plus wrapper or versioned evolution. |
| D-04 | Who creates subtasks from free-form goals? | Rini v1 requires explicit subtasks; no parser implementation available here. | Rini, Rafi, Tayef | Intake-to-planner gap. | Assign decomposition ownership and output quality criteria. |
| D-05 | What are canonical task and run IDs? | Rini namespaces task IDs under goal; no run ID in planner schemas. | Rafi, Rini, Rihana | Correlation/resume ambiguity across runs and evaluations. | Define globally unique run ID and stable goal/task ID semantics. |
| D-06 | What constitutes verified completion? | Rini prototype uses booleans; verifier implementation absent. | Rihana, Rafi | False completion and dependency execution risk. | Approve pass/fail/unknown semantics, evidence requirements, and aggregation. |
| D-07 | Where is Rihana's verifier and test catalogue? | Inspected `origin/feature/verification` has only README. | Rihana | No verified verifier behavior or QA coverage. | Provide source ref, test inventory, fixtures and limitations. |
| D-08 | Who owns durable run state and resume integrity? | Rini resume v1 stores goal ID and completed task IDs; runtime absent. | Rafi, Rini | Risk of skipping incomplete or stale work. | Bind resume to run, plan revision, completion evidence, artifact checksums. |
| D-09 | What schemas represent tool requests, side effects, and artifacts? | Not present in reviewed runtime/planner base. | Rafi, relevant tool owners | Unsafe/unreproducible side effects and incomplete deliverables. | Define typed operation, permission, idempotency and artifact-ref models. |
| D-10 | What is authoritative benchmark/task-set/evaluator metadata? | Tayef expects neighboring `ple` repo; absent from reviewed base. | Tayef, Yousuf | Scores cannot be independently reproduced. | Confirm official repo/revision, task checksum and evaluator/judge version. |
| D-11 | How must synthetic provenance be represented? | Demo rows currently contain `measured: true` and no synthetic field. | Tayef | Fake runs can enter measured reports. | Require machine-readable `data_kind`; synthetic records fail closed from measured aggregates. |
| D-12 | Which pricing and token-accounting definition applies? | Tayef pricing config values are null; README refers to organizer post. | Tayef, Abid | Cost ranking invalid or missing. | Verify authoritative source; record source revision and units in manifest. |
| D-13 | What is the canonical evaluation toolkit layout? | Tayef directories are timestamped while README documents generic paths. | Tayef | Documentation commands and integrations may target wrong paths. | Select canonical layout and compatibility/migration policy. |
| D-14 | Which benchmark claims can use single runs or internal judges? | No integrated measured baseline. | Yousuf, Tayef, Rihana | Overstated significance or grader bias. | Predefine repeats, pairing, judge handling and uncertainty reporting. |
| D-15 | What are frontend and operational contracts? | Hirdi/Reyad/Abid source not available on reviewed refs. | Hirdi, Reyad, Abid | UI coupling, missing controls, retention/budget mismatch. | Gather their current API needs and operational constraints. |

## Decision record format

For each resolved item, record: decision ID, decision, alternatives considered, owner approvals, date, affected schemas/contracts, migration/version impact, and evidence links. A decision should not be inferred from an isolated prototype or branch name.
