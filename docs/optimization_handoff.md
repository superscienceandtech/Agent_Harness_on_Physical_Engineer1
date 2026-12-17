# Planner to optimization handoff

This note maps Rini's planner contract to the current optimization module in
`Agent_Harness_on_Physical_Engineer1`, branch `feature/optimization`. It is a
proposed host-side integration boundary; the planner package does not import
the optimization package or execute solver calls by itself.

## Request shape

The host should associate a structured model request with a `TaskType.DECISION`
step, using a mapping keyed by the stable planner task ID. The current planner
task schema contains task descriptions and completion criteria, but does not
embed arbitrary solver payloads. Keeping the request in the host-side mapping
avoids changing the versioned planner JSON contract before the runtime owners
approve it.

The optimization adapter accepts a JSON-style dictionary with this shape:

```json
{
  "name": "allocate_resources",
  "variables": {
    "resource_a": {
      "domain": "continuous",
      "lower_bound": 0,
      "upper_bound": 10
    }
  },
  "constraints": [
    {
      "name": "minimum_output",
      "coefficients": {"resource_a": 1},
      "sense": ">=",
      "rhs": 3
    }
  ],
  "objective": {
    "coefficients": {"resource_a": 1},
    "sense": "min",
    "constant": 0
  },
  "timeout_seconds": 30
}
```

The request should use only authorized formulas, units, bounds, and priorities
supplied by the domain owners.

## Result acceptance

`IntegrationAdapter.solve(request)` returns a dictionary with a solver status,
candidate variables, objective value, runtime, diagnostics, and optional
independent validation evidence. A decision step should count as successful
only if:

1. `status` is `OPTIMAL` or `FEASIBLE`;
2. `independent_validation` is a dictionary; and
3. `independent_validation.valid` is exactly `true`.

All other statuses, missing validation evidence, or invalid input should fail
the step criteria. The runtime can then stop or request bounded replanning.
Solver errors must not be reported as successful decisions.

`src/optimization_handoff.py` implements this policy without importing the
optimization package. Its task-ID-to-request mapping and injected solver
callback can be used by the host now; `examples/optimization_handoff_demo.py`
shows the same boundary with mock results. `replace_request` lets a host-side
replan callback install a corrected request before the bounded planner retries
the same decision task.

For plans mixing actions and decisions, `PlannerRuntimeDispatcher` sends
`DECISION` tasks to the optimization handoff and sends other task types to
host-provided execution and verification callbacks. The mock example includes
an action, a decision, and a verification step in one dependency-ordered plan.

## Proposed host callback

The host can inject a mapping without adding a solver dependency to the planner:

```python
def execute(step):
    request = optimization_requests[step.task_id]
    return optimization_adapter.solve(request)


def verify(step, result):
    accepted = (
        result.get("status") in {"OPTIMAL", "FEASIBLE"}
        and isinstance(result.get("independent_validation"), dict)
        and result["independent_validation"].get("valid") is True
    )
    return {criterion: accepted for criterion in step.completion_criteria}
```

The runtime and optimization owners should confirm the result status policy,
timeouts, request mapping, and whether the planner should retain the full solver
result as an artifact before this boundary is wired into the team application.

## Environment requirement for live solver calls

The planner and mock handoff examples use only the Python standard library.
The current optimization module declares Python 3.11+ and pins NumPy 2.3.5,
SciPy 1.16.1, and OR-Tools 9.14.6206. These packages are not installed in
Rini's standalone planner environment. A host engineer should add the approved
optimization package to the host's isolated environment before replacing the
mock solver callback; the local planner runner should remain dependency-free.
