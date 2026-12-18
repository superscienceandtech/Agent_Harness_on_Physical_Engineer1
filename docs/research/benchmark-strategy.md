# Benchmark and Experimental Strategy

**Status:** Proposed protocol. No end-to-end competition benchmark results are claimed in this document.

## Evidence status

The audited `develop` base contains no evaluator or harness code. Tayef's separate branch provides a collector/reporting toolkit and synthetic demo generation. The demo script and README call the data synthetic, but generated task result objects set `measured: true` and have no machine-readable synthetic marker; therefore the raw records are not safely self-identifying and must not be treated as measured. Rini's separate branch provides small planner-focused public-case and scaling reports, with stated limits; those are not end-to-end harness measurements. All values in synthetic demo files are fake and must remain excluded from competition claims.

Before using any official task or score, verify the organizer's current requirements, public development task set, scoring code, and restrictions. Record source locations, revision/date, and checksums where practical. The toolkit's references to an external `ple/eval` path and an organizer pricing post are leads, not independently verified requirements.

## Evaluation questions

1. Does the full system complete public development tasks and produce valid required deliverables?
2. Which components improve task correctness, and what resource cost or failure modes do they add?
3. Do improvements persist across engineering disciplines and model choices?
4. Can independent reruns reproduce the reported outcomes within observed variation?

## Experimental design

- **Freeze a baseline:** tag the harness commit, dependencies, configuration, model/provider settings, judge/evaluator version, and task-set revision.
- **Use the public development set:** evaluate all verified public tasks where allowed. Preserve each task-level result, including missing, timed-out, or unmeasured cases. Never infer hidden-set performance as a measured result.
- **Change one factor per ablation:** retrieval, planning policy, verifier, recovery, computation/tooling, or model configuration should be isolated where practical. Document interactions as separate factorial or follow-up experiments.
- **Pair comparisons:** compare candidate and baseline on the same task IDs, scoring procedure, model/judge configuration, and execution limits. Report paired task deltas as well as aggregate values.
- **Repeat stochastic conditions:** choose repeat counts based on available compute and observed variance; report the count and per-run spread. Do not treat one run as stable evidence.
- **Cross-model generalization:** repeat the same fixed experiment/task subset across eligible models, keeping all other settings stable and documenting unavailable model features.
- **Avoid leakage:** separate public development tuning from hidden/test evaluation; do not use hidden labels or restricted inputs to tune prompts or policies.

## Baselines and comparisons

At minimum, establish:

1. **Harness baseline:** simplest compliant system with fixed model, tools, prompts, budgets, and verifier configuration.
2. **Component ablations:** baseline plus exactly one proposed capability at a time.
3. **Model baseline:** same harness configuration across selected eligible models.
4. **Recovery comparison:** first-pass results and final results after recovery, with additional cost and recovered cases shown separately.
5. **Deterministic component baseline:** for planner/computation components, compare against a simple reference implementation or trusted expected outputs; state whether the comparison is independent.

Do not compare scores generated with different graders, task sets, or materially different budgets as if they were controlled ablations.

## Metrics

Report task-level data and aggregate by run, model, experiment, and discipline when task metadata supports it.

- Correctness/score: official score and grading mode; measured versus unmeasured status; completion rate; required-artifact validity.
- Verification: criterion pass/fail/unknown counts, false acceptance/rejection where labeled reference data exists, and verifier disagreement.
- Reliability: completed, blocked, failed, timeout, invalid output, and recovery outcomes.
- Efficiency: wall-clock time, model/tool calls, input/cached/output tokens, and cost only when authoritative prices and accounting rules are verified.
- Recovery: first-pass score, final score, attempts, recovered task count, and added resources.
- Generalization: score and failure distribution by discipline and model; task-level paired differences.
- Statistical uncertainty: per-run variation and, where appropriate, confidence intervals or paired bootstrap intervals. State the sampling unit and method.

Do not convert discipline-weighted development scores into a claimed hidden-test score. If a weighted estimate is useful for planning, label it as an estimate and publish the weights and calculation.

## Failure taxonomy and analysis

Tayef's taxonomy on the feature branch provides candidate categories: missed input, misread document, unit error, formula/arithmetic, wrong code clause, CAD/IFC geometry, missing deliverable, early stop, tool/protocol error, timeout/budget, weak reasoning/quality, and no-real-failure/judge-noise. Treat these codes as a draft taxonomy until the team agrees on definitions and labeling rules.

For every below-perfect task, preserve the raw score/status and label a primary failure category only after reviewing evidence. Allow a secondary category and root-cause note where helpful. Keep `unknown/unlabeled` distinct from `OK`; track judge variance separately rather than assuming it. Report counts with denominators and avoid interpreting small category counts as stable rates.

## Reproducibility and provenance

Each experiment record should include:

- Experiment ID, hypothesis, owner, date, and one-sentence change description.
- Harness commit and dirty-state indicator; dependency lock/version and runtime environment.
- Public task-set version/commit/checksum and evaluator/grader revision.
- Model/provider/version, prompt/config revision, judge identity/config, and all relevant decoding parameters.
- Tool/computation versions, permissions, time/token/cost limits, retry policy, and relevant environment settings.
- Raw task-level result JSON, artifact references/checksums, logs/traces with sensitive values redacted, and failure labels with provenance.
- Analysis script revision, exact command, report/figure outputs, and random seeds for synthetic or randomized tests.

Preserve raw runs as append-only evidence. If a run is invalid or superseded, add a status/note and retain it rather than silently deleting it. Regeneration should be deterministic from stored records where possible.

## Synthetic versus measured data

- Synthetic fixtures may validate collectors, schemas, plotting, and report generation.
- Every synthetic record and output must carry a machine-readable provenance label such as `data_kind: synthetic`, display `SYNTHETIC` in generated artifacts, and remain isolated from measured data paths. Tayef's current demo records do not yet satisfy the machine-readable-label requirement.
- A synthetic run must never be used in score, cost, timing, failure-rate, or model-ranking claims.
- Measured results require actual evaluator output with traceable run metadata. Missing metadata should be reported as a limitation, not filled by guesswork.

## Analysis and reporting

For each experiment, publish the protocol, task count, task-level outcomes, aggregate metric, variability, resource usage, failure breakdown, exclusions, and limitations. Include exact denominators and distinguish official evaluator scores from internal checks or estimates. Report negative and null results. Do not select only successful tasks or runs without a predeclared, justified exclusion rule.

## Planned experiment sequence

1. Verify official development tasks, grader, requirements, allowed models/tools, and pricing rules.
2. Integrate a minimal end-to-end baseline and capture provenance for every task.
3. Validate the collector using synthetic fixtures, then collect measured baseline runs.
4. Label baseline failures using an agreed taxonomy and review inter-rater consistency on a sample.
5. Run controlled component ablations with paired tasks and repeats as resources allow.
6. Test selected configurations across models and disciplines.
7. Freeze the final configuration and rerun it under recorded conditions before writing claims.

These are planned experiments, not evidence that the steps have been completed.
