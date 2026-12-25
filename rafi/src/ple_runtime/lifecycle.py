"""Task lifecycle: explicit states, overall deadline, cancellation.

pending -> running -> done | failed | timed_out | cancelled
Terminal states never change. Individual tool errors are controlled outcomes returned
to the caller; they do not by themselves fail the task.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterable

from ple_runtime.ids import RunContext
from ple_runtime.logging_utils import get_logger, log_event
from ple_runtime.schemas import TERMINAL_STATES, TaskState, ToolRequest, ToolResult
from ple_runtime.tools import ToolRunner

_ALLOWED: dict[TaskState, frozenset[TaskState]] = {
    TaskState.PENDING: frozenset({TaskState.RUNNING, TaskState.CANCELLED}),
    TaskState.RUNNING: frozenset(
        {TaskState.DONE, TaskState.FAILED, TaskState.TIMED_OUT, TaskState.CANCELLED}
    ),
}


class InvalidTransition(Exception):
    pass


class TaskCancelled(Exception):
    pass


class DeadlineExceeded(Exception):
    pass


class TaskRun:
    def __init__(self, ctx: RunContext, deadline_s: float) -> None:
        self.ctx = ctx
        if deadline_s <= 0:
            raise ValueError("deadline_s must be positive")
        self.deadline_s = deadline_s
        self.state = TaskState.PENDING
        self.error: str | None = None
        self.history: list[tuple[TaskState, float]] = [(self.state, time.time())]
        self._deadline_at: float | None = None
        self._cancel = threading.Event()
        self._log = get_logger()

    def _transition(self, new: TaskState) -> None:
        if new not in _ALLOWED.get(self.state, frozenset()):
            raise InvalidTransition(f"{self.state} -> {new}")
        self.state = new
        self.history.append((new, time.time()))
        log_event(self._log, "task_state", self.ctx, state=str(new))

    def start(self) -> None:
        self._transition(TaskState.RUNNING)
        self._deadline_at = time.monotonic() + self.deadline_s

    def cancel(self) -> None:
        """Safe to call from another thread; the worker stops at its next check()."""
        self._cancel.set()

    def remaining(self) -> float:
        if self._deadline_at is None:
            return self.deadline_s
        return max(0.0, self._deadline_at - time.monotonic())

    def check(self) -> None:
        if self._cancel.is_set():
            raise TaskCancelled()
        if self.remaining() <= 0:
            raise DeadlineExceeded()

    def finish(self, state: TaskState, error: str | None = None) -> None:
        if state not in TERMINAL_STATES:
            raise InvalidTransition(f"{state} is not terminal")
        self.error = error
        self._transition(state)


def execute_requests(
    run: TaskRun, runner: ToolRunner, requests: Iterable[ToolRequest]
) -> list[ToolResult]:
    """Run tool requests in order under the task deadline. Always ends in a terminal state."""
    results: list[ToolResult] = []
    if run._cancel.is_set():
        run.finish(TaskState.CANCELLED)
        return results
    run.start()
    try:
        for request in requests:
            run.check()
            results.append(runner.run(request, run.ctx, timeout_cap_s=run.remaining()))
            run.check()
        run.check()
        run.finish(TaskState.DONE)
    except TaskCancelled:
        run.finish(TaskState.CANCELLED)
    except DeadlineExceeded:
        run.finish(TaskState.TIMED_OUT, "task deadline exceeded")
    except Exception as exc:  # unexpected bug: record and fail safely
        run.finish(TaskState.FAILED, f"{type(exc).__name__}: {exc}")
    return results
