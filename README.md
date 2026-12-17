# Agent Harness on Physical Engineer

## Constraint Optimization Module

This repository contains a reusable Python optimization module. It uses:

- SciPy `linprog` for continuous linear optimization.
- SciPy `milp` for integer and mixed-integer linear optimization.
- OR-Tools CP-SAT for assignment and combinatorial allocation.

No official PLE competition tasks or physical engineering specifications are
included. Synthetic examples are for development and testing only.

## Setup

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[test]"
```

## Test

```bash
.venv/bin/python -m pytest
```

## Benchmark

```bash
.venv/bin/python benchmarks/run_benchmarks.py
```

Results are stored in `benchmarks/benchmark-results.json`.

## Python usage

```python
from ple_optimization import (
    Constraint,
    Objective,
    OptimizationModel,
    OptimizationEngine,
    Variable,
)

model = OptimizationModel(
    name="example",
    variables={"x": Variable("x", lower_bound=0, upper_bound=10)},
    constraints=[Constraint("minimum", {"x": 1}, ">=", 3)],
    objective=Objective({"x": 1}, "min"),
)

result = OptimizationEngine().solve(model)
print(result.to_dict())
```

Dictionary input is supported by `IntegrationAdapter`:

```python
from ple_optimization import IntegrationAdapter

output = IntegrationAdapter().solve(request_dict)
```

The adapter contract is defined in `docs/ROLE_SCOPE.md`.

Malformed requests are reported as `INVALID_INPUT`. Solver failures and
unexpected exceptions are reported separately. Successful status values require
independent validation.

## Harness adapter

The repository has no separate agent/harness implementation. The existing
dictionary adapter is the integration boundary:

```python
IntegrationAdapter().solve({
    "problem_type": "linear",  # default
    "name": "beam",
    "variables": {"width": {"lower_bound": 0.1, "upper_bound": 2.0}},
    "constraints": [],
    "objective": {"coefficients": {"width": 1.0}, "sense": "min"},
})
```

CP-SAT examples can use `problem_type` values `assignment`,
`resource_allocation`, or `schedule`. Invalid structures, infeasible models,
timeouts, and solver exceptions remain in the structured result contract and
are never reported as successful.
