# Constraint Optimization Engineer - Role Scope

## Project objective

Provide a reusable Python optimization module for the PLE engineering agent.
The module translates structured models into SciPy or OR-Tools solver calls,
independently validates candidate solutions, and returns explicit failure states.

## In scope

- Linear and mixed-integer optimization through SciPy.
- Assignment and one-to-one allocation through OR-Tools CP-SAT.
- Constraint modeling for continuous and integer variables.
- Independent variable, constraint, tolerance, and objective validation.
- Invalid input, infeasible, unbounded, timeout, unknown, and error handling.
- pytest unit and integration tests.
- Reproducible synthetic benchmarks.
- Adapter documentation for team integration.

## Out of scope

- Official PLE hidden tasks or data.
- Official engineering formulas, properties, limits, or safety factors.
- Complete agent planning and workflow control.
- User interface or backend deployment.
- Physical-correctness claims without authorized engineering formulas.

## Inputs

The main agent supplies a structured model containing:

- Model name.
- Named decision variables and domains.
- Lower and upper bounds.
- Constraints with coefficients, sense, and right-hand side.
- Objective coefficients, sense, and constant.
- Optional solver parameters and timeout.

## Outputs

Every call returns a JSON-serializable result containing:

- Status: `OPTIMAL`, `FEASIBLE`, `INFEASIBLE`, `UNBOUNDED`, `UNKNOWN`,
  `TIMEOUT`, `INVALID_INPUT`, or `ERROR`.
- Candidate variables.
- Independently recalculated objective value.
- Solver name and version.
- Runtime and parameters.
- Diagnostics and error information.
- Independent validation evidence.

No `OPTIMAL` or `FEASIBLE` result is returned unless independent validation passes.

## Dependencies

- Planning Engineer: problem decomposition and structured model request.
- Backend Engineer: JSON or function adapter and timeout enforcement.
- Team Lead: authorized engineering formulas and priorities.
- Engineering specialists: units, bounds, tolerances, and physical limits.

## Collaboration boundaries

This role owns mathematical formulation interfaces, solver execution,
independent validation, optimization tests, benchmarks, and handover evidence.
It does not decide the overall agent workflow or create an engineering domain
formula library without assigned domain support.
