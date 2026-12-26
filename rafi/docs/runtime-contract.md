# Runtime integration contract (draft v0.1)

Status: internal contract implemented and tested. **Wire protocol: TBD after the official
protocol audit.** Do not rely on message formats here until that section is filled in.

## 1. Execution lifecycle

```
pending -> running -> done | failed | timed_out | cancelled
```

- `TaskRun(ctx, deadline_s)` owns the state. `start()` begins the deadline clock.
- `execute_requests(run, runner, requests)` runs tool requests in order. Before each
  tool it checks cancellation and the deadline, and caps the tool timeout to the time left.
- Terminal states are final. A task always ends in one of them.
- A tool error is a normal outcome (returned in `ToolResult`), not a task failure.
  `failed` means an unexpected runtime bug.

## 2. IDs

- `run_id`: `run-<12 hex>`, created once per execution (`new_run_id()`).
- `task_id`: supplied by the evaluator/caller.
- Both appear on every log line (`run_id`, `task_id`) and on every state change.

## 3. Tool interface

`ToolRequest {name, args}` -> `ToolResult {ok, output, stderr, exit_code, error_code, error, truncated, duration_s}`

| Tool | Args | Notes |
|---|---|---|
| `read_file` | `path`, `max_bytes` | workspace only, truncated at limit |
| `list_dir` | `path` | workspace only |
| `run_command` | `argv[]`, `timeout_s?` | allowlist, no shell, clean env, kill on timeout |

Error codes: `bad_request`, `unknown_tool`, `invalid_args`, `path_denied`,
`command_denied`, `not_found`, `timeout`, `tool_error`.

## 4. Retry and recovery

- Per-tool timeout (default 30 s) and an overall task deadline.
- `retry()`: bounded exponential backoff, transient errors only, for idempotent calls.
- Cancellation: `TaskRun.cancel()` from any thread; worker stops before the next tool.
- Checkpoint/resume: **not implemented yet.**

## 5. Open items for the team lead

1. Official protocol audit result (message types, host/port, completion/error frames).
2. Sandbox level for `run_command` (allowlist only vs container).
3. Which tool names the official protocol requires (map or rename ours).

## Audit update: hardening patch

- Deadline and cancellation checked after each tool and before success.
- Pre-start cancellation goes directly to cancelled; deadlines must be positive.
- Absolute file paths are rejected explicitly.
- Commands are disabled by default. Explicit allowlists are for trusted local use only;
  command arguments can still escape the workspace. Do not enable them for untrusted agents
  without an independently enforced OS/container sandbox.
- Command output is drained concurrently with bounded retained buffers per stream.
- Retry is an explicit helper, not automatically applied to side-effecting tools.
- Cancellation remains cooperative between tool calls; checkpoint/resume is absent.
- File path resolution is not a hardened sandbox against concurrent filesystem mutation.
- Official transport, API, evaluator smoke test and sandbox policy remain unverified.
