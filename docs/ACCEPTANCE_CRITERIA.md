# Constraint Optimization Engineer - Acceptance Criteria

## Formulations

PASS when every model identifies variables, domains, constraints, parameters,
objective sense, and objective coefficients.

## Solver interface

PASS when the result distinguishes all required statuses and records solver,
version, parameters, runtime, diagnostics, and errors where applicable.

## Independent validation

PASS when no successful result is returned until domains, all hard constraints,
and the objective are checked independently.

## Infeasibility and failure handling

PASS when infeasible, unbounded, timeout, invalid-input, unknown, and error
states never return `OPTIMAL` or `FEASIBLE`.

## Automated tests

PASS when normal, optimal, infeasible, invalid, boundary, tolerance,
assignment, and integration cases execute successfully under pytest.

## Benchmarks

PASS when the benchmark script produces actual measured results in
`benchmarks/benchmark-results.json`. Benchmarks must not claim hidden PLE
coverage.

## Documentation

PASS when usage, dependencies, limitations, synthetic examples, integration,
and handover evidence are documented.
