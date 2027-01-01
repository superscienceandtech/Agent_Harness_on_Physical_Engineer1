"""Single-writer local snapshot store for the proposed resume workflow."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import tempfile
import time
from typing import Any

from .planner import BoundedReplanner, Plan, PlanStep, PlanningError
from .run_checkpoint import restore_checkpoint


@dataclass(frozen=True)
class RestoredRun:
    completed_task_ids: tuple[str, ...]
    replanner: BoundedReplanner
    evidence: dict[str, Any]
    remaining_seconds: float


def _deadline(value: Any) -> float:
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise PlanningError("deadline must be a finite positive UTC timestamp")
    return float(value)


def save_run_snapshot(path: Path, *, checkpoint: Mapping[str, Any], replanner: BoundedReplanner,
                      evidence: Mapping[str, Any], deadline_utc: float,
                      in_flight_task_ids: tuple[str, ...] = ()) -> None:
    """Replace one local snapshot after writing the complete JSON document."""
    payload = {"schema_version": 1, "checkpoint": dict(checkpoint),
               "replanner": replanner.to_dict(), "evidence": dict(evidence),
               "deadline_utc": _deadline(deadline_utc), "in_flight_task_ids": list(in_flight_task_ids)}
    data = json.dumps(payload, sort_keys=True, allow_nan=False, indent=2) + "\n"
    path = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=path.name + ".", suffix=".tmp", delete=False) as file:
            temporary = Path(file.name)
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def load_run_snapshot(path: Path, *, plan: Plan, run_id: str, revision: int,
                      verify: Callable[[PlanStep, Mapping[str, str], Mapping[str, Any]], Mapping[str, bool]],
                      now: float | None = None) -> RestoredRun:
    """Validate saved state and recheck evidence before returning resumable work."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    fields = {"schema_version", "checkpoint", "replanner", "evidence", "deadline_utc", "in_flight_task_ids"}
    if not isinstance(payload, dict) or set(payload) != fields or type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise PlanningError("invalid local run snapshot")
    deadline = _deadline(payload["deadline_utc"])
    remaining = deadline - (time.time() if now is None else now)
    if remaining <= 0:
        raise PlanningError("run deadline has expired")
    if payload["in_flight_task_ids"] != []:
        raise PlanningError("interrupted tasks require host reconciliation before resume")
    evidence = payload["evidence"]
    if not isinstance(evidence, dict):
        raise PlanningError("snapshot evidence must be an object")
    guard = BoundedReplanner.from_dict(payload["replanner"])
    completed = restore_checkpoint(payload["checkpoint"], plan=plan, run_id=run_id, revision=revision,
                                   verify=lambda step, refs: verify(step, refs, evidence))
    return RestoredRun(completed, guard, evidence, remaining)
