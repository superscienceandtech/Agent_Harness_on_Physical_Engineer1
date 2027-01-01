# PR: Add Rini's planning engine baseline

- **Target repository:** `superscienceandtech/Agent_Harness_on_Physical_Engineer1`
- **PR:** [#12](https://github.com/superscienceandtech/Agent_Harness_on_Physical_Engineer1/pull/12)
- **Shared branch:** `codex/rini-component-integration`

## Summary

- Add typed goal/task models, explicit task decomposition, dependency validation,
  and a deterministic topological planner.
- Add completion checks, bounded retries/replanning, persistent loop and retry
  state, and a callback-based runtime adapter.
- Add versioned JSON request/plan/verifier/resume/execution contracts and schemas.
- Add an injected optimizer callback bridge for decision tasks without adding a
  solver dependency to the core planner.
- Add local examples, manually translated Blocks-world evaluation cases,
  reproducible planner profiling, and implementation documentation.
- Add Windows and Bangla setup/run instructions.

## Validation performed

- All five local examples were run after strict JSON field validation was added.
- The resume example was rerun after persistent replanner state was added; it
  restored and retained the previous draft attempt count.
- The full `run_all.ps1` workflow completed successfully on 17 Dec 2026: all
  five examples, 23 regression tests, public-task evaluation, and scaling profile.
  Updated results are documented in `docs/evaluation_report.md`.
- All 23 standard-library regression tests passed on 17 Dec 2026 against the
  current branch, including optimizer, callback-error, strict validation,
  resume, execution-report, and persistent replanner-state changes.

## Limits and review points

- The branch is pushed and shared through PR #12. The earlier HTTP 403 blocker
  is resolved.
- The local runtime, verifier and solver integration remains a candidate.
  Contract acceptance and an approved host workflow are still pending.
- The IPC cases are manually translated; they are not a full PDDL parser or full
  IPC benchmark run. Timing numbers are local microbenchmarks.
- Please confirm the JSON contract and namespaced task IDs before wiring this
  into the host runtime.
