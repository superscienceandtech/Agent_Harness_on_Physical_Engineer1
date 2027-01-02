# Run checkpoint candidate

The proposed checkpoint in `src/run_checkpoint.py` wraps completed task
references with a run ID, plan revision and deterministic plan digest. The
existing v1 resume format remains available for local callers.

The host creates a checkpoint with `make_checkpoint`, stores it, and calls
`restore_checkpoint` with the current plan, run ID, revision and an evidence
verification callback. The callback must resolve the supplied references and
return a boolean decision for every declared criterion. Only verified IDs are
returned for `run_plan(resume_completed_task_ids=...)`. The checkpoint checks
dependency closure and rejects mismatched plans, missing evidence and duplicate
tasks. The digest detects changed plan content; it does not establish evidence
authenticity.

The host must also persist and restore the bounded replanner's counters and
state, and decide how to handle interrupted side effects. This envelope does not
implement durable storage or approve retries. The runtime and planner owners
must agree on revision numbering, storage, evidence resolution and recovery
before adopting the proposal.

`run_integrated` accepts the checkpoint, plan revision, evidence verifier and
restored `BoundedReplanner`. The host supplies a new `TaskRun` with the same
run ID for the continuation. The local example checks a failed second step,
restores the attempt counters, verifies the first step's evidence and runs
only the remaining step.

```powershell
python integration/run_local.py --runtime-src ../runtime/rafi/src --verifier-root ../verifier/verification --resume-demo
```

The example writes a single local JSON snapshot containing the checkpoint,
guard state, evidence and UTC deadline, then reads it back. The remaining
budget is calculated from that deadline. Evidence is checked again on load.
An in-flight task blocks restoration until the host reconciles its outcome.

`src/local_run_store.py` uses a temporary file and replacement for a
single-writer local snapshot. It does not coordinate concurrent writers,
resolve external side effects or guarantee recovery from every filesystem
failure. A deployed host must provide its own consistent evidence storage,
clock policy and reconciliation process. Owner acceptance remains pending.

Run the regression suite with `python -m unittest discover -s tests -v`.
