# Data Flow

**Status:** Proposed logical flow; runtime sequencing and transport remain unapproved.

## End-to-end flow

```mermaid
sequenceDiagram
  participant User
  participant Intake
  participant Discovery
  participant Planner
  participant Runtime
  participant Work as Model / Tool / Computation
  participant Verify
  participant Artifacts
  participant Store as State / Evidence
  User->>Intake: Goal, constraints, deliverables
  Intake->>Store: Create run and request provenance
  Intake->>Discovery: Normalized request and allowed scope
  Discovery->>Store: Input manifest and access outcomes
  Discovery->>Planner: Goal plus manifest references
  Planner->>Runtime: Versioned plan and criteria
  loop Eligible task steps
    Runtime->>Store: Record start, attempt, and budget state
    Runtime->>Work: Typed operation and scoped inputs
    Work-->>Runtime: Result, usage, artifacts, or structured error
    Runtime->>Verify: Output/evidence and declared criteria
    Verify-->>Runtime: Criterion results and findings
    Runtime->>Store: Record events, evidence, and state transition
  end
  Runtime->>Artifacts: Verified deliverable requirements and source outputs
  Artifacts-->>Runtime: Artifact manifest and validation outcome
  Runtime->>Verify: Final artifact manifest and acceptance criteria
  Verify-->>Runtime: Final verification outcome
  Runtime->>Store: Final report and provenance
  Runtime-->>User: Deliverables, status, and limitations
```

The sequence is a target design. It does not describe an implemented end-to-end flow in this repository.

## Proposed state transitions

```text
received → normalized → discovered → planned → running
running → verifying → completed
running/verifying → recovery_pending → running
any active state → blocked | failed | stopped
```

The exact state names and transition rules must be agreed with runtime and verifier owners. `completed` should require all required deliverables to exist and pass their declared checks. Unknown or unavailable verification should remain visible as unknown/unverified, not silently become pass.

## Provenance carried through the flow

For each run, preserve:

- Run, goal, task, and step identifiers plus schema versions.
- Source request and input manifest references, including source/path and access status.
- Plan revision and dependencies; planner version/configuration.
- Model/provider/configuration and usage metadata for model calls.
- Tool/computation name and version, bounded arguments or safe references, status, elapsed time, and side-effect manifest.
- Engineering assumptions, units, calculation inputs/results, and supporting evidence.
- Verifier identity/version, criteria, findings, and evidence references.
- Recovery decisions, retries, state fingerprints if used, and stop reasons.
- Output artifact paths/references, format checks, and final acceptance status.
- Harness revision, task-set/evaluator/judge versions, and benchmark configuration when applicable.

Sensitive values should be redacted or represented by controlled references. Logs should correlate events without copying credentials or unnecessarily duplicating restricted inputs.

## Failure and recovery path

An execution or verification failure produces a structured record that identifies the failing task, category, evidence, retryability, and current attempt/budget state. The recovery component may choose a bounded retry, a repair task, a replacement plan, or a terminal stop. It must retain the original failure and append the recovery outcome so evaluation can distinguish first-pass success from recovered success.

Rini's prototype offers bounded replanning and host-provided state fingerprints, but its handoff documentation describes a mock adapter, not the team's actual runtime. The shared state and fingerprint contract requires review.

## Benchmark flow

The evaluator's raw result should be preserved before aggregation. A collector then associates results with run metadata and task-set identity, records missing or unmeasured tasks explicitly, and generates summaries from the ledger. Reports should identify synthetic fixtures separately and must not mix them with measured runs. Tayef's scripts illustrate this workflow, but their expected evaluator path is not present in this branch.
