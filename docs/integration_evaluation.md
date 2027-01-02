# Planner integration and evaluation report

## Local results

The integration candidate uses the runtime lifecycle and the candidate
verifier's plan checker at the commits listed in
[`integration/README.md`](../integration/README.md). A synthetic two-step
workflow completed with a structural PASS. All 5 integration tests and all
23 planner regression tests passed on CPython 3.12.10 on Windows 11.

The public-case runners completed successfully. The generated reports record
five manually translated Blocks cases and two manually translated Logistics
cases as valid. The five Blocks plans matched the local breadth-first search
shortest lengths. Both domains reproduced the same ordering over 20 input
rotations. The injected missing dependency was repaired and the repeated state
and attempt limits were exercised. The invalid Logistics drive was rejected.

## Scaling

The local profile compares the heap scheduler with a sorted-list reference on
identical task graphs. Orders matched in all nine cases. At 1,500 tasks, the
reference/heap median ratios were 3.52 for independent tasks, 1.02 for chains,
and 2.66 for three-layer graphs. These measurements are specific to this
machine and run. The three-layer 100-task case favored the reference (0.77).

Raw results are in `reports/public_task_evaluation.json`,
`reports/logistics_public_evaluation.json`, and `reports/scaling_profile.json`.
The earlier `docs/evaluation_report.md` describes a historical run; use the
raw files for the latest measurements.

## Remaining decisions

- Confirm the authoritative runtime and verifier versions and the task,
  criterion, and evidence contracts with their owners.
- Run an approved representative workflow with the actual host execution and
  independent result verification callbacks.
- Measure end-to-end latency and complete the integration handover after
  review. The local profile measures planner time only.
- Expand benchmark coverage as required by the team. The current cases use
  manually translated actions and do not constitute a full IPC run.

The planner integration is shared in
[PR #12](https://github.com/superscienceandtech/Agent_Harness_on_Physical_Engineer1/pull/12).
No approval or merge is implied by these local results.
