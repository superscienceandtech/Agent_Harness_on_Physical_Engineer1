# Constraint Optimization Engineer - Project Roadmap

## M1: Mathematical Formulation

Implemented synthetic model classes and examples for continuous, integer,
binary, constraint, and infeasible problems.

Completion evidence:

- `src/ple_optimization/model.py`
- `src/ple_optimization/examples.py`
- `tests/test_model_validator.py`

## M2: Solver Prototype and Independent Validator

Implemented SciPy linear and mixed-integer solving, OR-Tools assignment solving,
structured statuses, metadata, and independent validation.

Completion evidence:

- `src/ple_optimization/solver.py`
- `src/ple_optimization/cp_sat.py`
- `src/ple_optimization/validator.py`

## M3: Robustness Testing

Automated tests cover feasible, infeasible, unbounded, invalid, boundary,
domain, numerical, assignment, and integration cases.

Run:

```bash
.venv/bin/python -m pytest
```

## M4: Benchmark and Handover

Run:

```bash
.venv/bin/python benchmarks/run_benchmarks.py
```

Results are written to `benchmarks/benchmark-results.json`.

Integration work can use `IntegrationAdapter.solve(request)`. Team infrastructure
must preserve the result status and independent-validation fields.
