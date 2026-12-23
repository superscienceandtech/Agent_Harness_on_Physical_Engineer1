# tayef-harness: an ablation harness for PLE

A harness for [Physical-Engineering's Last Exam](https://github.com/google-research/ple)
built to measure which components help an engineering agent. With every switch
off it is the official `minimal` sample (one model, three tools, one loop). Each
switch adds one component, so every experiment changes exactly one thing.

| Switch (`env:` in `submission.yaml`) | Experiment | What it adds |
|---|---|---|
| none | E0-baseline | Official `minimal` loop: `bash`, `read_file`, `write_file` |
| `INVENTORY: "1"` | E1 | A listing of the task's files (path, size) in the first message |
| `ENG_PROMPT: "1"` | E2 | An engineer's checklist in the system prompt: inventory, units, code clauses, re-runnable calculations, complete deliverables |
| `MCP: "1"` | E3 | The task's MCP apps (documents, spreadsheets, CAD) through `mcp_find` and `mcp_call` |
| `VERIFY: "1"` | E4 | When the model says it is done: check that the output paths named in the task exist, then one review round (`VERIFY_ROUNDS`) |
| `MAX_STEPS: "<n>"` | budget sweep | After n tool calls the model must write its summary |
| `REASONING_EFFORT` | budget sweep | `low` / `medium` / `high` / `max` (default: the model's highest) |

The loop keeps `minimal`'s safeguards: retries with backoff on 429/5xx, trimming
old tool results when the context is full, nudges on empty or cut-off replies,
and a wrap-up four minutes before the task's time limit.

## Files

| File | Purpose |
|---|---|
| `serve.py` | Entry point: serves `harness.solve` on `$PORT` |
| `harness.py` | The agent loop and the switches |
| `taskbridge.py` | The official serve-protocol client (unchanged copy from the PLE samples) |
| `submission.yaml` | Model, build, start command and switches |
| `LICENSE` | Apache-2.0 |

## Run

From a clone of `google-research/ple`:

```bash
uv run python -m kit check ../tayef-harness              # build, smoke and MCP checks
uv run python eval/run.py ../tayef-harness --env-file local.env
```

Tests (no model, no Docker): see `tayef-work/tests/test_harness.py`.

`harness.py` is derived from the `minimal` sample of google-research/ple
(Copyright 2026 Google LLC, Apache-2.0).
