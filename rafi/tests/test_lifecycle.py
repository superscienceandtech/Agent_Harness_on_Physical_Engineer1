import threading
import time

import pytest

from ple_runtime import RunContext, TaskRun, TaskState, ToolRequest, ToolRunner, execute_requests
from ple_runtime.lifecycle import InvalidTransition


def make_run(deadline_s=10):
    return TaskRun(RunContext.create("task-1"), deadline_s)


def sleep_req(seconds):
    return ToolRequest(name="run_command", args={"argv": ["sleep", str(seconds)]})


def test_happy_path_reaches_done(tmp_path):
    runner = ToolRunner(tmp_path, allowed_commands={"echo"})
    run = make_run()
    reqs = [ToolRequest(name="run_command", args={"argv": ["echo", "a"]})] * 2
    results = execute_requests(run, runner, reqs)
    assert run.state == TaskState.DONE and all(r.ok for r in results)
    assert [s for s, _ in run.history] == [TaskState.PENDING, TaskState.RUNNING, TaskState.DONE]


def test_tool_error_does_not_fail_task(tmp_path):
    runner = ToolRunner(tmp_path)
    run = make_run()
    results = execute_requests(run, runner, [ToolRequest(name="nope")])
    assert run.state == TaskState.DONE and not results[0].ok


def test_deadline_gives_timed_out(tmp_path):
    runner = ToolRunner(tmp_path, allowed_commands={"sleep"})
    run = make_run(deadline_s=0.5)
    execute_requests(run, runner, [sleep_req(5), sleep_req(5)])
    assert run.state == TaskState.TIMED_OUT and run.error


def test_cancel_stops_before_next_tool(tmp_path):
    runner = ToolRunner(tmp_path, allowed_commands={"sleep"})
    run = make_run()
    threading.Timer(0.3, run.cancel).start()
    t0 = time.monotonic()
    results = execute_requests(run, runner, [sleep_req(1), sleep_req(1), sleep_req(1)])
    assert run.state == TaskState.CANCELLED
    assert len(results) < 3 and time.monotonic() - t0 < 2.5


def test_unexpected_exception_fails_safely(tmp_path):
    class Boom(ToolRunner):
        def run(self, *a, **k):
            raise RuntimeError("bug")

    run = make_run()
    execute_requests(run, Boom(tmp_path), [ToolRequest(name="list_dir")])
    assert run.state == TaskState.FAILED and "bug" in run.error


def test_terminal_state_is_final():
    run = make_run()
    run.start()
    run.finish(TaskState.DONE)
    with pytest.raises(InvalidTransition):
        run.finish(TaskState.FAILED)


def test_cannot_finish_with_non_terminal_state():
    run = make_run()
    run.start()
    with pytest.raises(InvalidTransition):
        run.finish(TaskState.RUNNING)


def test_cancel_before_start(tmp_path):
    run = make_run()
    run.cancel()
    assert execute_requests(run, ToolRunner(tmp_path), []) == []
    assert run.state == TaskState.CANCELLED


def test_invalid_deadline():
    with pytest.raises(ValueError):
        make_run(0)


def test_last_tool_deadline_is_checked(tmp_path):
    class Slow(ToolRunner):
        def run(self, *args, **kwargs):
            time.sleep(0.03)
            return super().run(*args, **kwargs)

    run = make_run(0.01)
    execute_requests(run, Slow(tmp_path), [ToolRequest(name="list_dir")])
    assert run.state == TaskState.TIMED_OUT
