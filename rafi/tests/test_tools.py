import time

import pytest

from ple_runtime.schemas import ErrorCode, ToolRequest
from ple_runtime.tools import ToolRunner


@pytest.fixture
def runner(tmp_path):
    (tmp_path / "hello.txt").write_text("hello world")
    (tmp_path / "sub").mkdir()
    return ToolRunner(tmp_path, allowed_commands={"echo", "sleep", "ls"}, default_timeout_s=5)


def req(name, **args):
    return ToolRequest(name=name, args=args)


def test_read_file_ok(runner):
    res = runner.run(req("read_file", path="hello.txt"))
    assert res.ok and res.output == "hello world"


def test_read_file_truncates(runner):
    res = runner.run(req("read_file", path="hello.txt", max_bytes=5))
    assert res.ok and res.output == "hello" and res.truncated


def test_missing_file_is_controlled(runner):
    res = runner.run(req("read_file", path="nope.txt"))
    assert not res.ok and res.error_code == ErrorCode.NOT_FOUND


def test_path_traversal_denied(runner):
    res = runner.run(req("read_file", path="../../etc/passwd"))
    assert res.error_code == ErrorCode.PATH_DENIED


def test_list_dir(runner):
    res = runner.run(req("list_dir"))
    assert res.ok and res.output.splitlines() == ["hello.txt", "sub/"]


def test_unknown_tool(runner):
    assert runner.run(req("format_disk")).error_code == ErrorCode.UNKNOWN_TOOL


def test_invalid_args(runner):
    assert runner.run(req("read_file", wrong=1)).error_code == ErrorCode.INVALID_ARGS
    assert runner.run(req("read_file", path="a", max_bytes=-5)).error_code == ErrorCode.INVALID_ARGS


@pytest.mark.parametrize("payload", [None, 5, {}, {"name": ""}, {"name": "x", "extra": 1}, "str"])
def test_malformed_payload_is_bad_request(runner, payload):
    assert runner.run_raw(payload).error_code == ErrorCode.BAD_REQUEST


def test_command_ok(runner):
    res = runner.run(req("run_command", argv=["echo", "hi"]))
    assert res.ok and res.output.strip() == "hi" and res.exit_code == 0


def test_command_not_allowlisted(runner):
    res = runner.run(req("run_command", argv=["rm", "-rf", "x"]))
    assert res.error_code == ErrorCode.COMMAND_DENIED


def test_command_with_path_denied(runner):
    res = runner.run(req("run_command", argv=["/bin/echo", "hi"]))
    assert res.error_code == ErrorCode.COMMAND_DENIED


def test_command_nonzero_exit_is_controlled(runner):
    res = runner.run(req("run_command", argv=["ls", "does-not-exist"]))
    assert not res.ok and res.exit_code not in (0, None)


def test_command_timeout_kills_process(runner):
    start = time.monotonic()
    res = runner.run(req("run_command", argv=["sleep", "10"], timeout_s=0.5))
    assert res.error_code == ErrorCode.TIMEOUT
    assert time.monotonic() - start < 4


def test_timeout_cap_from_task_deadline(runner):
    res = runner.run(req("run_command", argv=["sleep", "10"]), timeout_cap_s=0.3)
    assert res.error_code == ErrorCode.TIMEOUT


def test_output_is_truncated(tmp_path):
    r = ToolRunner(tmp_path, allowed_commands={"echo"}, max_output_bytes=100)
    res = r.run(req("run_command", argv=["echo", "x" * 1000]))
    assert res.truncated and len(res.output) == 100


def test_child_does_not_inherit_secrets(tmp_path, monkeypatch):
    monkeypatch.setenv("API_KEY", "supersecret")
    r = ToolRunner(tmp_path, allowed_commands={"python3"})
    res = r.run(
        req("run_command", argv=["python3", "-c", "import os;print(os.environ.get('API_KEY'))"])
    )
    assert res.output.strip() == "None"


def test_commands_disabled_by_default(tmp_path):
    result = ToolRunner(tmp_path).run(req("run_command", argv=["echo", "hello"]))
    assert result.error_code == ErrorCode.COMMAND_DENIED


def test_invalid_limits_rejected(tmp_path):
    with pytest.raises(ValueError):
        ToolRunner(tmp_path, max_output_bytes=0)
