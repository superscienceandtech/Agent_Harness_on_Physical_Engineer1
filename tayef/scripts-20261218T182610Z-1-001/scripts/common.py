"""Shared paths, file formats and helpers for Tayef's PLE experiment toolkit."""

from __future__ import annotations

import csv
import os
import pathlib
from typing import Any

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"
# EXP_WORKSPACE points data/, figures/ and reports/ somewhere else (the demo uses
# demo/), so test data never mixes with the real ledger.
WORKSPACE = pathlib.Path(os.environ.get("EXP_WORKSPACE", ROOT)).resolve()
DATA = WORKSPACE / "data"
FIGURES = WORKSPACE / "figures"
REPORTS = WORKSPACE / "reports"
DEFAULT_PLE_REPO = ROOT.parent / "ple"

LEDGER = DATA / "ledger.csv"
FAILURES = DATA / "failures.csv"
CATALOG = DATA / "task_catalog.csv"

LEDGER_COLUMNS = [
    "run_id", "run_date", "experiment", "harness_version", "commit_sha",
    "model", "judge_model", "task_id", "discipline", "grading",
    "score", "measured", "status", "kind", "runtime_sec",
    "input_tokens", "cache_tokens", "output_tokens", "total_tokens",
    "cost_usd", "notes",
]

FAILURE_COLUMNS = [
    "run_id", "experiment", "model", "task_id", "discipline", "grading",
    "score", "status", "failure_code", "secondary_code", "root_cause",
    "notes",
]

# Short discipline names, in the fixed order used for colors in every figure.
DISCIPLINES = ["Structural", "Civil", "Electrical", "Mechanical"]

# Validated categorical palette (dataviz reference palette, light mode).
# Slot order is fixed: the same discipline / model always gets the same color.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600",
          "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
NEUTRAL = "#c2c2c2"


def short_discipline(domain: str) -> str:
    """'Mechanical engineering' -> 'Mechanical'."""
    return domain.replace(" engineering", "").strip()


def load_yaml(path: pathlib.Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_dev_set(ple_repo: pathlib.Path) -> dict[str, dict[str, Any]]:
    """Returns {task_id: task_record} from the official eval/dev_set.yaml."""
    path = ple_repo / "eval" / "dev_set.yaml"
    if not path.exists():
        raise SystemExit(f"Cannot find {path}. Pass --ple-repo <path to ple clone>.")
    return {t["id"]: t for t in load_yaml(path)["tasks"]}


def read_csv(path: pathlib.Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: pathlib.Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in columns})
    tmp.replace(path)


def to_float(v: Any) -> float | None:
    try:
        return None if v in ("", None) else float(v)
    except (TypeError, ValueError):
        return None
