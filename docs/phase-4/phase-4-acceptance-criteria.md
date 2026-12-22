# Phase 4 Acceptance Criteria

**Status:** Proposed. This document defines exit evidence; it does not claim the criteria have been met.

## Source intake

- [ ] Exact source repository/ref/commit recorded for runtime, verifier, planner, solver, research toolkit and frontend.
- [ ] Runtime and verifier owners confirm their authoritative source and module scope.
- [ ] External verifier repository is explicitly accepted or rejected as relevant; PR #16 is not used as approval evidence.
- [ ] Dependencies, test commands/results, permissions, side effects and integration restrictions are recorded.

## Contract specification and approvals

- [ ] Task request, planner output, solver request/result, runtime execution request/result, verifier request/result, ID and evidence/provenance records have required/optional fields, types, validation, errors, versions, owners and compatibility rules.
- [ ] Each contract is labeled `proposed`, `blocked` or `owner-approved` with explicit source of approval. No approval is inferred from implementation, documentation, PR merge or test pass.
- [ ] Producers and consumers approve the same version and acceptance fixtures.
- [ ] Unknown, timeout, cancelled, malformed, infeasible and solver error cannot silently become pass.

## Planner–solver bridge

- [ ] Decision-task-to-solver-request mapping is explicit and versioned.
- [ ] Objective/constraints/units/assumptions are supplied by responsible owners; not derived from opaque criterion text.
- [ ] Full `SolverResult` and independent-validation evidence are preserved.
- [ ] Criterion bindings are owner-defined and verifier-mediated; a single solver Boolean does not satisfy all criteria by default.
- [ ] Tests cover optimal/feasible policy, infeasible, unbounded, timeout, unknown, invalid input, error, bad mapping and failed independent validation.

## Execution and verification semantics

- [ ] `pending`, `running`, `passed`, `failed`, `unknown`, `timeout`, and `cancelled` have agreed semantics and valid transitions.
- [ ] Only exact artifact revision with all required criteria passed can produce final `passed`.
- [ ] Retry, idempotency, cancellation, budget, recovery and resume rules are runtime-owned and tested.
- [ ] Evidence references bind to run/task/plan/artifact revision and are access-controlled.
- [ ] Missing evidence and verifier warning/error remain unknown or otherwise explicitly non-pass according to approved policy.

## Benchmark integrity

- [ ] Canonical toolkit layout and executable documented commands verified in a clean checkout.
- [ ] Machine-readable `data_kind` is enforced; old rows without it are unknown and excluded from measured reports.
- [ ] Synthetic demo records have `measured=false` and cannot enter measured summaries.
- [ ] Task-set, evaluator/judge, harness, model/config, raw data checksum and collection provenance are preserved.
- [ ] Cost appears only with a verified source and accounting rule.

## Testing and release evidence classes

| Evidence class | Required meaning | Current Phase 4 status |
|---|---|---|
| A. Isolated component | One component or focused change; branch/commit, snapshot, command, environment, test count and result recorded. | Existing Phase 3 results are documented; no new code tests in Phase 4. |
| B. Branch-level suite | Complete suite for one contributor branch snapshot. | Planner 23 and optimization 52 previously reproduced; not integration evidence. |
| C. Contract/integration | Actual producer and consumer exchange records using owner-approved contracts. | Not available; interfaces blocked/unapproved. |
| D. End-to-end | Intake through runtime, verifier, artifact and final result. | Not available; no E2E test found or run. |

## Reproduced test evidence

These are historical Phase 3 reproductions, included to make the evidence boundary explicit. They are not Phase 4 tests and do not establish cross-component readiness.

| Source repository / branch or commit | Isolated snapshot | Command | Tests / actual result | Limitations |
|---|---|---|---|---|
| PLE repository, `origin/feature/planner@340ddba` (Rini) | `/tmp/ple-phase3-rini-audit` | `python -m unittest discover -s tests -v` | 23 tests passed | Isolated planner branch snapshot only; no runtime, solver-service or verifier exchange. Not a test of current `develop`. |
| PLE repository, `origin/feature/optimization@164e819` (Bisal) | `/tmp/ple-phase3-opt-audit` | `python -m pytest -q` | 52 tests passed in 3.13s | Isolated solver branch snapshot only. Python 3.14.7, NumPy 2.5.3, SciPy 1.18.1, OR-Tools 9.15.6755 and pytest 9.1.1 differed from pinned dependencies. Not a planner/runtime integration test. |
| `superscienceandtech/Agent_Harness_on_Physical_Engineer2`, `develop@92617a471600bd80e345e4283908e627ffd17426` (separate beam-verifier candidate; PR #16 is merged) | `/tmp/ple-phase3-verification` | `python -m pytest -q tests/test_source_validation.py` | 8 tests passed in 1.52s | Focused source-validation tests only, not the full verifier suite and not proof this is the PLE verifier. A full-suite collection attempt stopped because `hypothesis` was unavailable (`ModuleNotFoundError`). |

Classification: the planner and solver reproductions are **A: isolated component / B: branch-level suite** for their respective snapshots. The focused external verifier run is **A: isolated component**. No **C: contract/integration** or **D: end-to-end** test is available. These results must not be combined into an integration-readiness claim.

Phase 4 documentation validation: all Phase 4 Markdown files must pass link/anchor and whitespace checks, and `git diff --check` must pass. If any foundation code is added in a later approval, run exact relevant tests and record source snapshot/environment/result separately; do not report documentation checks as code tests.

## Exit decision

Phase 4 may claim “contract foundation specified” only when specifications are complete and owner approvals are recorded. It may claim “integration foundation implemented” only when code/contract fixtures are present and tested. It may claim “integration ready” only after at least one class C contract test path and the approved synthetic vertical slice pass. **Current status: blocked on runtime/verifier owner source and approval; no integration-ready claim.**
