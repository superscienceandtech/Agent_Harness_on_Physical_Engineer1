"""Structured JSON logs with run_id/task_id on every line and secret redaction."""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import UTC, datetime
from typing import Any

from ple_runtime.ids import RunContext

_SENSITIVE_KEY = re.compile(r"(?i)(api[_-]?key|token|secret|password|authorization)")
_SECRET_IN_TEXT = re.compile(r"(?i)(api[_-]?key|token|secret|password)(\s*[=:]\s*)([^\s,;\"']+)")
_KEY_PREFIXED = re.compile(r"\b(sk-[A-Za-z0-9_-]{8,}|ghp_[A-Za-z0-9]{20,})\b")


def redact(text: str) -> str:
    text = _SECRET_IN_TEXT.sub(r"\1\2[REDACTED]", text)
    return _KEY_PREFIXED.sub("[REDACTED]", text)


def _scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            k: "[REDACTED]" if _SENSITIVE_KEY.search(str(k)) else _scrub(v)
            for k, v in value.items()
        }
    if isinstance(value, list | tuple):
        return [_scrub(v) for v in value]
    if isinstance(value, str):
        return redact(value)
    return value


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
            **getattr(record, "ctx", {}),
        }
        return json.dumps(_scrub(payload), default=str)


def get_logger(name: str = "ple_runtime", stream: Any = None) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(stream or sys.stderr)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def log_event(
    logger: logging.Logger,
    event: str,
    ctx: RunContext | None = None,
    level: int = logging.INFO,
    **fields: Any,
) -> None:
    data: dict[str, Any] = dict(fields)
    if ctx is not None:
        data["run_id"] = ctx.run_id
        data["task_id"] = ctx.task_id
    logger.log(level, event, extra={"ctx": data})
