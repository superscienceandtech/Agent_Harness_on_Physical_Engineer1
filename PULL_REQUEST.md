# PR: Add Rini's planning engine baseline

- **Target repository:** `superscienceandtech/Agent_Harness_on_Physical_Engineer1`
- **Target branch:** `feature/planner`

## Summary

- Add typed goal/task models, explicit task decomposition, dependency validation,
  and a deterministic topological planner.
- Add completion checks, bounded retries/replanning, and a callback-based
  runtime adapter.
- Add versioned JSON request/plan/verifier contracts, schemas, and an end-to-end
  service contract example.
- Add regression cases, manually translated Blocks-world evaluation cases,
  reproducible planner profiling across independent, chain, and layered DAGs,
  and implementation documentation.
- Add a double-click Windows launcher, one-command PowerShell runner, and Bangla
  setup guide for Rini.
- Add a dated milestone status note with remaining integration dependencies.
- Document the proposed planner-to-optimization adapter boundary.
- Add a dependency-free callback bridge for optimizer decision steps.
- Return structured stop reports when host fingerprint/replan callbacks fail.
- Reject verifier criteria keys that are not declared for the planned step.
- Reject unknown fields in versioned request, plan, verifier, and resume JSON.
- Resume a plan from host-persisted completed task IDs after interruption.
- Reject malformed or dependency-inconsistent saved completion state.
- Serialize host-managed resume progress with a versioned JSON contract.
- Persist bounded attempt/replan guards across process restarts.
- Export runtime execution reports as versioned JSON with a schema.
- Record the live solver package requirements separately from the dependency-free
  planner and mock workflow.

## Validation

- 23 standard-library regression tests passed in the local project.
- The service contract example was run and returned a successful completion
  response for its verified first step.
- The runtime recovery example was run and emitted an execution report matching
  the new JSON field shape; it also round-tripped through report validation.
- The optimizer handoff demo was run: validated `OPTIMAL` completed, while
  `INFEASIBLE` stopped with `needs_replan`.
- The same example completed a mixed three-step action/decision/verification
  workflow through the dispatcher.
- The resume example skipped its saved completed task and finished the remaining
  dependency-ordered steps while retaining the draft's prior attempt count.
- All five local examples were run after the strict JSON field validation change.
- The same demo covers one bounded recovery after the host revises an infeasible
  request.
- Three manually translated IPC Blocks instances pass the included local
  simulator; evaluation details are in `docs/evaluation_report.md`.
- The scaling benchmark compares three DAG shapes at three sizes, verifies equal
  task order, and records warmed repeated measurements and spread.

## Limits and review points

- The team's runtime and verifier source were not available. The adapter uses
  callbacks and is not end-to-end integration with the team application.
- The existing regression suite has not been rerun after the optimizer bridge,
  callback error handling, strict verifier-key change, resume support, and
  execution-report and persistent replanner-state serialization; the updated
  demos have been run.
- The IPC cases are manually translated and are not a full PDDL parser or full
  IPC benchmark run. Timing numbers are local microbenchmarks.
- Please confirm the JSON contract and namespaced task IDs before wiring this
  into the host runtime.
