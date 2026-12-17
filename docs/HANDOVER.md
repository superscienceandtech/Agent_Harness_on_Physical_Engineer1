# Constraint Optimization Handover

## Module boundary

Use `IntegrationAdapter.solve(request)` for dictionary input or construct
`OptimizationModel` objects and call `OptimizationEngine.solve(model)`.

OR-Tools helpers are available for:

- `solve_assignment(costs)`
- `solve_resource_allocation(values, weights, capacity)`
- `solve_single_machine_schedule(durations, deadlines)`

## Result contract

Every result includes status, variables, objective, solver metadata, runtime,
parameters, diagnostics, error text, and independent validation evidence.

## Status behavior

- `OPTIMAL`: solver proved an optimum and independent validation passed.
- `FEASIBLE`: solver found a solution and independent validation passed.
- `INFEASIBLE`: no feasible solution exists for the submitted model.
- `UNBOUNDED`: the objective has no finite optimum.
- `TIMEOUT`: solver stopped at the configured limit.
- `INVALID_INPUT`: input or model structure is invalid.
- `UNKNOWN`: solver result is unknown or a candidate failed safety checks.
- `ERROR`: the solver or module raised an execution exception.

## Team integration requirements

The harness must:

- Preserve status as a separate field.
- Never convert timeout or infeasibility to success.
- Preserve independent validation evidence.
- Supply engineering formulas and limits separately.
- Map units before constructing the optimization model.

The repository does not contain a separate team agent or harness package.
`IntegrationAdapter.solve(request)` is therefore the available harness boundary:
it accepts the existing linear model dictionary contract and routes supported
CP-SAT dictionaries in the same JSON-serializable result shape.

## Known limitations

- No official PLE formulas or hidden task formats are implemented.
- Generic linear continuous and mixed-integer models use SciPy.
- CP-SAT helpers support assignment, 0/1 allocation, and one-machine scheduling.
- Direct engineering validation must use authorized formulas supplied by the team.

## Stable dictionary request
`IntegrationAdapter.solve(request)` accepts:

- `name`: non-empty model name.
- `variables`: mapping of variable names to domain, lower-bound, and upper-bound values.
- `constraints`: list of named constraints with coefficients, sense, and RHS.
- `objective`: coefficients, sense, and optional constant.
- `timeout_seconds`: optional solver timeout.
- `parameters`: optional solver-specific parameters.

CP-SAT problem routing uses `problem_type`:

- `assignment` with `costs`.
- `resource_allocation` with `values`, `weights`, and `capacity`.
- `schedule` or `single_machine_schedule` with `durations` and optional
  `deadlines`.

`problem_type` defaults to `linear`. Method or request `timeout_seconds`
overrides apply to both the SciPy and CP-SAT paths.

Malformed structure is returned as `INVALID_INPUT`. Unexpected exceptions are
returned as `ERROR`. Timeout and parameter overrides do not change the result
to success.
