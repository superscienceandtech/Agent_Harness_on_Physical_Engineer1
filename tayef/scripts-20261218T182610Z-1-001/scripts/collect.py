# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Adds one eval/run.py run to the experiment ledger.

Reads <run dir>/results.json (written by the official eval/run.py), adds one
row per task to data/ledger.csv, and adds every task that scored below 1.0 to
data/failures.csv so you can label its failure code by hand.

Re-collecting the same run replaces its rows (no duplicates). Failure labels
you already wrote are kept.

Usage:
  uv run scripts/collect.py ../ple/runs/my-harness-20261218-101500 \
      --exp E0-baseline --version v0.1 --notes "unchanged pi-opus sample"
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess

import common


def git_head(path: str | None) -> str:
    if not path:
        return ""
    try:
        return subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def price_for(prices: dict, model: str) -> dict | None:
    p = (prices.get("models") or {}).get(model)
    if not p or any(p.get(k) is None for k in ("input", "output")):
        return None
    return p


def cost(p: dict | None, inp: int, cache: int, out: int) -> float | None:
    if p is None:
        return None
    cached = p.get("cached_input")
    cached = p["input"] if cached is None else cached
    return (inp * p["input"] + cache * cached + out * p["output"]) / 1e6


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir", type=pathlib.Path, help="folder that holds results.json")
    ap.add_argument("--exp", required=True, help="experiment tag, e.g. E0-baseline, E3-verifier")
    ap.add_argument("--version", default="", help="harness version label, e.g. v0.3")
    ap.add_argument("--commit", default="", help="harness git commit (default: HEAD of the run's submission_dir)")
    ap.add_argument("--notes", default="")
    ap.add_argument("--run-id", default="", help="override run id (default: run folder name)")
    ap.add_argument("--ple-repo", type=pathlib.Path, default=common.DEFAULT_PLE_REPO)
    a = ap.parse_args()

    res_path = a.run_dir / "results.json"
    if not res_path.exists():
        raise SystemExit(f"No results.json in {a.run_dir}")
    res = json.loads(res_path.read_text(encoding="utf-8"))

    dev = common.load_dev_set(a.ple_repo)
    prices = common.load_yaml(common.CONFIG / "prices.yaml") or {}
    model = res.get("model", "")
    p = price_for(prices, model)
    run_id = a.run_id or a.run_dir.resolve().name
    commit = a.commit or git_head(res.get("submission_dir"))

    new_rows, unknown = [], []
    for t in res.get("tasks", []):
        tid = t["id"]
        info = dev.get(tid)
        if info is None:
            unknown.append(tid)
        tok = t.get("tokens") or {}
        inp, cache, out = (int(tok.get(k) or 0) for k in ("input", "cache", "output"))
        c = cost(p, inp, cache, out)
        new_rows.append({
            "run_id": run_id, "run_date": res.get("date", ""), "experiment": a.exp,
            "harness_version": a.version, "commit_sha": commit, "model": model,
            "judge_model": res.get("judge_model", ""), "task_id": tid,
            "discipline": common.short_discipline(info["domain"]) if info else "",
            "grading": info.get("grading", "") if info else "",
            "score": t.get("score", 0.0), "measured": t.get("measured", False),
            "status": t.get("status", ""), "kind": t.get("kind", ""),
            "runtime_sec": "" if t.get("seconds") is None else round(t["seconds"], 1),
            "input_tokens": inp, "cache_tokens": cache, "output_tokens": out,
            "total_tokens": inp + cache + out,
            "cost_usd": "" if c is None else round(c, 4), "notes": a.notes,
        })

    ledger = [r for r in common.read_csv(common.LEDGER) if r["run_id"] != run_id] + new_rows
    common.write_csv(common.LEDGER, ledger, common.LEDGER_COLUMNS)

    old_fail = {(r["run_id"], r["task_id"]): r for r in common.read_csv(common.FAILURES)}
    failures = [r for r in old_fail.values() if r["run_id"] != run_id]
    for r in new_rows:
        if float(r["score"]) >= 1.0:
            continue
        prev = old_fail.get((run_id, r["task_id"]), {})
        failures.append({**{k: r[k] for k in ("run_id", "experiment", "model", "task_id",
                                              "discipline", "grading", "score", "status")},
                         **{k: prev.get(k, "") for k in ("failure_code", "secondary_code",
                                                         "root_cause", "notes")}})
    common.write_csv(common.FAILURES, failures, common.FAILURE_COLUMNS)

    n = len(new_rows)
    mean = sum(float(r["score"]) for r in new_rows) / n if n else 0.0
    unmeasured = sum(str(r["measured"]) != "True" for r in new_rows)
    toks = sum(r["total_tokens"] for r in new_rows)
    print(f"Collected run {run_id}  [{a.exp}]  model={model}")
    print(f"  tasks={n}  mean score={mean:.3f}  unmeasured={unmeasured}  total tokens={toks:,}")
    if p is None:
        print(f"  cost: no price for {model!r} in config/prices.yaml -> cost_usd left empty")
    else:
        print(f"  cost: ${sum(r['cost_usd'] or 0 for r in new_rows):.2f} total")
    if n < 29:
        print(f"  note: only {n}/29 tasks; a full-set number needs all 29 (missing tasks score 0)")
    if unknown:
        print(f"  warning: tasks not in dev_set.yaml: {', '.join(unknown)}")
    todo = sum(1 for r in failures if r["run_id"] == run_id and not r["failure_code"])
    print(f"  {todo} tasks to label in {common.FAILURES}")


if __name__ == "__main__":
    main()
