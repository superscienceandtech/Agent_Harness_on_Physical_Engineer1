# Rini — final planner handover

## Milestone evidence

The linked *PLE Vanguard 10-Member Timeline & Study Plan*, page 4, lists
Rini's assignments in date ranges. The dates below follow that timeline.

| Dates | Assigned work | Evidence and state |
| --- | --- | --- |
| 12–14 Dec | Task types and plan/step structures | Typed models in `src/planner.py` and versioned schemas. Local design ready; shared contract approval remains open. |
| 15–18 Dec | Decomposition, dependency graph and deterministic baseline | Planner implementation and regression suite. Locally checked. |
| 19–22 Dec | Completion criteria, bounded replanning and loop detection | Planner and runtime adapter with regression coverage. Locally checked. |
| 23–26 Dec | Evaluate public tasks and record invalid plans and rework | `docs/evaluation_report.md` and public evaluation reports. Manually translated cases. |
| 27–29 Dec | Improve planning failures and add regression cases | Guarded recovery, repeat-state and dependency checks. Frequency in production remains unmeasured. |
| 30 Dec–1 Jan | Integrate runtime/verifier and profile steps and latency | Local candidate workflows and `reports/component_profile.json`. Approved host integration remains open. |
| 3 Jan | Algorithm documentation | This handover, `docs/evaluation_report.md`, and `reports/scaling_profile.json` document the algorithm, assumptions and local measurements. |
| 4 Jan | Final planner integration handover | `integration/README.md`, `integration/CONTRACT_REVIEW.md`, `docs/planner_solver_candidate.md` and `docs/run_checkpoint_candidate.md` describe the candidate integration and open decisions. |
| 5 Jan | Final integration support | Run the validation command and use the support steps in this handover. Host execution and freeze sign-off remain open. |

## Validation

From the planner root, with the component checkouts and dependencies described
in `integration/README.md` and `docs/planner_solver_candidate.md`:

```powershell
python integration/validate_all.py --runtime-src ../runtime/rafi/src --verifier-root ../verifier/verification --solver-src ../optimization/src --output reports/release_validation.json
python integration/profile_components.py --runtime-src ../runtime/rafi/src --verifier-root ../verifier/verification --output reports/component_profile.json
```

The component profile measures 20 runs per case after three warmups. It
records executed step counts, median and p95 local wall time. It includes
setup, checking, simulation and verification. It excludes network latency.

The validation command also checks the saved reports against each other.
To check them independently, run `python integration/check_evidence.py`.
This checks case IDs, step counts, outcomes, fault-injection results and solver
criterion decisions. It does not rerun the saved evaluations or establish
host acceptance.

The validation report records each component's Git commit and worktree state
when available, together with a SHA-256 fingerprint of Python files under the
provided component directory. The planner fingerprint covers `src/`.
An unavailable Git revision is recorded as null. The fingerprint excludes
non-Python files and does not capture installed dependencies or host settings.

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

## Integration support

1. Record the planner commit and the runtime, verifier and solver revisions used.
2. Run `integration/validate_all.py` with the component paths above and retain
   the generated report. If a check fails, use its `error_tail` to identify
   the failing workflow and rerun that workflow after a correction.
3. For the approved host run, record the run ID, plan revision, criterion
   outcomes, failure handling and end-to-end latency in the handover.
4. Record each owner decision and exact accepted version in
   `integration/CONTRACT_REVIEW.md` when the owner provides it.

Local validation can be completed independently. The host run and owner
decisions require the approved host and the respective owners.

The local planner–solver workflow and distinct criterion checks are described in [planner_solver_candidate.md](planner_solver_candidate.md).
