# Rini planner handoff

The final handover and milestone evidence are in
[docs/rini_final_handover.md](docs/rini_final_handover.md).

The planner branch has been pushed and shared for review through
[PR #12](https://github.com/superscienceandtech/Agent_Harness_on_Physical_Engineer1/pull/12).
The runtime, verifier and solver contracts remain proposals pending owner
acceptance.

- Planner implementation and contracts live in `src/` and `schemas/`.
- Local examples and regression checks live in `examples/` and `tests/`.
- Runtime and candidate verifier integration instructions are in
  [integration/README.md](integration/README.md).
- Owner decisions and remaining acceptance steps are in
  [integration/CONTRACT_REVIEW.md](integration/CONTRACT_REVIEW.md).
- Public-case evaluations and local timing reports live in `evaluations/`
  and `reports/`.

Run `python -m unittest discover -s tests -v` for the standalone suite.
The component suite also requires the runtime and verifier checkouts described
in the integration README. Host acceptance and freeze sign-off remain open.

## Planner–solver candidate

The local solver workflow and per-criterion evidence checks are documented in [the candidate handover](docs/planner_solver_candidate.md). The solver and verifier contracts still require owner acceptance.

The proposed run and plan revision checkpoint is described in [the checkpoint handover](docs/run_checkpoint_candidate.md).
