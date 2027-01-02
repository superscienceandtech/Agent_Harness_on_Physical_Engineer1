# Planner contract review

Status: proposed. No component owner approval has been recorded in this file.

## Evidence

- Planner integration adapter: `src/team_integration.py`.
- Runtime source: Engineer1 `feature/rafi-runtime` at
  `b6eb1f13686d0bec07cf64d9fbdaf7354745873f`.
- Candidate verifier: Engineer2 `develop` at
  `6910ff4ffefafdb549475351ef3852e3f54b043a`.
- Five public Blocks and two public Logistics cases completed through the local
  component workflow.
  Results are in `reports/blocks_component_integration.json` and
  `reports/logistics_component_integration.json`.
- The local integration suite covers success, rejected structure, failed
  criteria, corrupted effects, cancellation, and deadline handling.

## Decisions to record

| Owner | Decision needed | State |
| --- | --- | --- |
| Rini and Rafi | Confirm planner v1 request/plan schemas, goal-scoped task IDs, run ID correlation, and plan revision handling. | Not confirmed |
| Rafi | Confirm the authoritative runtime source, lifecycle states, deadline and cancellation behavior, and durable retry policy. | Not confirmed |
| Verifier owner | Confirm the authoritative verifier and whether Engineer2's plan checker is accepted for structural checks. Confirm per-criterion evidence and unknown outcomes. | Not confirmed |
| Rini and verifier owner | Confirm criterion IDs and separate decisions for each criterion. Missing evidence must leave the criterion unmet. | Not confirmed |
| Yousuf | Record the approved contract versions and integration acceptance decision after owner review. | Not confirmed |

The local adapter uses the runtime lifecycle and the candidate's structural
plan checker. Execution and domain verification are supplied by host callbacks.
The Blocks example supplies a local simulator and an independent transition
calculation. A passing structural check alone cannot mark a task complete.

## After approval

Record the owner, decision, exact version, and date for each contract. Run the
approved host workflow with its actual execution and evidence interfaces.
Record task and run IDs, per-criterion outcomes, failure handling, and measured
end-to-end latency. Resolve any mismatches before final handover.

## Planner–solver candidate

The local solver workflow and per-criterion evidence checks are documented in [the candidate handover](../docs/planner_solver_candidate.md). The solver and verifier contracts still require owner acceptance.

The proposed run and plan revision checkpoint is described in [the checkpoint handover](../docs/run_checkpoint_candidate.md).
