# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "pandas", "tabulate"]
# ///
"""Fills every number in the Writeup draft from the experiment ledger.

The draft (writeup_draft.md) never contains a typed-in result. It holds
placeholders, and this script replaces them with values computed from
tayef-experiments/data/ledger.csv (and failures.csv), so the Writeup and the
raw run data cannot disagree. It also counts words (the limit is 2,000).

Placeholders (MODEL may be a name from experiments.yaml, e.g. primary):
  {{score EXP MODEL}}         mean dev score (mean of run means)
  {{tasks EXP MODEL}}         tasks in the experiment
  {{runs EXP MODEL}}          runs of the experiment
  {{from EXP BASE MODEL}}     paired baseline score on the tasks both ran
  {{to EXP BASE MODEL}}       paired new score on the same tasks
  {{delta EXP BASE MODEL}}    to - from, signed
  {{up EXP BASE MODEL}} / {{down EXP BASE MODEL}}   tasks that improved / got worse
  {{mtok EXP MODEL}}          million tokens per task
  {{cost EXP MODEL}}          USD per task (n/a until prices.yaml is filled)
  {{minutes EXP MODEL}}       runtime minutes per task
  {{judge}}                   judge model(s) recorded by eval/run.py
  {{table ablations BASE MODEL}}   E1..E5 vs BASE, paired
  {{table crossmodel EXP,EXP,...}} those experiments on every model that ran them
  {{table budget MODEL}}      the B-* budget runs plus E5-combined, by tokens
  {{table failures EXP MODEL}}     failure codes from your labels

Usage (from tayef-work/):
  uv run writeup/render_writeup.py            # writes writeup/writeup_rendered.md
  uv run writeup/render_writeup.py --strict   # exit 1 if any number is missing
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

import pandas as pd
import yaml

WORK = pathlib.Path(__file__).resolve().parents[1]
TOOLKIT = WORK.parent / "tayef-experiments"
PH = re.compile(r"\{\{\s*([^}]+?)\s*\}\}")


class Missing(Exception):
  pass


class Ledger:
  def __init__(self, data: pathlib.Path, aliases: dict[str, str]):
    self.aliases = aliases
    path = data / "ledger.csv"
    self.df = pd.read_csv(path) if path.exists() else pd.DataFrame(
        columns=["run_id", "experiment", "model", "task_id", "score", "total_tokens",
                 "cost_usd", "runtime_sec", "judge_model"])
    for c in ("score", "total_tokens", "cost_usd", "runtime_sec"):
      self.df[c] = pd.to_numeric(self.df[c], errors="coerce")
    fpath = data / "failures.csv"
    self.fail = pd.read_csv(fpath, dtype=str) if fpath.exists() else pd.DataFrame()
    codes = yaml.safe_load((TOOLKIT / "config" / "failure_codes.yaml").read_text())["codes"]
    self.code_names = {k: v["name"] for k, v in codes.items()}

  def model(self, m: str) -> str:
    return self.aliases.get(m, m)

  def rows(self, exp: str, model: str) -> pd.DataFrame:
    r = self.df[(self.df.experiment == exp) & (self.df.model == self.model(model))]
    if r.empty:
      raise Missing(f"no ledger rows for {exp} on {self.model(model)}")
    return r

  def score(self, exp, model):
    return self.rows(exp, model).groupby("run_id")["score"].mean().mean()

  def paired(self, exp, base, model):
    a = self.rows(base, model).groupby("task_id")["score"].mean()
    b = self.rows(exp, model).groupby("task_id")["score"].mean()
    common = a.index.intersection(b.index)
    if common.empty:
      raise Missing(f"{exp} and {base} share no tasks on {self.model(model)}")
    a, b = a[common], b[common]
    d = b - a  # changes within 0.01 count as noise, as in report.py
    return a.mean(), b.mean(), int((d > 0.01).sum()), int((d < -0.01).sum()), len(common)

  def per_task(self, exp, model, col):
    return self.rows(exp, model).groupby("run_id")[col].mean().mean()


def fmt(x, nd=3):
  return "n/a" if x is None or pd.isna(x) else f"{x:.{nd}f}"


def table(led: Ledger, args: list[str]) -> str:
  kind = args[0]
  if kind == "ablations":
    base, model = args[1], args[2]
    exps = [e for e in led.df.experiment.unique() if re.match(r"E\d", e) and e != base]
    out = []
    for e in sorted(exps):
      try:
        a, b, up, down, n = led.paired(e, base, model)
      except Missing:
        continue
      out.append({"change": e, "tasks": n, base: fmt(a), "with change": fmt(b),
                  "delta": f"{b - a:+.3f}", "tasks up / down": f"{up} / {down}",
                  "Mtok/task": fmt(led.per_task(e, model, "total_tokens") / 1e6, 2)})
    if not out:
      raise Missing(f"no ablation pairs vs {base} on {led.model(model)}")
    return pd.DataFrame(out).to_markdown(index=False)
  if kind == "crossmodel":
    exps = args[1].split(",")
    out = []
    for m in led.df.model.unique():
      row = {"model": m}
      for e in exps:
        try:
          row[f"{e} score"] = fmt(led.score(e, m))
          row[f"{e} Mtok/task"] = fmt(led.per_task(e, m, "total_tokens") / 1e6, 2)
        except Missing:
          row[f"{e} score"] = row[f"{e} Mtok/task"] = "-"
      if any(v != "-" for k, v in row.items() if k != "model"):
        out.append(row)
    if len(out) < 2:
      raise Missing("cross-model table needs at least two models with runs")
    return pd.DataFrame(out).to_markdown(index=False)
  if kind == "budget":
    model = args[1]
    exps = [e for e in led.df.experiment.unique() if e.startswith("B-") or e == "E5-combined"]
    out = []
    for e in exps:
      try:
        out.append({"setting": e, "score": led.score(e, model),
                    "Mtok/task": led.per_task(e, model, "total_tokens") / 1e6,
                    "USD/task": led.per_task(e, model, "cost_usd"),
                    "min/task": led.per_task(e, model, "runtime_sec") / 60})
      except Missing:
        continue
    if len(out) < 2:
      raise Missing(f"budget table needs 2+ budget settings on {led.model(model)}")
    t = pd.DataFrame(out).sort_values("Mtok/task")
    return t.to_markdown(index=False, floatfmt=".3f")
  if kind == "failures":
    exp, model = args[1], args[2]
    f = led.fail
    if f.empty:
      raise Missing("failures.csv is empty")
    f = f[(f.experiment == exp) & (f.model == led.model(model))]
    lab = f[f.failure_code.fillna("") != ""]
    if lab.empty:
      raise Missing(f"no labelled failures for {exp} on {led.model(model)}")
    c = lab.failure_code.value_counts()
    t = pd.DataFrame({"code": c.index, "failure": [led.code_names.get(k, k) for k in c.index],
                      "tasks": c.values,
                      "share": [f"{v / len(lab):.0%}" for v in c.values]})
    note = f"\n\n_{len(lab)} of {len(f)} sub-1.0 tasks labelled._"
    return t.to_markdown(index=False) + note
  raise Missing(f"unknown table {kind!r}")


def value(led: Ledger, expr: str) -> str:
  parts = expr.split()
  op, args = parts[0], parts[1:]
  if op == "table":
    return table(led, args)
  if op == "judge":
    j = sorted(set(led.df.judge_model.dropna().astype(str)) - {""})
    if not j:
      raise Missing("no judge model recorded")
    return ", ".join(j)
  if op == "score":
    return fmt(led.score(*args))
  if op == "tasks":
    return str(led.rows(*args).task_id.nunique())
  if op == "runs":
    return str(led.rows(*args).run_id.nunique())
  if op in ("from", "to", "delta", "up", "down"):
    a, b, up, down, _ = led.paired(*args)
    return {"from": fmt(a), "to": fmt(b), "delta": f"{b - a:+.3f}",
            "up": str(up), "down": str(down)}[op]
  if op == "mtok":
    return fmt(led.per_task(*args, "total_tokens") / 1e6, 2)
  if op == "cost":
    v = led.per_task(*args, "cost_usd")
    return "n/a" if pd.isna(v) else f"${v:.2f}"
  if op == "minutes":
    return fmt(led.per_task(*args, "runtime_sec") / 60, 0)
  raise Missing(f"unknown placeholder {op!r}")


def words(md: str) -> int:
  md = re.sub(r"<!--.*?-->", " ", md, flags=re.S)
  md = re.sub(r"```.*?```", " ", md, flags=re.S)
  md = "\n".join(l for l in md.splitlines() if not re.match(r"\s*\|?\s*:?-{3,}", l))
  return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'.%$+-]*", md))


def main() -> None:
  ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  ap.add_argument("--draft", type=pathlib.Path, default=WORK / "writeup" / "writeup_draft.md")
  ap.add_argument("--out", type=pathlib.Path, default=WORK / "writeup" / "writeup_rendered.md")
  ap.add_argument("--data", type=pathlib.Path, default=TOOLKIT / "data",
                  help="folder with ledger.csv and failures.csv")
  ap.add_argument("--strict", action="store_true", help="exit 1 if any placeholder is missing")
  a = ap.parse_args()

  aliases = yaml.safe_load((WORK / "experiments" / "experiments.yaml").read_text())["models"]
  led = Ledger(a.data, aliases)
  missing = []

  def sub(m):
    try:
      return value(led, m.group(1))
    except Missing as exc:
      missing.append(f"{{{{{m.group(1)}}}}}: {exc}")
      return f"**[NO DATA: {m.group(1)}]**"
    except TypeError:
      missing.append(f"{{{{{m.group(1)}}}}}: wrong number of arguments")
      return f"**[BAD PLACEHOLDER: {m.group(1)}]**"

  # Placeholders inside <!-- comments --> are left as they are.
  parts = re.split(r"(<!--.*?-->)", a.draft.read_text(encoding="utf-8"), flags=re.S)
  text = "".join(p if p.startswith("<!--") else PH.sub(sub, p) for p in parts)
  a.out.write_text(text, encoding="utf-8")
  n = words(text)
  print(f"wrote {a.out}  ({n} words in these sections; whole Writeup limit 2,000)")
  print(f"ledger: {led.df.run_id.nunique()} runs, {len(led.df)} task rows")
  if missing:
    print(f"{len(missing)} placeholders without data:")
    for m in missing:
      print("  -", m)
    if a.strict:
      sys.exit(1)
  else:
    print("every number comes from the ledger")


if __name__ == "__main__":
  main()
