# Optimization Evaluation Report

## Scope

All benchmark results below are synthetic development examples. They are not
authorized PLE competition tasks and do not represent official hidden tests.

## Environment

- Operating system: Linux.
- Python: 3.12.3.
- SciPy: 1.16.1.
- OR-Tools: 9.14.6206.
- NumPy: 2.3.5.
- pytest: 9.0.2.

## Reproducible benchmark command

```bash
.venv/bin/python benchmarks/run_benchmarks.py
```

Actual machine results are saved in `benchmarks/benchmark-results.json`.

## Example categories

1. Continuous linear beam-selection example.
2. Infeasible constraint example.
3. One-to-one assignment example.
4. 0/1 resource allocation example.
5. Single-machine scheduling example.

## Evidence

Successful and infeasible cases must be distinguished using solver status,
runtime, objective value, and independent validation fields in the JSON result.

The implementation has also been audited for status mapping, finite numerical
input, binary domains, independent objective checks, CP-SAT unknown states,
adapter invalid-input handling, and schedule overlap.
