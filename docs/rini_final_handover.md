# Rini — final planner handover

## Milestone evidence

| Date | Work and evidence | Status |
| --- | --- | --- |
| 31 Dec | Exercise the planner through the runtime lifecycle and candidate verifier on Blocks and Logistics. See `integration/` and the component reports in `reports/`. | Local candidate complete. The board does not identify a separate 31 Dec assignment. |
| 1 Jan | Final planning engine with deterministic ordering, dependency validation, bounded replanning and resume support. See `src/planner.py`, `src/resume_state.py`, and the regression suite. | Implemented and locally checked. |
| 2 Jan | Review algorithm assumptions and measured behavior against the public cases and scaling profile. See `docs/evaluation_report.md` and `evaluations/`. | Documentation and local measurements available. The board does not identify a separate 2 Jan assignment. |
| 3 Jan | Algorithm documentation and evaluation report, including public-case scope, failure handling and limitations. See `docs/evaluation_report.md` and the JSON reports. | Prepared for review. |
| 4 Jan | Planner integration handover with source versions, invocation commands and contract decisions. See `integration/README.md` and `integration/CONTRACT_REVIEW.md`. | Candidate handover prepared. Owner acceptance remains open. |
| 5 Jan | Integration support and freeze guidance. Re-run the regression and component suites before accepting a change. Record owner decisions and run the approved host workflow. | Local checks available. Host acceptance and freeze sign-off remain open. |

The 31 Dec and 2 Jan entries organize supporting work around the nearby board
milestones. Confirm any separate assignments with the project owner.

## Algorithm and limits

The planner turns explicit subtasks into a dependency graph, validates missing
dependencies and cycles, and uses a heap-based topological order with task IDs
as the deterministic tie breaker. The host supplies actions and evidence for
each completion criterion. Retry and replan bounds and repeated-state guards
limit repeated work. Persisted progress and counters must be stored by the host
when restarting a run.

The public cases are manually translated action sequences. They demonstrate
ordering and execution of those supplied tasks, including state checks in the
local component workflow. They do not establish autonomous PDDL planning,
optimal Logistics plans, full IPC coverage, or a deployed host integration.
Component timings include the local checker, simulator and criterion checks.
They do not measure network or production latency.

## Integration and freeze

Use the commands in `integration/README.md` with the recorded runtime and
verifier revisions. The runtime checks cancellation and deadlines between
callbacks, so a blocking callback must return before either is observed.

Before accepting the release, obtain the contract decisions listed in
`integration/CONTRACT_REVIEW.md`, run a representative workflow in the approved
host, and record the approved revisions, outcome, latency and owner decision.
After the freeze, rerun relevant checks for any proposed planner change.

The local planner–solver workflow and distinct criterion checks are described in [planner_solver_candidate.md](planner_solver_candidate.md).
