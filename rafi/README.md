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
| Unit tests + CI | 46 tests pass; CI runs ruff and pytest on PRs (`.github/workflows/rafi-ci.yml`) |
| Official protocol audit | done, read-only: see [docs/official-protocol-audit.md](docs/official-protocol-audit.md) |
| **WebSocket server / `serve.py` + `submission.yaml` entry** | **NOT DONE** (next PR, built on the official `taskbridge.py`) |
| Protocol-backed tool adapters (tools run in the task container) | not started |
| Contract alignment with the lead's phase-4 documents (statuses, attempts, idempotency) | not started; waiting for owner approval |
| Checkpoint / resume | not started |
| Clean-install + official kit check + smoke test | not started (needs Docker and a model proxy) |

The library pieces above do not depend on the official wire format. The current
`ToolRunner` runs files and commands in the serve container, but the official harness runs
tools in the task container through protocol requests, so the runner is a dev/test aid for now.
See the gap table in the audit document.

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
docs/runtime-contract.md          integration contract for the team lead
docs/official-protocol-audit.md   what the official protocol requires and the gaps in this code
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
- Cancellation is cooperative: `execute_requests` stops only between tools, so a cancel can
  wait for a running command (up to `default_timeout_s`, 30 s). The official evaluator closes
  the socket 10 s after a cancel, so the final lifecycle must be asyncio-based.
- A command that times out returns the timeout error without its partial output.

Hardening included: deadline/cancellation edge cases, absolute path rejection, command opt-in and bounded output capture.
