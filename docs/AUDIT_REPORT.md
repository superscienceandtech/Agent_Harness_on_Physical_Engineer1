# Optimization Engine Audit Report

## Audit scope

The audit covered model construction, SciPy and OR-Tools status handling,
independent validation, objective recalculation, numerical domains,
integration adapter behavior, benchmarks, dependencies, and tests.

## Defects found and fixed

1. Binary variables did not independently reject values other than 0 or 1.
   Fixed in `validator.py` and regression-tested.

2. Model bounds and coefficients could contain NaN or infinity.
   Fixed finite-value checks in `model.py`.

3. Boolean values could be accepted as numeric bounds or coefficients.
   Fixed by rejecting boolean values.

4. SciPy status 4 was not distinguished from timeout.
   Fixed status mapping so it returns `UNKNOWN`; status 1 is timeout,
   status 2 is infeasible, and status 3 is unbounded.

5. User-supplied solver parameters could override the enforced time limit.
   Fixed reserved `time_limit` handling.

6. CP-SAT `UNKNOWN` status was guessed solely by elapsed wall time.
   Replaced with an explicit status mapper that distinguishes timeout,
   unknown, infeasible, optimal, feasible, and invalid model states.

7. CP-SAT solver exceptions could escape as uncaught exceptions.
   Added safe error conversion for assignment, allocation, and scheduling.

8. Assignment accepted only a rectangular-matrix check even though the
   implementation is a square one-to-one assignment.
   Rectangular matrices now return `INVALID_INPUT`.

9. Boolean assignment costs could be accepted.
   Fixed finite numeric and boolean validation.

10. Scheduling validation did not independently detect task overlap.
    Added pairwise no-overlap validation.

11. Resource allocation did not independently verify returned binary values.
    Added independent 0/1 validation.

12. Unexpected solution keys were ignored.
    Added independent validation rejection for extra keys.

13. Invalid dictionary adapter models were reported as generic `ERROR`.
    Fixed adapter mapping of parsing and model-construction failures to
    `INVALID_INPUT`.

14. Adapter timeout and parameters were not exposed as method options.
    Added optional method arguments and optional request fields.

## Tests added

Focused tests now cover:

- Binary values outside 0 and 1.
- Extra solution variables.
- Invalid and non-finite tolerances.
- Non-finite and boolean bounds.
- SciPy status 1, 2, 3, and 4 mapping.
- Assignment rectangular and boolean inputs.
- Invalid adapter domains and missing objectives.
- Adapter timeout overrides.

## Verification

- Complete pytest suite: 44 passed.
- Python syntax compilation: passed.
- Benchmark JSON syntax: passed.
- Benchmarks executed with the pinned local environment.
- No formatting or static-check runner was configured in the repository.
