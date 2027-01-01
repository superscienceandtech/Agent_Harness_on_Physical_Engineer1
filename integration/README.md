# Runtime and verifier integration candidate

This adapter runs the planner under the real `ple_runtime.TaskRun` lifecycle and
passes the generated plan to the candidate verifier's `check_plan`. The
structural check must pass before execution. The host supplies execution and
per-criterion verification callbacks. A structural pass does not establish that
the executed result is correct.

## Source snapshots

The local run used these Git commits:

- Planner baseline: `dbdb96adc5adc5d3632116eccc39a1de1a214066`
- Runtime, `feature/rafi-runtime`: `b6eb1f13686d0bec07cf64d9fbdaf7354745873f`
- Candidate verifier, Engineer2 `develop`: `6910ff4ffefafdb549475351ef3852e3f54b043a`

The verifier is a candidate. Component owners still need to confirm the
runtime and verifier versions and agree on IDs, criteria, and evidence.

## Run locally

Use Python 3.12 or newer with `pydantic>=2.7` and `sympy` installed. From the
planner root, point the arguments to the runtime's `rafi/src` and the
verifier's `verification` directories.

```powershell
python integration/run_local.py --runtime-src ../runtime/rafi/src --verifier-root ../verifier/verification
python integration/run_local.py --runtime-src ../runtime/rafi/src --verifier-root ../verifier/verification --test
```

The example uses synthetic arithmetic. Tests cover successful execution,
failed criteria blocking dependent tasks, structural rejection, cancellation,
and deadlines. Cancellation and deadline checks are cooperative between
callbacks; a callback must return before the runtime can observe them.

To run the manually translated public Blocks workflows through the same runtime
and candidate plan checker, use

```powershell
python integration/run_blocks.py --runtime-src ../runtime/rafi/src --verifier-root ../verifier/verification --output reports/blocks_component_integration.json
```

The local Blocks simulator executes each action. A separate transition
calculation checks its observed state change, and the final goal is checked.
Results are recorded in `reports/blocks_component_integration.json`. These are
component runs on a local simulator, not a live host deployment.

Run the two translated Logistics cases through the same components with

```powershell
python integration/run_logistics.py --runtime-src ../runtime/rafi/src --verifier-root ../verifier/verification --output reports/logistics_component_integration.json
```

The Logistics workflow independently checks observed effects for each action.
Both workflows include a corrupted-effect regression case. The test command
above discovers these checks as well.

## Integration handover

The adapter is a local candidate and does not change the runtime or verifier
repositories. The host must supply domain execution and criterion evidence.
Confirm the contract with the component owners, then run a representative
workflow with the approved components and measure end-to-end latency. The local
example does not establish production readiness.

The proposed decisions and evidence are listed in [contract review](CONTRACT_REVIEW.md).
