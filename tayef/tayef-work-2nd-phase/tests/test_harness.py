"""Offline tests for tayef-work/harness: a scripted fake model and a fake task
container (a temp folder driven by real bash). No API key, Docker or network.

Run from tayef-work/:
  uv run --with openai==3.26.1 --with websockets==15.0.1 --with pytest pytest -q tests
"""

import asyncio
import importlib
import json
import pathlib
import subprocess
import sys

import pytest

HARNESS = pathlib.Path(__file__).resolve().parents[1] / "harness"
sys.path.insert(0, str(HARNESS))


def load(monkeypatch, **env):
  """Imports harness.py fresh with the given switches (they are read at import)."""
  monkeypatch.setenv("MODEL_NAME", "gemini-3.8-flash")
  monkeypatch.setenv("OPENAI_API_KEY", "test")
  for k in ("INVENTORY", "ENG_PROMPT", "MCP", "VERIFY", "MAX_STEPS", "VERIFY_ROUNDS"):
    monkeypatch.delenv(k, raising=False)
  for k, v in env.items():
    monkeypatch.setenv(k, v)
  import harness  # pylint: disable=import-outside-toplevel
  return importlib.reload(harness)


class FakeSession:
  """Stands in for taskbridge.Session; commands run in a temp folder."""

  def __init__(self, workdir, instruction, mcp_servers=None):
    self.workdir = str(workdir)
    self.instruction = instruction
    self.mcp_servers = mcp_servers or []
    self.final_message = ""
    self.logs, self.usages = [], []

  def time_left(self):
    return 3600.0

  async def exec(self, command, timeout_sec=120):
    p = subprocess.run(["bash", "-c", command], cwd=self.workdir, capture_output=True,
                       text=True, timeout=timeout_sec)
    return {"exit_code": p.returncode, "output": p.stdout + p.stderr,
            "truncated": False, "timed_out": False}

  async def read_file(self, path):
    return pathlib.Path(path).read_bytes()

  async def write_file(self, path, data, append=False):
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data)
    return len(data)

  async def log(self, text):
    self.logs.append(text)

  async def usage(self, model, inp, out, cache=0):
    self.usages.append((model, inp, out, cache))


def reply(content=None, calls=(), finish="stop"):
  """Builds a ChatCompletion like the endpoint returns."""
  from openai.types.chat import ChatCompletion  # pylint: disable=import-outside-toplevel
  msg = {"role": "assistant", "content": content}
  if calls:
    msg["tool_calls"] = [
        {"id": f"c{i}", "type": "function",
         "function": {"name": n, "arguments": json.dumps(a)}}
        for i, (n, a) in enumerate(calls)
    ]
    finish = "tool_calls"
  return ChatCompletion.model_validate({
      "id": "x", "object": "chat.completion", "created": 0, "model": "m",
      "choices": [{"index": 0, "message": msg, "finish_reason": finish}],
      "usage": {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110,
                "prompt_tokens_details": {"cached_tokens": 40}},
  })


class FakeModel:
  """Returns scripted replies and records every request."""

  def __init__(self, replies):
    self.replies, self.requests = list(replies), []
    self.chat = self
    self.completions = self

  async def create(self, **kw):
    self.requests.append(json.loads(json.dumps(kw, default=str)))
    return self.replies.pop(0)


def run(h, session, replies):
  model = FakeModel(replies)
  h.client = model
  out = asyncio.run(h.solve(session))
  return out, model


def test_baseline_writes_and_finishes(monkeypatch, tmp_path):
  h = load(monkeypatch)
  target = tmp_path / "output" / "memo.md"
  s = FakeSession(tmp_path, f"Write {target}.")
  out, model = run(h, s, [
      reply(calls=[("write_file", {"path": str(target), "content": "ok"})]),
      reply("Done: memo at output/memo.md"),
  ])
  assert out == "Done: memo at output/memo.md"
  assert target.read_text() == "ok"
  assert s.usages == [("gemini-3.8-flash", 100, 10, 40)] * 2
  sys_prompt = model.requests[0]["messages"][0]["content"]
  assert "licensed engineer" not in sys_prompt  # E2 is off in the baseline
  assert [t["function"]["name"] for t in model.requests[0]["tools"]] == [
      "bash", "read_file", "write_file"]


def test_eng_prompt_and_inventory(monkeypatch, tmp_path):
  h = load(monkeypatch, ENG_PROMPT="1", INVENTORY="1")
  (tmp_path / "drawings").mkdir()
  (tmp_path / "drawings" / "S-101.pdf").write_text("x" * 7)
  s = FakeSession(tmp_path, "Check the beam.")
  _, model = run(h, s, [reply("done")])
  msgs = model.requests[0]["messages"]
  assert "licensed engineer" in msgs[0]["content"]
  assert "./drawings/S-101.pdf" in msgs[1]["content"]
  assert "7\t./drawings/S-101.pdf" in msgs[1]["content"]
  assert "TOTAL" in msgs[1]["content"]


def test_verify_flags_missing_output_then_accepts(monkeypatch, tmp_path):
  h = load(monkeypatch, VERIFY="1")
  target = tmp_path / "output" / "calc.xlsx"
  s = FakeSession(tmp_path, f"Save the calculation to {target}.")
  out, model = run(h, s, [
      reply("I think I am done."),  # claims done without writing
      reply(calls=[("write_file", {"path": str(target), "content": "data"})]),
      reply("Final: calc.xlsx written."),
  ])
  review = model.requests[1]["messages"][-1]["content"]
  assert "independent checker" in review and str(target) in review
  assert out == "Final: calc.xlsx written."
  assert len(model.requests) == 3  # bounded: one review round only


def test_max_steps_forces_wrap_up(monkeypatch, tmp_path):
  h = load(monkeypatch, MAX_STEPS="2")
  s = FakeSession(tmp_path, "Explore.")
  out, model = run(h, s, [
      reply(calls=[("bash", {"command": "echo a"}), ("bash", {"command": "echo b"})]),
      reply("Summary after budget."),
  ])
  assert model.requests[0]["tool_choice"] == "auto"
  assert model.requests[1]["tool_choice"] == "none"
  assert "tool-call budget" in model.requests[1]["messages"][-1]["content"]
  assert out == "Summary after budget."


def test_bad_tool_arguments_are_reported_not_fatal(monkeypatch, tmp_path):
  h = load(monkeypatch)
  s = FakeSession(tmp_path, "x")
  bad = reply(calls=[("bash", {})])
  bad.choices[0].message.tool_calls[0].function.arguments = "{not json"
  out, model = run(h, s, [bad, reply("ok")])
  tool_msg = model.requests[1]["messages"][-1]
  assert tool_msg["role"] == "tool" and "not a JSON object" in tool_msg["content"]
  assert out == "ok"


def test_output_paths(monkeypatch):
  h = load(monkeypatch)
  text = ("Read /app/files/proj/input/spec.txt and write /app/files/proj/output/"
          "solution.py, plus /filesystem/x/output/submission.zip. Use /usr/bin.")
  got = h.output_paths(text)
  assert "/app/files/proj/output/solution.py" in got
  assert "/filesystem/x/output/submission.zip" in got
  assert "/usr/bin" not in got


def test_mcp_find_and_call(monkeypatch, tmp_path):
  h = load(monkeypatch, MCP="1")

  class FakeMcp:
    def __init__(self, session, url, client="x"):
      self.url = url

    async def initialize(self):
      return {}

    async def list_tools(self):
      return [{"name": "read_sheet", "description": "Read a spreadsheet range",
               "inputSchema": {"type": "object", "properties": {"range": {"type": "string"}}}}]

    async def call_tool(self, name, args):
      return {"content": [{"type": "text", "text": f"{name}:{args['range']}=42"}]}

  monkeypatch.setattr(h.taskbridge, "MCPClient", FakeMcp)
  s = FakeSession(tmp_path, "Use the sheet.", mcp_servers=[{"name": "apps", "url": "http://m/mcp/"}])
  out, model = run(h, s, [
      reply(calls=[("mcp_find", {"query": "spreadsheet"})]),
      reply(calls=[("mcp_call", {"name": "apps__read_sheet", "arguments": {"range": "A1"}})]),
      reply("value is 42"),
  ])
  assert "apps: read_sheet" in model.requests[0]["messages"][0]["content"]
  assert "mcp_call" in [t["function"]["name"] for t in model.requests[0]["tools"]]
  assert "apps__read_sheet" in model.requests[1]["messages"][-1]["content"]
  assert model.requests[2]["messages"][-1]["content"].startswith("read_sheet:A1=42")
  assert out == "value is 42"
