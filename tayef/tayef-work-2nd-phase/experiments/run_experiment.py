# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Runs one experiment from experiments.yaml on the PLE dev set, then logs it.

Steps:
  1. Builds variants/<exp>--<model>/: a copy of ../harness whose
     submission.yaml carries the experiment's model and env switches
     (a fresh git folder, because the kit stages files through git).
  2. Runs the official eval/run.py on it (--no-export: the real artifacts/
     are written only by --final), output in runs/<exp>--<model>--<time>/.
  3. Adds the run to the ledger with tayef-experiments/scripts/collect.py.

Usage (from tayef-work/):
  uv run experiments/run_experiment.py E0-baseline --model primary --tasks smoke
  uv run experiments/run_experiment.py E4-verify --model second --tasks quick
  uv run experiments/run_experiment.py E5-combined --model primary --tasks full --final
  uv run experiments/run_experiment.py --list
Add --dry-run to print what would run.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import pathlib
import re
import shlex
import shutil
import subprocess
import sys

import yaml

WORK = pathlib.Path(__file__).resolve().parents[1]
HARNESS = WORK / "harness"
VARIANTS = WORK / "variants"
RUNS = WORK / "runs"
DS = WORK.parent
DEFAULT_PLE = DS / "unzipped" / "ple"
TOOLKIT = DS / "tayef-experiments"
HARNESS_FILES = ("serve.py", "harness.py", "taskbridge.py", "requirements.txt",
                 "LICENSE", ".gitignore", "README.md")
SWITCHES = ("INVENTORY", "ENG_PROMPT", "MCP", "VERIFY", "MAX_STEPS", "REASONING_EFFORT",
            "VERIFY_ROUNDS", "MAX_OUTPUT_TOKENS")


def slug(text: str) -> str:
  return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def harness_version() -> str:
  """A short content hash of the harness code: identifies the code a run used."""
  h = hashlib.sha256()
  for name in ("harness.py", "serve.py", "taskbridge.py", "requirements.txt"):
    h.update((HARNESS / name).read_bytes())
  return "h-" + h.hexdigest()[:10]


def git_head(path: pathlib.Path) -> str:
  try:
    return subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True,
                          text=True, check=True).stdout.strip()
  except (OSError, subprocess.CalledProcessError):
    return ""


def submission_yaml(name: str, model: str, env: dict[str, str]) -> str:
  env = {k: str(v) for k, v in env.items()}
  for k in env:
    if k not in SWITCHES:
      sys.exit(f"unknown switch {k!r}; known: {', '.join(SWITCHES)}")
  lines = [
      "# Written by experiments/run_experiment.py; edit experiments.yaml instead.",
      f"name: {name}",
      f"model_api: {model}",
      "install: >-",
      "  uv venv --python 3.12 /opt/harness/venv",
      "  && uv pip install --python /opt/harness/venv/bin/python -r {src}/requirements.txt",
      "serve: /opt/harness/venv/bin/python {src}/serve.py",
  ]
  if env:
    lines.append("env:")
    lines += [f'  {k}: "{v}"' for k, v in sorted(env.items())]
  return "\n".join(lines) + "\n"


def entry_name(exp: str, model: str) -> str:
  """2-39 chars of a-z0-9- as submission.yaml requires."""
  model_short = slug(model.split("/", 1)[-1])
  return f"t-{slug(exp)}-{model_short}"[:39].rstrip("-")


def make_variant(exp: str, model: str, env: dict) -> pathlib.Path:
  d = VARIANTS / f"{exp}--{slug(model)}"
  if d.exists():
    shutil.rmtree(d)
  d.mkdir(parents=True)
  for name in HARNESS_FILES:
    if (HARNESS / name).exists():
      shutil.copy2(HARNESS / name, d / name)
  (d / "submission.yaml").write_text(submission_yaml(entry_name(exp, model), model, env))
  subprocess.run(["git", "init", "-q", str(d)], check=True)
  return d


def main() -> None:
  ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  ap.add_argument("experiment", nargs="?")
  ap.add_argument("--model", default="primary", help="a name under models: or a full model_api")
  ap.add_argument("--tasks", default="smoke", help="a task set name, or comma-separated task ids")
  ap.add_argument("--trials", type=int, help="tasks at once (default: what Docker can hold)")
  ap.add_argument("--env-file", type=pathlib.Path, help="default: <ple repo>/local.env")
  ap.add_argument("--ple-repo", type=pathlib.Path, default=DEFAULT_PLE)
  ap.add_argument("--notes", default="")
  ap.add_argument("--final", action="store_true",
                  help="run on ../harness itself and export its artifacts/ (the submission run)")
  ap.add_argument("--dry-run", action="store_true")
  ap.add_argument("--list", action="store_true", help="list experiments, models and task sets")
  a = ap.parse_args()

  cfg = yaml.safe_load((WORK / "experiments" / "experiments.yaml").read_text())
  if a.list or not a.experiment:
    print("experiments:")
    for k, v in cfg["experiments"].items():
      print(f"  {k:16} {v.get('env') or '{}'}  -- {v.get('why', '')}")
    print("models:", ", ".join(f"{k}={v}" for k, v in cfg["models"].items()))
    print("task sets:", ", ".join(f"{k}({'29' if v == 'all' else len(v)})" for k, v in cfg["task_sets"].items()))
    return

  if a.experiment not in cfg["experiments"]:
    sys.exit(f"unknown experiment {a.experiment!r}; see --list")
  exp = cfg["experiments"][a.experiment]
  env = exp.get("env") or {}
  model = cfg["models"].get(a.model, a.model)
  if "/" not in model:
    sys.exit(f"--model {a.model!r} is neither a name in models: nor a provider/model id")
  tset = cfg["task_sets"].get(a.tasks, a.tasks)
  task_arg = None if tset == "all" else (tset if isinstance(tset, str) else ",".join(tset))
  n_tasks = 29 if task_arg is None else len(task_arg.split(","))
  ple = a.ple_repo.resolve()
  env_file = (a.env_file or ple / "local.env").resolve()

  stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
  run_dir = RUNS / f"{a.experiment}--{slug(model)}--{stamp}"
  if a.final:
    entry = HARNESS
    if not a.dry_run:
      (HARNESS / "submission.yaml").write_text(
          submission_yaml("tayef-harness", model, env))
  else:
    entry = VARIANTS / f"{a.experiment}--{slug(model)}"
    if not a.dry_run:
      entry = make_variant(a.experiment, model, env)

  cmd = ["uv", "run", "python", "eval/run.py", str(entry), "--out", str(run_dir)]
  if not a.final:
    cmd.append("--no-export")
  if env_file.exists():
    cmd += ["--env-file", str(env_file)]
  else:
    print(f"warning: no env file at {env_file}; keys must be in your environment")
  if task_arg:
    cmd += ["--tasks", task_arg]
  if a.trials:
    cmd += ["--trials", str(a.trials)]

  version = harness_version()
  notes = f"tasks={a.tasks}({n_tasks}) env={env or '{}'}" + (f" | {a.notes}" if a.notes else "")
  collect = ["uv", "run", "-q", str(TOOLKIT / "scripts" / "collect.py"), str(run_dir),
             "--exp", a.experiment, "--version", version, "--ple-repo", str(ple),
             "--notes", notes]
  commit = git_head(HARNESS)
  if commit:
    collect += ["--commit", commit]

  print(f"experiment {a.experiment}: {exp.get('why', '')}")
  print(f"  model {model} | tasks {a.tasks} ({n_tasks}) | switches {env or 'none'} | {version}")
  print("  run:     (cd " + shlex.quote(str(ple)) + " && " + shlex.join(cmd) + ")")
  print("  collect: " + shlex.join(collect))
  if a.dry_run:
    return

  RUNS.mkdir(parents=True, exist_ok=True)
  code = subprocess.run(cmd, cwd=ple).returncode
  if not (run_dir / "results.json").exists():
    sys.exit(f"eval/run.py exited {code} without results.json; nothing logged. See the output above.")
  if code != 0:
    print(f"note: eval/run.py exited {code}; logging the results it wrote anyway")
  subprocess.run(collect, cwd=TOOLKIT, check=True)
  print("\nnext: label new rows in tayef-experiments/data/failures.csv, then")
  print("  (cd ../tayef-experiments && uv run scripts/report.py --baseline E0-baseline)")


if __name__ == "__main__":
  main()
