# Planner–solver candidate integration

The local workflow connects the planner, runtime lifecycle, candidate structural
checker and optimization adapter using a synthetic resource-allocation model.
The solver snapshot is Engineer1 `feature/optimization` at
`22a0d116b802dd72c3fc43266b6cc2d513ca5660`. Runtime and verifier snapshots are
listed in `integration/README.md`.

`src/criterion_handoff.py` binds results to the task ID and a digest of the
submitted model. Each declared criterion has its own host-supplied check.
Missing checks, mismatched bindings and unsuccessful solver statuses leave the
criteria unmet. The example independently validates variable values against the
model and separately checks the reported objective against the example's cost
limit. The full solver response and individual decisions are preserved in the
local report. A digest detects a changed request in this local workflow and
does not establish the identity or authenticity of a remote solver.

Run with Python 3.11 or newer and the solver snapshot's dependencies from its
`pyproject.toml`. The following paths refer to separate local checkouts.

```powershell
python integration/run_solver.py --runtime-src ../runtime/rafi/src --verifier-root ../verifier/verification --solver-src ../optimization/src --output reports/solver_component_integration.json
python integration/run_local.py --runtime-src ../runtime/rafi/src --verifier-root ../verifier/verification --test
```

The runner checks a feasible case and an infeasible case. These are local
candidate runs. The existing `OptimizationHandoff.verify` remains a legacy
coarse-grained example and should not be used for independent criterion checks.

## Remaining acceptance decisions

- Rini, Bisal and Rafi need to agree on the versioned model mapping, units,
  criterion definitions, result binding, and supported solver statuses.
- The runtime owner needs to confirm durable attempts, idempotency, run/plan
  revision correlation and resume behavior.
- The verifier owner needs to confirm the intended source and evidence contract.
  The candidate plan checker checks structure only.
- Yousuf needs to record the accepted versions and integration decision. The
  approved host workflow and evidence must then be exercised and recorded.

No owner approval or production integration is implied by these local results.
