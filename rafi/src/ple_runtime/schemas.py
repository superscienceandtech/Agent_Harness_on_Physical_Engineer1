"""Typed contracts shared by the runtime. Wire-format messages are added after the
official protocol audit; these are the internal contracts."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class TaskState(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    CANCELLED = "cancelled"


TERMINAL_STATES = frozenset(
    {TaskState.DONE, TaskState.FAILED, TaskState.TIMED_OUT, TaskState.CANCELLED}
)


class ErrorCode(StrEnum):
    BAD_REQUEST = "bad_request"
    UNKNOWN_TOOL = "unknown_tool"
    INVALID_ARGS = "invalid_args"
    PATH_DENIED = "path_denied"
    COMMAND_DENIED = "command_denied"
    NOT_FOUND = "not_found"
    TIMEOUT = "timeout"
    TOOL_ERROR = "tool_error"


class ToolRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    args: dict[str, Any] = Field(default_factory=dict)


class ToolResult(BaseModel):
    ok: bool
    output: str = ""
    stderr: str = ""
    exit_code: int | None = None
    error_code: ErrorCode | None = None
    error: str | None = None
    truncated: bool = False
    duration_s: float = 0.0

    @classmethod
    def failure(cls, code: ErrorCode, message: str, duration_s: float = 0.0) -> ToolResult:
        return cls(ok=False, error_code=code, error=message, duration_s=duration_s)


class ReadFileArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    max_bytes: int = Field(default=1_000_000, gt=0)


class ListDirArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = "."


class RunCommandArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    argv: list[str] = Field(min_length=1)
    timeout_s: float | None = Field(default=None, gt=0)
