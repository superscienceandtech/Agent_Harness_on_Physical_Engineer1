import io
import json

import pytest

from ple_runtime.ids import RunContext
from ple_runtime.logging_utils import get_logger, log_event, redact
from ple_runtime.retry import TransientError, retry


def test_retries_then_succeeds():
    calls, sleeps = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise TransientError()
        return "ok"

    assert retry(flaky, attempts=3, base_delay_s=0.5, sleep=sleeps.append) == "ok"
    assert sleeps == [0.5, 1.0]


def test_gives_up_after_cap():
    calls = []

    def always():
        calls.append(1)
        raise TransientError()

    with pytest.raises(TransientError):
        retry(always, attempts=3, sleep=lambda _s: None)
    assert len(calls) == 3


def test_permanent_error_not_retried():
    calls = []

    def bad():
        calls.append(1)
        raise ValueError("permanent")

    with pytest.raises(ValueError):
        retry(bad, attempts=5, sleep=lambda _s: None)
    assert len(calls) == 1


def test_backoff_is_capped():
    sleeps = []

    def always():
        raise TransientError()

    with pytest.raises(TransientError):
        retry(always, attempts=6, base_delay_s=1, max_delay_s=3, sleep=sleeps.append)
    assert max(sleeps) == 3


def test_log_has_ids_and_no_secrets():
    buf = io.StringIO()
    logger = get_logger("test_logger_unique", stream=buf)
    ctx = RunContext(run_id="run-abc", task_id="task-9")
    log_event(logger, "call", ctx, api_key="sk-123456789012", note="token=abc123 done")
    line = json.loads(buf.getvalue())
    assert line["run_id"] == "run-abc" and line["task_id"] == "task-9"
    assert "sk-123456789012" not in buf.getvalue()
    assert "abc123" not in buf.getvalue()
    assert line["api_key"] == "[REDACTED]"


def test_redact_text():
    assert "hunter2" not in redact("password: hunter2")
    assert "ghp_" not in redact("use ghp_abcdefghijklmnopqrstuvwx here")
