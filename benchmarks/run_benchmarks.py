"""Reproducible synthetic optimization benchmarks."""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ple_optimization.cp_sat import (
    solve_assignment,
    solve_resource_allocation,
    solve_single_machine_schedule,
)
from ple_optimization.examples import beam_selection_example, infeasible_example
from ple_optimization.solver import OptimizationEngine


def main() -> None:
    engine = OptimizationEngine(timeout_seconds=30.0)
    cases = [
        {
            "name": "synthetic_continuous_beam_selection",
            "result": engine.solve(beam_selection_example()).to_dict(),
        },
        {
            "name": "synthetic_infeasible_constraints",
            "result": engine.solve(infeasible_example()).to_dict(),
        },
        {
            "name": "synthetic_assignment",
            "result": solve_assignment(
                [
                    [4.0, 1.0, 3.0],
                    [2.0, 0.0, 5.0],
                    [3.0, 2.0, 2.0],
                ]
            ).to_dict(),
        },
        {
            "name": "synthetic_resource_allocation",
            "result": solve_resource_allocation(
                values=[6.0, 10.0, 12.0],
                weights=[1.0, 2.0, 3.0],
                capacity=5.0,
            ).to_dict(),
        },
        {
            "name": "synthetic_single_machine_schedule",
            "result": solve_single_machine_schedule([2, 1, 3]).to_dict(),
        },
    ]
    output = Path(__file__).resolve().parents[1] / "benchmarks" / "benchmark-results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(cases, indent=2) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
