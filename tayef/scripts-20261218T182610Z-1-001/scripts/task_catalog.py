# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Builds data/task_catalog.csv: one row per public dev task, from the official
eval/dev_set.yaml. Columns you fill in by hand are kept when you re-run.

Usage:
  uv run scripts/task_catalog.py [--ple-repo ../ple]
"""

from __future__ import annotations

import argparse
import pathlib

import common

AUTO = ["task_id", "title", "discipline", "grading", "final_message",
        "n_deliverables", "deliverables"]
MANUAL = ["input_file_types", "deliverable_type", "difficulty_guess",
          "key_risks", "notes"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ple-repo", type=pathlib.Path, default=common.DEFAULT_PLE_REPO)
    a = ap.parse_args()

    dev = common.load_dev_set(a.ple_repo)
    old = {r["task_id"]: r for r in common.read_csv(common.CATALOG)}
    rows = []
    for tid, t in dev.items():
        row = {
            "task_id": tid,
            "title": t.get("title", ""),
            "discipline": common.short_discipline(t.get("domain", "")),
            "grading": t.get("grading", ""),
            "final_message": t.get("final_message", ""),
            "n_deliverables": len(t.get("deliverables", [])),
            "deliverables": " ; ".join(t.get("deliverables", [])),
        }
        for c in MANUAL:  # keep hand-written notes
            row[c] = old.get(tid, {}).get(c, "")
        rows.append(row)
    order = {d: i for i, d in enumerate(common.DISCIPLINES)}
    rows.sort(key=lambda r: (order.get(r["discipline"], 9), r["task_id"]))
    common.write_csv(common.CATALOG, rows, AUTO + MANUAL)

    print(f"Wrote {len(rows)} tasks to {common.CATALOG}")
    for d in common.DISCIPLINES:
        sub = [r for r in rows if r["discipline"] == d]
        g = {k: sum(r["grading"] == k for r in sub) for k in ("checks", "checks-judge", "rubric")}
        print(f"  {d:<11} {len(sub):>2} tasks   checks={g['checks']} checks-judge={g['checks-judge']} rubric={g['rubric']}")


if __name__ == "__main__":
    main()
