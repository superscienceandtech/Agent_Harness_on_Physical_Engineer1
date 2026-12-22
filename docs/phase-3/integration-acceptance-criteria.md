# Integration Acceptance Criteria

**Status:** Proposed release gates; not evidence that any gate has passed. Test descriptions are required future evidence unless explicitly labeled as reproduced below.

## Evidence classes

| Class | Definition | What it can establish | What it cannot establish |
|---|---|---|---|
| A. Isolated component tests | Focused tests for a module or change run against a source snapshot. | Local behavior covered by those tests. | Compatibility with another team module or full system readiness. |
| B. Branch-level tests | Entire test suite in one contributor branch/source snapshot. | Branch-local regression coverage under the recorded environment. | Cross-branch integration or production behavior. |
| C. Integration tests | Two or more actual modules connected over the intended contract. | Contract and behavior across those connected modules. | Complete user journey unless all required components are present. |
| D. End-to-end tests | Intake through runtime, verifier, artifacts and final result in a full system. | Demonstrated system flow for the tested scenario. | General reliability outside tested scope. |

Current reproduced evidence: planner 23/23 and optimizer 52/52 are class B snapshots; external verifier source-validation 8/8 is class A. No class C cross-owner integration or class D end-to-end test was found or reproduced. Rini's mock callback and optimizer dispatch tests remain class A/B prototype tests, not team integration.

## Gate 0 — ownership and source evidence

- Record exact repository, branch/commit, owner, public interfaces, tests and dependencies for every required component.
- Confirm runtime source from Rafi and verifier source/interface from Rihana; do not infer ownership from external repo labels.
- Confirm official competition rules and data permissions before using any competition task.
- Keep all contract decisions proposed until owner approval is recorded.

## Gate 1 — contract conformance

- Request, plan, execution, verifier, artifact and benchmark records are versioned and have defined unknown/error behavior.
- `run_id`, `goal_id`, `task_id`, plan revision and artifact revision correlate across logs and records.
- Producer and consumer reject unsupported schema versions and unexpected fields as agreed.
- Dependencies block downstream tasks until approved completion semantics are satisfied.
- Test fixtures include malformed input, wrong IDs, missing fields and version mismatch.

## Gate 2 — synthetic vertical slice

Use a synthetic practice task only. Until official rules are verified, do not load competition data or hidden material.

**Required flow:** structured task fixture → planner → actual runtime → approved verifier → final result and artifact manifest.

Acceptance requires:

1. Intake origin and scope are recorded; if a fixture supplies subtasks directly, report that no natural-language decomposition was tested.
2. Planner produces deterministic task IDs, dependencies and completion criteria; runtime consumes the agreed plan without field loss.
3. Runtime records run/task IDs, attempts, timestamps, budgets, structured outcomes and tool/model usage as available.
4. Verifier checks the exact artifact revision with independent evidence and returns agreed criterion outcomes/findings.
5. Only verified pass can complete the task; fail and unknown remain distinct and do not unblock dependents.
6. Final result references the verified artifact/checksum and communicates limitations.
7. Test one passing flow, one invalid input/plan, one verification failure, one unknown/missing-evidence case, one timeout/stop and one missing/corrupt artifact.
8. Keep a separate trace for every run; distinguish mock/contract simulations from actual integrated execution.

Until Rafi's runtime and Rihana's intended verifier are present and approved, this gate is blocked. Mock-only demonstrations do not satisfy it.

## Gate 3 — recovery, state and side effects

- Attempt/replan budgets are enforced by the runtime as well as planner guards.
- Repeated-state detection uses normalized state; failures and prior artifacts remain in history.
- Retry behavior is defined per operation, including idempotency or duplicate-side-effect protection.
- Resume binds completed work to run, plan revision, verifier evidence and artifact checksum.
- Tests inject repeated failure, callback exception, timeout, process interruption, stale resume state and partial side effect.

## Gate 4 — optimization integration

- Solver operation/request is mapped to one planner decision task by a stable ID and contract version.
- Full `SolverResult` status, objective, solver/version, runtime, diagnostics and `independent_validation` evidence are preserved.
- Only OPTIMAL/FEASIBLE plus valid independent validation may be eligible for verified completion; infeasible, unbounded, timeout, unknown, invalid input and error remain non-success.
- Units, assumptions, engineering formulas and output constraints are supplied/checked outside the generic optimizer unless explicitly modeled.
- Tests cover success, infeasible, timeout, invalid, wrong mapping, failed independent validation and verifier disagreement.

## Gate 5 — benchmark integrity

- Run manifest contains `data_kind`, task-set/evaluator revisions, harness commit, model/judge config and collection provenance.
- Synthetic rows carry a machine-readable synthetic marker and cannot enter measured aggregates; missing `data_kind` fails closed.
- No cost is reported without verified pricing and token-accounting source.
- Raw results remain preserved; missing/unmeasured tasks and exclusions have denominators and reasons.
- Reports can be regenerated from records; controlled baseline/ablations use paired tasks/configuration.

## Current actual evidence

| Evidence class / suite | Source repo and branch/commit | Isolated snapshot | Exact command | Actual result | Limitations |
|---|---|---|---|---|---|
| B. Planner branch suite | PLE repo, `origin/feature/planner@340ddba` | `/tmp/ple-phase3-rini-audit` extracted from that commit | `python -m unittest discover -s tests -v` (Python 3.14.7) | 23 passed in 0.017s. | Planner-only suite; no actual Rafi runtime/verifier. |
| B. Optimization branch suite | PLE repo, `origin/feature/optimization@164e819` | `/tmp/ple-phase3-opt-audit` extracted from that commit | `python -m pytest -q` | 52 passed in 3.13s; Python 3.14.7, NumPy 2.5.3, SciPy 1.18.1, OR-Tools 9.15.6755, pytest 9.1.1. | Versions differ from pinned dependencies; no PLE task or integrated runtime. |
| A. External verifier source-validation | `Agent_Harness_on_Physical_Engineer2`, `develop@92617a471600bd80e345e4283908e627ffd17426` | `/tmp/ple-phase3-verification` shallow clone at exact develop SHA | `python -m pytest -q tests/test_source_validation.py` | 8 passed in 1.52s. | Focused PR #16 regression only; separate repo and one beam verifier. |
| A. External verifier full suite attempt | Same external repo/ref | `/tmp/ple-phase3-verification` | `python -m pytest -q` | Collection stopped with `ModuleNotFoundError: hypothesis` in `tests/test_verifier.py`; zero full-suite result. | Hypothesis is not installed in audit environment. |
| B. Rini owner-reported full workflow | PLE repo, `origin/codex/rini-planner@fcf8507` | Owner report in that branch; local snapshot not independently recreated for workflow | `powershell -ExecutionPolicy Bypass -File .\run_all.ps1` (as documented) | Owner reports five examples, 23 tests, public-task evaluation and scaling completed 2026-12-17. | Owner-reported, not independently rerun; standalone planner and Windows-oriented workflow. |

## Rollback/stop criteria

Stop the run and retain evidence if versions disagree, IDs fail to bind, verification is unknown, budgets are exceeded, artifact checksum changes after verification, a tool outcome is ambiguous, or provenance is absent. Roll back by disabling the affected adapter/feature route and returning an explicit blocked/stopped status; do not discard artifacts or records and do not silently downgrade to success.
