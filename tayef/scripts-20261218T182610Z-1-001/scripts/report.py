# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "pandas", "tabulate"]
# ///
"""Writes reports/summary.md from data/ledger.csv and data/failures.csv.

Tables (all Markdown, ready to paste into the Writeup):
  1. One row per experiment x model: mean dev score, tasks, tokens, cost, runtime
  2. Ablations: paired change vs. the baseline on the same tasks and model
  3. Mean score by discipline, plus a re-weighting to the hidden test mix
  4. Cross-model: the same experiment on different models
  5. Failure codes per experiment (from your labels)

Usage:
  uv run scripts/report.py [--baseline E0-baseline]
"""

from __future__ import annotations

import argparse

import pandas as pd

import common

HIDDEN_MIX = {"Structural": 6, "Civil": 9, "Electrical": 18, "Mechanical": 23}


def load() -> pd.DataFrame:
    if not common.LEDGER.exists():
        raise SystemExit("data/ledger.csv is empty. Run scripts/collect.py first.")
    df = pd.read_csv(common.LEDGER)
    for c in ("score", "runtime_sec", "total_tokens", "cost_usd", "input_tokens", "output_tokens"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def per_run(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["experiment", "model", "run_id"], sort=False)
    out = g.agg(tasks=("task_id", "nunique"), score=("score", "mean"),
                unmeasured=("measured", lambda s: int((s.astype(str) != "True").sum())),
                tokens_per_task=("total_tokens", "mean"), cost_per_task=("cost_usd", "mean"),
                runtime_min=("runtime_sec", lambda s: s.mean() / 60)).reset_index()
    # Experiments repeated over several runs: average the runs, keep the spread.
    agg = out.groupby(["experiment", "model"], sort=False).agg(
        runs=("run_id", "nunique"), tasks=("tasks", "max"), score=("score", "mean"),
        score_sd=("score", "std"), unmeasured=("unmeasured", "sum"),
        tokens_per_task=("tokens_per_task", "mean"), cost_per_task=("cost_per_task", "mean"),
        runtime_min=("runtime_min", "mean")).reset_index()
    agg["tokens_per_task"] = agg["tokens_per_task"] / 1e6
    return agg.rename(columns={"tokens_per_task": "Mtokens_per_task"})


def ablations(df: pd.DataFrame, baseline: str) -> pd.DataFrame:
    rows = []
    task_mean = df.groupby(["experiment", "model", "task_id"])["score"].mean()
    for (exp, model), _ in df.groupby(["experiment", "model"], sort=False):
        if exp == baseline or (baseline, model) not in task_mean.index.droplevel(2):
            continue
        a = task_mean.loc[(baseline, model)]
        b = task_mean.loc[(exp, model)]
        common_tasks = a.index.intersection(b.index)
        if len(common_tasks) == 0:
            continue
        d = b[common_tasks] - a[common_tasks]
        rows.append({"experiment": exp, "model": model, "paired_tasks": len(common_tasks),
                     "baseline_score": a[common_tasks].mean(), "new_score": b[common_tasks].mean(),
                     "delta": d.mean(), "tasks_up": int((d > 0.01).sum()),
                     "tasks_down": int((d < -0.01).sum())})
    return pd.DataFrame(rows)


def fmt(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False, floatfmt=".3f") if len(df) else "_(no data yet)_"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--baseline", default="E0-baseline")
    a = ap.parse_args()

    df = load()
    summary = per_run(df)
    abl = ablations(df, a.baseline)
    disc = (df.groupby(["experiment", "model", "discipline"])["score"].mean()
              .unstack("discipline").reindex(columns=[d for d in common.DISCIPLINES])
              .reset_index())
    # Dev has a different discipline mix than the hidden test (Mechanical 7/29 vs 23/56):
    # re-weight the per-discipline means to the test mix for a rough test estimate.
    w = pd.Series(HIDDEN_MIX)
    present = disc[common.DISCIPLINES].notna()
    disc["test_weighted"] = ((disc[common.DISCIPLINES].fillna(0) * w).sum(axis=1)
                             / (present * w).sum(axis=1))
    xm = summary[summary.groupby("experiment")["model"].transform("nunique") > 1][
        ["experiment", "model", "score", "Mtokens_per_task", "cost_per_task"]]

    fails = pd.read_csv(common.FAILURES, dtype=str) if common.FAILURES.exists() else pd.DataFrame()
    if len(fails):
        fails["failure_code"] = fails["failure_code"].fillna("UNLABELED")
        fc = fails.groupby(["experiment", "failure_code"]).size().unstack(fill_value=0).reset_index()
    else:
        fc = pd.DataFrame()

    has_cost = summary["cost_per_task"].notna().any()
    lines = [
        "# Experiment summary", "",
        f"Generated from `data/ledger.csv` ({df['run_id'].nunique()} runs, {len(df)} task rows).",
        "" if has_cost else "_Cost is empty: fill `config/prices.yaml`, then re-run collect.py on each run._",
        "", "## 1. Experiments", "", fmt(summary), "",
        f"## 2. Ablations vs `{a.baseline}` (paired, same tasks and model)", "",
        "Writeup sentence pattern: *We added X, and the dev score went from A to B.*", "",
        fmt(abl), "", "## 3. Score by discipline", "",
        "Hidden test mix: Structural 6, Civil 9, Electrical 18, Mechanical 23 (of 56).",
        "`test_weighted` re-weights the discipline means to that mix: a rough guess, not a test score.", "",
        fmt(disc), "", "## 4. Cross-model", "", fmt(xm), "",
        "## 5. Failure codes (your labels)", "", fmt(fc), "",
    ]
    common.REPORTS.mkdir(exist_ok=True)
    out = common.REPORTS / "summary.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out}")
    print(summary[["experiment", "model", "runs", "tasks", "score", "Mtokens_per_task", "cost_per_task"]]
          .to_string(index=False, float_format=lambda v: f"{v:.3f}"))


if __name__ == "__main__":
    main()
