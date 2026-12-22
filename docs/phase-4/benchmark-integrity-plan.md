# Benchmark Integrity Plan

**Status:** Proposed data-integrity changes for Tayef's review. No toolkit source was modified.

## Inspected toolkit state

Source ref: PLE `origin/feature/tayef-model-research@219a16d`; PR #4 merged into PLE `main`, not `develop`.

1. The checked-in tree uses sibling timestamped roots for `scripts-*`, `config-*`, `data-*` and `demo-*`. The README's examples use `scripts/...`, `config/...` and `demo/...` from the `tayef` root. `common.py` derives `ROOT` from `scripts-*/scripts` and then expects `ROOT/config`, `ROOT/data` and `ROOT.parent/ple`; these do not match the timestamped sibling layout. `run_demo.sh` also invokes `scripts/collect.py` relative to its timestamped demo root. The committed command paths are therefore inconsistent and likely fail without manual relocation.
2. Demo generator records are random synthetic examples, but task records set `measured: true`; result JSON has no `data_kind`. Demo source/README text and some figure banners are human-readable labels only. The collector can therefore ingest raw fake records as apparently measured.
3. Ledger rows include run/date/experiment/harness version/commit/model/judge/task/discipline/grading/score/measured/status/kind/runtime/tokens/optional cost/notes. No formal schema version, task-set checksum, evaluator version, full model config/prompt revision, artifact checksum or run manifest is present.
4. `prices.yaml` values are null pending an authoritative organizer definition. Cost comparisons cannot be calculated reliably yet.
5. No test suite or test configuration was found in the toolkit branch. The synthetic demo is not a real benchmark result.

## Backward-compatible proposal

Do not change existing CSV column meanings silently. Tayef should review these changes before implementation:

1. Normalize the working layout to one stable toolkit root with expected `scripts/`, `config/`, `data/`, `demo/`, `reports/`, `figures/`; alternatively make paths explicit CLI options. Keep a migration note for existing timestamped directories.
2. Add a versioned run manifest (`run_manifest.json`) and add `data_kind` as an appended ledger column. Existing rows without the field load as `unknown` and are excluded from measured summaries.
3. Demo generator writes `data_kind: synthetic` and `measured: false`; output files and figures carry a visible synthetic stamp. Collector refuses to treat absent/unknown provenance as measured.
4. Preserve raw evaluator results and checksums. Record task-set revision/checksum, evaluator/judge revision, model/provider/config/prompt revision, harness commit/dirty flag, environment/dependency version, collection tool version/command, and execution policy.
5. Record cost only when token accounting and a verified price source/version are available. Keep unknown prices null and explain exclusion.
6. Validate task IDs against the task-set manifest, report unmeasured/missing tasks and denominator, and preserve raw rows append-only. Failure labels include taxonomy revision and label provenance.

## Proposed manifest outline

```json
{
  "schema_version": 1,
  "data_kind": "synthetic",
  "run_id": "demo-run-id",
  "experiment_id": "E0-baseline",
  "harness": {"commit": null, "dirty": null},
  "task_set": {"id": "synthetic-fixtures", "revision": "fixture-revision", "checksum": "..."},
  "evaluator": {"name": "synthetic-demo", "version": "..."},
  "model": {"provider": "fixture", "id": "fixture-model", "config_hash": "..."},
  "provenance": {"producer": "demo-generator", "source_checksum": "..."}
}
```

Example only, not an organizer schema or approved record format. Measured/replay/unknown records use their actual provenance and cannot copy synthetic fields.

## Acceptance tests proposed

- README commands resolve from the documented directory in a clean checkout.
- Collector rejects or quarantines missing/unknown `data_kind`; synthetic records never enter measured summaries.
- Existing CSV rows round-trip with missing `data_kind` treated as unknown.
- Duplicate collection is idempotent while preserving annotations.
- Unknown task ID, missing task, missing price source and changed raw checksum produce visible warnings/errors.
- Reports show data kind, denominators, exclusions and source versions.

These tests are not implemented or run. Owner approval and official evaluator access remain prerequisites.
