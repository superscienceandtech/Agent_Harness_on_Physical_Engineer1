"""Typed, bounded, logged tool execution.

Every outcome, including bad input, denied paths, missing files, tool crashes and
timeouts, is returned as a ToolResult. Nothing here raises to the caller.
"""

from __future__ import annotations

import os
import signal
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from ple_runtime.ids import RunContext
from ple_runtime.logging_utils import get_logger, log_event
from ple_runtime.paths import PathDenied, safe_resolve
from ple_runtime.schemas import (
    ErrorCode,
    ListDirArgs,
    ReadFileArgs,
    RunCommandArgs,
    ToolRequest,
    ToolResult,
)

DEFAULT_ALLOWED_COMMANDS: frozenset[str] = frozenset()


class ToolRunner:
    def __init__(
        self,
        workspace: Path,
        *,
        allowed_commands: frozenset[str] | set[str] = DEFAULT_ALLOWED_COMMANDS,
        default_timeout_s: float = 30.0,
        max_output_bytes: int = 1_000_000,
    ) -> None:
        if default_timeout_s <= 0 or max_output_bytes <= 0:
            raise ValueError("timeout and output limit must be positive")
        self.workspace = Path(workspace).resolve()
        self.allowed_commands = frozenset(allowed_commands)
        self.default_timeout_s = default_timeout_s
        self.max_output_bytes = max_output_bytes
        self._log = get_logger()
        self._tools: dict[str, tuple[type[BaseModel], Callable[..., ToolResult]]] = {
            "read_file": (ReadFileArgs, self._read_file),
            "list_dir": (ListDirArgs, self._list_dir),
            "run_command": (RunCommandArgs, self._run_command),
        }

    # -- public API ---------------------------------------------------------

    def run_raw(
        self, payload: Any, ctx: RunContext | None = None, timeout_cap_s: float | None = None
    ) -> ToolResult:
        """Accept an untrusted payload (dict from the wire). Malformed -> BAD_REQUEST."""
        try:
            request = ToolRequest.model_validate(payload)
        except ValidationError as exc:
            return ToolResult.failure(ErrorCode.BAD_REQUEST, _short(exc))
        return self.run(request, ctx, timeout_cap_s)

    def run(
        self,
        request: ToolRequest,
        ctx: RunContext | None = None,
        timeout_cap_s: float | None = None,
    ) -> ToolResult:
        start = time.monotonic()
        result = self._dispatch(request, timeout_cap_s)
        result.duration_s = round(time.monotonic() - start, 4)
        log_event(
            self._log,
            "tool_call",
            ctx,
            tool=request.name,
            ok=result.ok,
            error_code=result.error_code,
            duration_s=result.duration_s,
            truncated=result.truncated,
        )
        return result

    # -- internals ----------------------------------------------------------

    def _dispatch(self, request: ToolRequest, timeout_cap_s: float | None) -> ToolResult:
        entry = self._tools.get(request.name)
        if entry is None:
            return ToolResult.failure(ErrorCode.UNKNOWN_TOOL, f"unknown tool: {request.name}")
        args_model, handler = entry
        try:
            args = args_model.model_validate(request.args)
        except ValidationError as exc:
            return ToolResult.failure(ErrorCode.INVALID_ARGS, _short(exc))
        try:
            return handler(args, timeout_cap_s)
        except PathDenied as exc:
            return ToolResult.failure(ErrorCode.PATH_DENIED, str(exc))
        except Exception as exc:  # last line of defence: a tool bug must not kill the run
            return ToolResult.failure(ErrorCode.TOOL_ERROR, f"{type(exc).__name__}: {exc}")

    def _read_file(self, args: ReadFileArgs, _cap: float | None) -> ToolResult:
        path = safe_resolve(self.workspace, args.path)
        if not path.is_file():
            return ToolResult.failure(ErrorCode.NOT_FOUND, f"not a file: {args.path}")
        limit = min(args.max_bytes, self.max_output_bytes)
        with path.open("rb") as fh:
            data = fh.read(limit + 1)
        truncated = len(data) > limit
        return ToolResult(
            ok=True, output=data[:limit].decode("utf-8", errors="replace"), truncated=truncated
        )

    def _list_dir(self, args: ListDirArgs, _cap: float | None) -> ToolResult:
        path = safe_resolve(self.workspace, args.path)
        if not path.is_dir():
            return ToolResult.failure(ErrorCode.NOT_FOUND, f"not a directory: {args.path}")
        names = sorted(p.name + ("/" if p.is_dir() else "") for p in path.iterdir())
        return ToolResult(ok=True, output="\n".join(names))

    def _run_command(self, args: RunCommandArgs, cap: float | None) -> ToolResult:
        program = args.argv[0]
        if "/" in program or program not in self.allowed_commands:
            return ToolResult.failure(ErrorCode.COMMAND_DENIED, f"command not allowed: {program}")
        timeout = min(t for t in (args.timeout_s, self.default_timeout_s, cap) if t is not None)
        if timeout <= 0:
            return ToolResult.failure(ErrorCode.TIMEOUT, "no time budget left")
        env = {"PATH": os.environ.get("PATH", ""), "LANG": "C.UTF-8"}  # no inherited secrets
        try:
            proc = subprocess.Popen(  # noqa: S603 - argv list, allowlisted, no shell
                args.argv,
                cwd=self.workspace,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True,
            )
        except FileNotFoundError:
            return ToolResult.failure(ErrorCode.NOT_FOUND, f"command not found: {program}")
        assert proc.stdout is not None and proc.stderr is not None
        out_buf, err_buf = bytearray(), bytearray()
        truncated = [False, False]

        def drain(pipe: Any, buf: bytearray, index: int) -> None:
            with pipe:
                while chunk := pipe.read(65536):
                    room = self.max_output_bytes - len(buf)
                    if len(chunk) > room:
                        truncated[index] = True
                    buf.extend(chunk[: max(0, room)])

        threads = [
            threading.Thread(target=drain, args=(proc.stdout, out_buf, 0), daemon=True),
            threading.Thread(target=drain, args=(proc.stderr, err_buf, 1), daemon=True),
        ]
        for thread in threads:
            thread.start()
        started = time.monotonic()
        try:
            proc.wait(timeout=timeout)
            for thread in threads:
                thread.join(timeout=max(0.0, timeout - (time.monotonic() - started)))
            if any(thread.is_alive() for thread in threads):
                raise subprocess.TimeoutExpired(args.argv, timeout)
        except subprocess.TimeoutExpired:
            _kill_group(proc)
            proc.wait()
            for thread in threads:
                thread.join(timeout=1)
            return ToolResult.failure(ErrorCode.TIMEOUT, f"timed out after {timeout:g}s")
        stdout = bytes(out_buf).decode("utf-8", errors="replace")
        stderr = bytes(err_buf).decode("utf-8", errors="replace")
        t1, t2 = truncated
        return ToolResult(
            ok=proc.returncode == 0,
            output=stdout,
            stderr=stderr,
            exit_code=proc.returncode,
            truncated=t1 or t2,
            error_code=None if proc.returncode == 0 else ErrorCode.TOOL_ERROR,
            error=None if proc.returncode == 0 else f"exit code {proc.returncode}",
        )

    def _cap(self, data: bytes) -> tuple[str, bool]:
        truncated = len(data) > self.max_output_bytes
        return data[: self.max_output_bytes].decode("utf-8", errors="replace"), truncated


def _kill_group(proc: subprocess.Popen[bytes]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _short(exc: ValidationError) -> str:
    first = exc.errors()[0]
    loc = ".".join(str(p) for p in first["loc"]) or "request"
    return f"{loc}: {first['msg']}"
