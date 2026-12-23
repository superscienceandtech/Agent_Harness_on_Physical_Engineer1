# Copyright 2026 Google LLC (original `minimal` sample) and Towhidul Islam Tayef
# (ablation switches).
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Experiment harness: the official `minimal` loop plus ablation switches.

With every switch off this is the `minimal` sample (experiment E0-baseline).
Each switch adds one component, so each experiment changes one thing:

  INVENTORY=1     E1: list the task's files up front and put the list in the
                  first message (context / retrieval).
  ENG_PROMPT=1    E2: add an engineering checklist to the system prompt
                  (units, code clauses, sources, exact output paths).
  MCP=1           E3: connect the task's MCP servers (documents, spreadsheets,
                  CAD) and expose them through `mcp_find` and `mcp_call`.
  VERIFY=1        E4: when the model says it is done, check that the output
                  paths named in the task exist, then ask for one review pass
                  of the deliverables (bounded: VERIFY_ROUNDS, default 1).
  MAX_STEPS=<n>   Budget: after n tool calls the model must wrap up. Used for
                  the score-vs-budget curve (0 = no limit).
  REASONING_EFFORT=low|medium|high|max   Effort sweep (default: the model's
                  highest level, as in `minimal`).

All switches are read from `env:` in submission.yaml, so no code changes are
needed between experiments.
"""

import asyncio
import json
import os
import re

import openai
import taskbridge


def flag(name, default="0"):
  """Returns whether the environment variable `name` is switched on."""
  return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


MODEL = os.environ["MODEL_NAME"]
# The model's highest reasoning level: max for Claude, GLM, GPT-6 and
# DeepSeek-V4, high for the others (Gemini refuses max). REASONING_EFFORT
# overrides it.
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)

# --- ablation switches -------------------------------------------------------
INVENTORY = flag("INVENTORY")
ENG_PROMPT = flag("ENG_PROMPT")
USE_MCP = flag("MCP")
VERIFY = flag("VERIFY")
VERIFY_ROUNDS = int(os.environ.get("VERIFY_ROUNDS", "1"))
MAX_STEPS = int(os.environ.get("MAX_STEPS", "0"))  # 0: no tool-call budget
INVENTORY_LINES = 400  # files listed at most
MCP_CATALOG_CHARS = 6000  # tool names shown in the system prompt at most

WRAP_UP_SEC = 240  # ask for the summary this long before the time limit
WRAP_UP = {
    "role": "user",
    "content": "Time is almost up. Stop and reply with your summary.",
}
BUDGET_UP = {
    "role": "user",
    "content": (
        "You have used your tool-call budget. Do not call more tools: reply"
        " with your summary of each deliverable, where it is, and the key"
        " results."
    ),
}
RESULT_CHARS = 20_000  # a longer tool result loses its middle
# Seconds between retries once the SDK's own quick retries are exhausted.
RETRY_WAITS = (5, 15, 30, 60, 120)
# How endpoints word a 400 saying the conversation no longer fits the context
# window: Claude, OpenAI and vLLM, Gemini, xAI.
CONTEXT_FULL = re.compile(
    r"context.?(length|window)|prompt is too long|maximum prompt length"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
CUT_KEEP = 1000  # characters a tool result keeps once the context is full
# times in a row an empty or cut-off reply gets a "continue" before the run
# stops
MAX_NUDGES = 3
# lower it for a small context window
MAX_OUTPUT_TOKENS = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
# Claude caches a prompt prefix only when marked with cache_control.
CACHE_MARK = "claude" in MODEL.lower()

# The evaluator sets OPENAI_BASE_URL and OPENAI_API_KEY for every model.
client = openai.AsyncOpenAI(max_retries=5, timeout=1800)

SYSTEM = """You are an expert engineer working on a task in a Linux container with no internet access. Your tools \
act inside it, and bash starts in {workdir}. Read the task and the files it points to before you start. Compute with \
code, not by hand. Write each deliverable exactly where and in the format the task asks, then open it again to check \
it. When you are done, reply without calling a tool: a short summary of each deliverable, where it is, and the key \
results."""

ENG_CHECKLIST = """

Work the way a licensed engineer checks a package before stamping it:
1. Inventory first: list every input file (drawings, schedules, specs, spreadsheets, CAD/IFC, emails) and open each \
one the task depends on. Do not assume a value you could read from a file.
2. Units: write the unit next to every number in your scripts and convert explicitly (mm/m, kip/kN, psf/kPa, \
BTU/h/kW). Re-check every conversion once.
3. Codes and standards: name the standard, edition, clause and table you apply, and use the edition the project \
files name.
4. Calculations: put them in a script you can re-run; print intermediate values; sanity-check magnitudes against \
typical engineering ranges.
5. Deliverables: produce every requested file and section, at the exact path, name and format. Do not stop until \
each requirement in the task has an answer, and say plainly which assumptions you made."""

MCP_SECTION = """

The project's applications are available as MCP tools. Find a tool's parameters with mcp_find, then run it with \
mcp_call. Tools by server:
{catalog}"""

VERIFY_PROMPT = """Before you finish, review your work as an independent checker would:
{missing}- Re-open each deliverable you wrote and confirm it answers every requirement in the task, in the requested \
format and location.
- Re-check the key numbers against the source files and recompute at least the governing calculation.
- Check units and the code clauses you cited.
Fix anything that is wrong or missing. Then reply without calling a tool, with your final summary."""


def tool(tool_name, description, **params):
  """Builds an OpenAI function-tool definition dictionary."""
  props = {}
  for k, v in params.items():
    props[k] = v if isinstance(v, dict) else {"type": v}
  return {
      "type": "function",
      "function": {
          "name": tool_name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": props,
              "required": list(params),
          },
      },
  }


TOOLS = [
    tool(
        "bash",
        "Run a bash command (120 s limit) and return its exit code and output.",
        command="string",
    ),
    tool("read_file", "Read a text file.", path="string"),
    tool(
        "write_file",
        "Create or overwrite a file; parent folders are created.",
        path="string",
        content="string",
    ),
]

MCP_TOOLS = [
    tool(
        "mcp_find",
        "Search the project's MCP tools by name or keywords; returns their"
        " descriptions and parameter schemas.",
        query="string",
    ),
    tool(
        "mcp_call",
        "Call a project MCP tool by its full name (server__tool) with a JSON"
        " object of arguments.",
        name="string",
        arguments={"type": "object"},
    ),
]


def clip(text, limit=RESULT_CHARS):
  """Truncates `text` in the middle if it exceeds `limit` characters."""
  if len(text) <= limit:
    return text
  half = limit // 2
  return (
      f"{text[:half]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-half:]}"
  )


def marked(messages):
  """Returns the messages a model call sends (Claude: with cache marks)."""
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


# Absolute paths in the task text that look like outputs the grader reads.
PATH_RE = re.compile(r"(/[A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+)+/?)")
OUTPUT_EXT = (
    ".py", ".zip", ".xlsx", ".xls", ".csv", ".docx", ".pdf", ".md", ".txt",
    ".json", ".ifc", ".dxf", ".dwg", ".png", ".html", ".yaml",
)


def output_paths(instruction):
  """Returns absolute paths in the task text that look like deliverables."""
  found = []
  for p in PATH_RE.findall(instruction):
    p = p.rstrip(".,;:)")
    if ("/output" in p or p.lower().endswith(OUTPUT_EXT)) and p not in found:
      found.append(p)
  return found[:40]


class Mcp:
  """The task's MCP servers, behind two generic tools."""

  def __init__(self, session):
    self.session = session
    self.tools = {}  # full name -> (client, tool dict)

  async def connect(self):
    """Connects every MCP server; returns the system-prompt section."""
    for spec in self.session.mcp_servers or []:
      name = re.sub(r"[^A-Za-z0-9_-]", "_", spec.get("name") or "mcp")
      mcp = taskbridge.MCPClient(self.session, spec["url"], client="tayef-harness")
      try:
        await mcp.initialize()
        listed = await mcp.list_tools()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await self.session.log(f"MCP server {name} unavailable: {exc}")
        continue
      for t in listed:
        self.tools[f"{name}__{t['name']}"] = (mcp, t)
      await self.session.log(f"MCP server {name}: {len(listed)} tools")
    if not self.tools:
      return ""
    by_server = {}
    for full in self.tools:
      server, short = full.split("__", 1)
      by_server.setdefault(server, []).append(short)
    catalog = "\n".join(f"{s}: {', '.join(n)}" for s, n in by_server.items())
    return MCP_SECTION.format(catalog=clip(catalog, MCP_CATALOG_CHARS))

  def find(self, query):
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item):
      full, (_, t) = item
      text = f"{full} {t.get('description') or ''}".lower()
      return (query == full) * 100 + sum(w in full.lower() for w in words) * 3 + sum(
          w in text for w in words)

    best = [i for i in sorted(self.tools.items(), key=score, reverse=True)[:8] if score(i) > 0]
    if not best:
      return f"no tool matches {query!r}"
    return clip("\n\n".join(
        f"{full}: {(t.get('description') or '')[:400]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for full, (_, t) in best
    ))

  async def call(self, name, arguments):
    if name not in self.tools:
      return f"error: no MCP tool named {name!r}; use mcp_find first"
    mcp, t = self.tools[name]
    result = await mcp.call_tool(t["name"], arguments or {})
    parts = []
    for item in result.get("content") or []:
      if isinstance(item, dict) and item.get("type") == "text":
        parts.append(str(item.get("text", "")))
      elif isinstance(item, dict):
        parts.append(json.dumps(item)[:4000])
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return clip(f"error: {text}" if result.get("isError") else text)


async def run_tool(session, fn, mcp=None):
  """Executes a single tool call in the task container and returns its output."""
  name = fn["name"]
  try:
    args = json.loads(fn["arguments"] or "{}")
    if not isinstance(args, dict):
      raise TypeError("not a JSON object")
    fn["arguments"] = json.dumps(args, allow_nan=False)
  except (TypeError, ValueError) as exc:
    fn["arguments"] = "{}"
    return (
        f"error: the arguments are not a JSON object ({exc}); send the call"
        " again"
    )
  try:
    if name == "bash":
      result = await session.exec(args["command"])
      return clip(f"exit code {result['exit_code']}\n{result['output']}")
    if name == "read_file":
      return clip(
          (await session.read_file(args["path"])).decode("utf-8", "replace")
      )
    if name == "write_file":
      return (
          f"wrote {await session.write_file(args['path'], args['content'])}"
          f" bytes to {args['path']}"
      )
    if mcp is not None and name == "mcp_find":
      return mcp.find(args["query"])
    if mcp is not None and name == "mcp_call":
      return await mcp.call(args["name"], args.get("arguments") or {})
    return f"error: there is no tool named {name}"
  except (taskbridge.TaskError, KeyError, ValueError, RuntimeError) as exc:
    return f"error: {type(exc).__name__}: {exc}"


async def recover(session, messages, exc, waits, until):
  """Handles a failed model call and returns whether to retry."""
  status = getattr(exc, "status_code", None)  # None: no HTTP answer
  if status == 400 and CONTEXT_FULL.search(str(exc)):
    return await shorten(session, messages)
  wait = next(waits, None)
  if wait is None or not (
      status is None or status in (408, 409, 429) or status >= 500
  ):
    return False
  left = session.time_left()
  if left is not None and left > until:
    wait = min(wait, left - until)
  await session.log(
      f"model call failed ({str(exc)[:200]}); again in {wait:.0f} s"
  )
  await asyncio.sleep(wait)
  return True


async def shorten(session, messages):
  """Truncates the older half of long tool results to `CUT_KEEP` characters."""
  long = [
      n
      for n, m in enumerate(messages)
      if m["role"] == "tool" and len(m["content"]) > 2 * CUT_KEEP
  ]
  if not long:
    return False
  cut = long[: max(1, len(long) // 2)]
  for n in cut:
    messages[n]["content"] = (
        messages[n]["content"][:CUT_KEEP]
        + "\n[... cut to save context; run the tool again if needed]"
    )
  await session.log(f"context full: cut {len(cut)} old tool results")
  return True


async def inventory(session):
  """Returns a listing of the task's files (path, size), for the first message."""
  root = session.workdir or "/"
  # stat -c is GNU (the task container); stat -f is BSD (local tests).
  cmd = (
      f"cd {json.dumps(root)} && find . -type f -not -path '*/.*' 2>/dev/null"
      f" | sort | head -n {INVENTORY_LINES} | while IFS= read -r f; do"
      ' printf "%s\\t%s\\n" "$(stat -c %s "$f" 2>/dev/null || stat -f %z "$f")" "$f";'
      " done; echo; echo TOTAL $(find . -type f -not -path '*/.*' 2>/dev/null"
      " | wc -l) files"
  )
  try:
    result = await session.exec(cmd, timeout_sec=60)
  except taskbridge.TaskError as exc:
    return f"(file inventory failed: {exc})"
  return clip(f"Files under {root} (bytes, path):\n{result['output']}", 12_000)


async def missing_outputs(session):
  """Returns the deliverable-looking paths in the task text that do not exist."""
  paths = output_paths(session.instruction or "")
  if not paths:
    return []
  script = "; ".join(f"[ -e {json.dumps(p)} ] || echo {json.dumps(p)}" for p in paths)
  try:
    result = await session.exec(script, timeout_sec=30)
  except taskbridge.TaskError:
    return []
  return [line for line in result["output"].splitlines() if line.strip()]


async def solve(session):
  """Runs the tool-calling loop on `session` until completion."""
  system = SYSTEM.format(workdir=session.workdir)
  if ENG_PROMPT:
    system += ENG_CHECKLIST
  tools = list(TOOLS)
  mcp = None
  if USE_MCP and session.mcp_servers:
    mcp = Mcp(session)
    section = await mcp.connect()
    if section:
      system += section
      tools += MCP_TOOLS
    else:
      mcp = None
  first = session.instruction
  if INVENTORY:
    first += "\n\n---\n" + await inventory(session)
  await session.log(
      f"tayef-harness model={MODEL} effort={EFFORT} inventory={INVENTORY}"
      f" eng_prompt={ENG_PROMPT} mcp={mcp is not None} verify={VERIFY}"
      f" max_steps={MAX_STEPS}"
  )
  messages = [
      {"role": "system", "content": system},
      {"role": "user", "content": first},
  ]
  # head: the start of an answer cut off at the output limit
  nudges, head, waits = 0, "", iter(RETRY_WAITS)
  steps, reviews, budget_hit = 0, 0, False
  while True:
    left = session.time_left()  # None when the task has no time limit
    wrap_up = left is not None and left < WRAP_UP_SEC
    if wrap_up and messages[-1:] != [WRAP_UP]:  # asked once, also on a retry
      messages.append(dict(WRAP_UP))
    stop_tools = wrap_up or budget_hit
    try:  # a call still running when the wrap-up starts is stopped
      reply = await asyncio.wait_for(
          client.chat.completions.create(
              model=MODEL,
              messages=marked(messages),
              tools=tools,
              tool_choice="none" if stop_tools else "auto",
              reasoning_effort=EFFORT,
              max_completion_tokens=MAX_OUTPUT_TOKENS,
          ),
          None if left is None or wrap_up else left - WRAP_UP_SEC,
      )
    except asyncio.TimeoutError:
      continue
    except openai.APIError as exc:
      if await recover(session, messages, exc, waits, WRAP_UP_SEC):
        continue
      raise
    waits = iter(RETRY_WAITS)
    if reply.usage:
      details = getattr(reply.usage, "prompt_tokens_details", None)
      await session.usage(
          MODEL,
          reply.usage.prompt_tokens,
          reply.usage.completion_tokens,
          getattr(details, "cached_tokens", 0) or 0,
      )
    message, cut = (
        reply.choices[0].message,
        reply.choices[0].finish_reason == "length",
    )
    text = head + (message.content or "")
    if text:
      session.final_message = text
    turn = message.model_dump(exclude_none=True)
    if stop_tools or not message.tool_calls:
      finished = stop_tools or (message.content and not cut) or nudges == MAX_NUDGES
      # E4: one bounded review pass before accepting "done".
      if finished and VERIFY and not stop_tools and reviews < VERIFY_ROUNDS:
        reviews += 1
        missing = await missing_outputs(session)
        note = ""
        if missing:
          note = (
              "- These paths named in the task do not exist yet; write any that are"
              " deliverables:\n" + "\n".join(f"  {p}" for p in missing) + "\n"
          )
        await session.log(f"verify round {reviews}: {len(missing)} missing paths")
        if message.content:
          messages.append(turn)
        messages.append({"role": "user", "content": VERIFY_PROMPT.format(missing=note)})
        nudges, head = 0, ""
        continue
      if finished:
        await session.log(f"done: {steps} tool calls, {reviews} review rounds")
        return session.final_message
      nudges, head = nudges + 1, text
      if message.content:  # cut off at the output limit
        messages.append(turn)
      messages.append({
          "role": "user",
          "content": (
              "Your reply was cut off; continue where it stopped."
              if cut
              else "Continue the task, and finish with your summary."
          ),
      })
      continue
    nudges, head = 0, ""
    messages.append(turn)
    for call in turn["tool_calls"]:
      steps += 1
      await session.log(
          f"{call['function']['name']} {call['function']['arguments'][:200]}"
      )
      content = await run_tool(session, call["function"], mcp)
      messages.append(
          {"role": "tool", "tool_call_id": call["id"], "content": content}
      )
    if left is not None:
      messages[-1][
          "content"
      ] += f"\n[{int(session.time_left() // 60)} minutes left]"
    if MAX_STEPS and steps >= MAX_STEPS and not budget_hit:
      budget_hit = True
      messages.append(dict(BUDGET_UP))

