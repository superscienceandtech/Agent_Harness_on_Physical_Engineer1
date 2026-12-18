# Benchmark Metadata Contract

**Version:** Proposal v0.1, 2026-12-19
**Status:** Proposed; Tayef and Abid to review. Not an implementation schema. No official evaluator specification was available in the reviewed `develop` base.

## Existing formats inspected

Tayef's collector consumes evaluator-style `results.json` and writes a per-task `ledger.csv`. The ledger captures run ID/date, experiment, harness version/commit, model/judge labels, task ID, discipline/grading, score/measured/status/kind, runtime, token counts, optional cost, and notes. Failure labels live in a separate CSV.

This is valuable analytical data, but the inspected format lacks a formal schema/version, immutable run manifest, evaluator/task-set revision, full model/judge configuration, dependency/environment versions, artifact refs, tool metrics, and machine-readable data provenance. `run_id` is inferred from the directory name when absent. Price values are null in the checked-in config.

The demo script creates random fake task data, and the README/script describe it as synthetic. However, generated task rows set `measured: true` and the result JSON includes no `data_kind` marker. The report/figures can use a synthetic banner and the demo uses a separate workspace, but the raw record itself is unsafe. `measured` must not be used as the sole indicator of real-world provenance.

## Proposed record model

Separate an immutable run manifest from per-task outcomes. Required fields are logical; names and serialization are subject to review.

### Run manifest

| Field | Purpose |
|---|---|
| `schema_version` | Version of this metadata contract. |
| `data_kind` | Required enum: `measured`, `synthetic`, `replay`, or `unknown`. Prevents synthetic data from masquerading as measured. |
| `run_id`, `experiment_id`, `run_started_at`, `run_finished_at` | Stable run identity and time range. |
| `harness` | Git commit, dirty flag, release/version, dependency lock or environment fingerprint. |
| `task_set` | Name/revision/checksum, allowed split, expected task IDs/count. |
| `evaluator` | Name, version/commit, scoring config, judge identity/version/config where applicable. |
| `model` | Provider, model ID/version, endpoint/deployment where permitted, decoding/config hash, prompt/template revision. |
| `execution_policy` | Time, token, tool, retry, and cost limits; relevant permission/config fingerprint. |
| `environment` | OS/runtime and relevant dependency versions; avoid sensitive host details. |
| `provenance` | Source run path or URI, collection command/version, raw result checksum, operator/automation identity. |
| `notes` | Human-readable context and deviations. |

### Per-task outcome

Required logical fields: `run_id`, `task_id`, discipline/grading when authoritative, `score` and scale, `measured`/measurement status, task status/kind, start/end or duration, model/tool usage, cost and price-source revision when calculable, artifact/evidence refs/checksums, failure labels and label provenance, and task-level raw-result checksum.

`measured` is retained for compatibility with evaluator semantics, but `data_kind` controls whether a record may enter measured-run summaries. Synthetic record: `data_kind=synthetic` and `measured=false` unless an official, explicitly defined meaning says otherwise; never infer actual measurement from a plausible score or `status=ok`.

### Failure annotation

Failure category, optional secondary category, root-cause note, labeler/reviewer, timestamp, taxonomy version, and whether the label is confirmed or provisional. `unknown` must remain distinct from `OK`/no failure.

## Validation rules

1. Reject records without `schema_version`, `data_kind`, run ID, task ID, harness revision, task-set identity, and evaluator identity/version.
2. Require task outcomes to reference a declared task set; unknown task IDs are retained with an explicit warning/status, not silently assigned an empty discipline.
3. A measured report query includes only `data_kind=measured` and explicitly measured task outcomes; all exclusions are counted and explained.
4. Cost remains null unless token accounting and price source/revision are available; record units and currency.
5. Preserve raw results append-only; corrections add a superseding annotation/revision rather than erasing original evidence.
6. Record collection and aggregation software revision so reports can be regenerated.
7. Keep synthetic artifacts in isolated workspaces and stamp output files, not only the CLI invocation.

## Migration proposal

Do not change Tayef's scripts in this architecture phase. Before integrating them, Tayef should add a versioned manifest and `data_kind` propagation; demo generation should set a synthetic marker and false measured status; collection should validate provenance and fail closed for absent `data_kind`. An adapter can export the current ledger while preserving existing columns. Exact schema and migration ownership require review.
