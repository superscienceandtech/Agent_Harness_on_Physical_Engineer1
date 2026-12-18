# Integration Contracts

**Status:** Proposed and unapproved. These are minimum logical boundaries, not finalized schemas or code APIs. Resolve them with each workstream before implementation.

## Contract conventions

- Every exchanged record should carry a `schema_version` and stable run/task identifiers.
- Producers own validation of their output; consumers validate input and reject unsupported versions.
- Errors are structured outcomes with a category, message, retryability, and relevant IDs. Do not encode errors as successful empty results.
- Evidence and artifact references carry provenance. Do not place credentials or unrestricted raw secrets in records or logs.
- The final field names, requiredness, enums, and transport are pending owner agreement.

## Proposed logical interfaces

| Boundary | Proposed request | Proposed response | Owner(s) to confirm |
|---|---|---|---|
| UI → intake | Goal text, constraints, requested deliverables, workspace/run options. | Normalized goal or clarification/error response. | Hirdi, Reyad, Rafi. |
| Intake → discovery | Goal ID, allowed roots, required context types. | Input manifest with path/reference, type, provenance, and access state. | Rafi; UI scope with Hirdi. |
| Discovery → planner | Goal request plus manifest references and explicit constraints. | Plan with stable task IDs, dependencies, and completion criteria. | Rini, Rafi. |
| Planner → runtime | Versioned plan and initial run policy/budgets. | Execution report with task statuses, attempts, timing, and terminal state. | Rini, Rafi. |
| Runtime → model adapter | Model-neutral request, model policy, context references, timeout and budget. | Response, usage, selected model/config metadata, provider outcome. | Tayef, Rafi. |
| Runtime → tool/computation | Typed operation, scoped arguments, authorization context, limits. | Typed result, side-effect/artifact manifest, execution metadata. | Rafi, Bisal, relevant tool owners. |
| Runtime → verifier | Task/artifact references, acceptance criteria, evidence references. | Criterion-level pass/fail/unknown results, findings, verifier metadata. | Rihana, Rafi. |
| Failure → recovery | Failed task, failure category, current state, attempts, unmet criteria. | Retry/repair/replan/stop decision and rationale. | Rini, Rafi, Rihana. |
| Run → artifact service | Deliverable specification and verified source results. | Artifact manifest, validation status, output references. | Rafi and deliverable owners. |
| Run → benchmark collector | Raw result record, task IDs, run metadata, artifact/grader references. | Ledger rows and collection warnings. | Tayef, Abid. |

## Candidate fields for review

The following field groups are design prompts, not a schema commitment:

- **Goal request:** `schema_version`, `goal_id`, `description`, `constraints`, `deliverables`, `input_scope`, `run_policy`.
- **Task/plan:** `task_id`, `description`, `task_type`, `depends_on`, `completion_criteria`, `step_number`.
- **Execution report:** `run_id`, `status`, `completed_task_ids`, `failed_task_id`, `attempt_counts`, `resource_usage`, `artifacts`, `events`.
- **Verification result:** `task_id`, `criteria_results`, `findings`, `evidence_refs`, `verifier_id`, `verifier_version`.
- **Benchmark record:** task set/version, experiment, harness commit, model/provider/config, judge/evaluator, score, measured status, status/failure code, elapsed time, token counts/cost, and notes.

## Existing prototype contracts to review

Rini's remote planner branch contains version-1 JSON schemas for goal requests, plans, verification, completion responses, execution reports, and resume state. Its `service.py` facade accepts a goal request and returns a plan; its runtime adapter accepts caller-supplied execute/verify callbacks. Rini's own integration notes say that the actual runtime is absent and that identifier namespacing, verifier criterion keys, and runtime state fingerprints need confirmation. Adopt or adapt these schemas only after review by Rafi and Rihana.

Tayef's toolkit reads official `eval/run.py` result JSON and records model, judge, task score/status, tokens, runtime, and optional cost. Its collector expects the evaluator repository at a neighboring `ple` path, which is absent from the audited branch. Pricing is intentionally null until the organizer's definition is checked. The toolkit data layout on Tayef's branch is timestamped, whereas its README examples use unprefixed directories; agree on canonical paths before integrating it.

## Minimum integration acceptance criteria

1. Producer and consumer validate the same schema version and identifier semantics.
2. Dependency execution is blocked until prerequisites are complete.
3. A verifier cannot mark a task complete using unknown criteria or missing evidence.
4. Tool/runtime errors, partial side effects, and retryability are distinguishable.
5. Resume state preserves completed work without skipping unverified tasks.
6. Resource and retry limits have defined terminal behavior.
7. Every benchmark result can be traced to exact task set, code revision, model/judge configuration, and evaluator.
8. Synthetic data is labeled and excluded from measured-result reports by default.
