# rafi/: Backend & Runtime (PLE)

Owner: Rafi. Branch: `feature/rafi-runtime`.

## Status (update this honestly before every push)

| Area | Status |
|---|---|
| Typed schemas (tool request/result, task states, error codes) | done |
| Run ID / task ID on every log line | done |
| Safe file tools (workspace boundary, size limits) | done |
| Command tool (disabled by default, explicit trusted allowlist, timeout, bounded capture) | implemented; not an OS sandbox |
| Task lifecycle (states, deadline, cancellation) | done |
| Retry helper (bounded backoff, transient only) | done |
| Structured JSON logs with secret redaction | done |
| Unit tests + CI | tests included; verify locally and in GitHub Actions |
| **Official protocol audit** | **NOT DONE** |
| **WebSocket server / `serve.py` + `harness.py` integration** | **NOT DONE** (needs protocol audit) |
| Checkpoint / resume | not started |
| Clean-install + official kit check + smoke test | not started |

The pieces above do not depend on the official wire format. Message formats, host/port
and completion/error frames must be copied from the checked-out official docs, not guessed.

## Setup (Mac/Linux)

```bash
cd rafi
uv python pin 3.12
uv sync
uv run ruff check .
uv run pytest -q
```

## Layout

```
src/ple_runtime/
  schemas.py        typed contracts (ToolRequest, ToolResult, TaskState, ErrorCode)
  ids.py            run_id / task_id
  paths.py          workspace boundary (traversal + symlink escape blocked)
  tools.py          ToolRunner: read_file, list_dir, run_command
  lifecycle.py      TaskRun + execute_requests (deadline, cancel, terminal states)
  retry.py          bounded exponential backoff
  logging_utils.py  JSON logs + redaction
tests/              unit + error-path tests
docs/runtime-contract.md   integration contract for the team lead
```

## Failure behaviour

Bad payload, unknown tool, bad args, denied path, missing file, denied command, tool
crash and timeout all return a `ToolResult` with an `error_code`. Nothing raises to the
caller. A task always ends in `done`, `failed`, `timed_out` or `cancelled`.

## Known limitations

- `run_command` uses an allowlist, `cwd=workspace`, no shell and a clean environment, but
  it is NOT an OS sandbox: an allowed program such as `python3` can still touch other
  paths. Real isolation (container or similar) is a decision for the team lead.
- No secrets or external endpoints are used or required.
- Wire protocol is not implemented yet (see Status).

Audit patch: deadline/cancellation edge cases, absolute path rejection, command opt-in and bounded output capture. Official integration remains pending.
