# Official protocol audit (runtime owner: Rafi)

Source audited: `google-research/ple` at commit `40357c967e22` (2026-12-21), read-only:
`kit/protocol.py` (evaluator-side limits and frame validation), `sample_submissions/taskbridge.py`
(reference harness-side implementation), `sample_submissions/README.md`.
Anything not listed here has **not** been verified. Re-check against the live repo before relying on it.

## 1. What the official harness is

- A **WebSocket server** that the evaluator connects to. Default port `8765` (`$PORT` overrides).
  `kit/protocol.py` defines a startup window `START_SEC = 120` s; the server must be listening well inside it.
- First frame from the evaluator must be a `task` message with a string `instruction`
  (plus optional `workdir`, `limits`, `mcp_servers`). Anything else gets an `error` frame.
- The harness asks the evaluator to act **inside the task container**:
  `exec`, `read_file`, `write_file`, `http` (the only request types).
  Results come back by request `id`. `log` and `usage` are one-way notes.
- The harness ends a task with exactly one of `done` (with `final_message`) or `error`.

## 2. Limits that the evaluator enforces (from `kit/protocol.py`)

| Limit | Value |
|---|---|
| Frame size (either direction) | 16 MiB |
| Malformed frames per task | 20 |
| Requests in flight | 8 |
| Cancel grace (evaluator closes socket after cancel) | 10 s |
| `exec` timeout default / max | 120 s / 600 s |
| `exec` output returned | 100,000 bytes |
| `read_file` | up to 10 MB per read |
| `write_file` | up to 10,000,000 bytes per write |
| `log` text | 20,000 chars |

## 3. What `taskbridge.py` already guarantees (so we do not rebuild it)

- One `Session` per task; `exec`, `read_file`, `write_file`, `http`, `log`, `usage`, `time_left()`.
- `done` or `error` is always sent: a returned answer, else `session.final_message`,
  else `(stopped: time is up)` on cancel; `error` only if the handler crashed with no summary.
- On cancel the handler gets 2 s to return, is then cancelled, and gets up to 6 s more (inside the 10 s grace).
- Server binds `0.0.0.0`, `ping_interval=None`, `max_size = 16 MiB`.
- Deadline comes from `limits.agent_timeout_sec`.

## 4. Gaps in the current `rafi/` code (PR #11)

| Need | Current code | Plan |
|---|---|---|
| Entry files at a repo root: `submission.yaml`, `serve.py`, `taskbridge.py`, `requirements.txt` | absent | next PR: entry based on the official `minimal` sample |
| Tools run in the **task container** via protocol requests | `ToolRunner` runs files/commands in the serve container | protocol-backed adapters over `Session`; keep local runner only for tests/dev |
| Cancel must finish inside the 10 s grace | cooperative: waits for the running tool (up to 30 s default) | asyncio-based lifecycle on top of `taskbridge` |
| Status vocabulary in Yousuf's phase-4 doc (`passed/failed/unknown/timeout/cancelled`, execution separate from verification) | `done/failed/timed_out/cancelled` | adopt after owner approval |
| `contract` / `contract_version`, attempts, idempotency keys, plan revision | absent | add records once contract v0.1 is approved |
| Partial output on timeout | discarded | return partial output with the timeout error |

## 5. Needed from other people / accounts (cannot be done from code alone)

- Docker on the dev machine and the Hugging Face token/terms for the dev tasks (see the official quick start).
- A model proxy for local runs of `google-cloud/<id>` models (`docs/models.md`).
- Yousuf: the sandbox level for local command execution, and approval of contract names and statuses.
