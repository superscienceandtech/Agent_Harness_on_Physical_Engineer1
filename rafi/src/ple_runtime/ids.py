"""Run and task identifiers. Every log line and result carries both."""

from __future__ import annotations

import uuid
from dataclasses import dataclass


def new_run_id() -> str:
    """Unique, immutable ID for one execution of the harness."""
    return f"run-{uuid.uuid4().hex[:12]}"


@dataclass(frozen=True)
class RunContext:
    run_id: str
    task_id: str

    @classmethod
    def create(cls, task_id: str) -> RunContext:
        return cls(run_id=new_run_id(), task_id=task_id)
