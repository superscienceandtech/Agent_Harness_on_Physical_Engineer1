# Planner evaluation report

## Scope and method

The planner was evaluated on three small Blocks-World problems from the IPC 2000
`blocks-strips-typed` collection. The repository provides the IPC instances,
and its domain description defines `pick-up`, `put-down`, `stack`, and `unstack`
preconditions and effects. The evaluation translates each problem into explicit
action subtasks and prerequisite edges; it does not parse PDDL or claim to solve
the whole IPC benchmark suite.

For each case, the generated plan is applied to a local simulator of those four
operators. A case passes only when all actions are applicable and the goal
relations hold at the end. Planner latency is the median of 50 calls to
`build_plan` on the same task graph, measured with `perf_counter_ns`; it
excludes action simulation, verifier time, and runtime/tool overhead.

## Results

| Case | Steps | Actions applicable | Goal reached | Median planner latency |
| --- | ---: | --- | --- | ---: |
| IPC 2000 Blocks instance 1 | 6 | Yes | Yes | 38.95 µs |
| IPC 2000 Blocks instance 3 | 8 | Yes | Yes | 49.20 µs |
| IPC 2000 Blocks instance 2 | 12 | Yes | Yes | 71.20 µs |

An intentionally corrupted instance omitted the `pick-up B` prerequisite from
`stack B on A`. The planner produced the graph-consistent but semantically
invalid order, and the action simulator rejected it because the stack
precondition was false. Adding the missing edge fixed the order and the goal was
reached. This demonstrates that dependency-graph validation cannot infer
domain-specific preconditions by itself; a domain verifier is needed.

The machine-readable run is in `reports/public_task_evaluation.json`.

## Scheduler scaling comparison

The previous sorted-list ready queue (`pop(0)` plus a full re-sort after each
step) was replaced with a min-heap keyed by task ID. A comparison harness runs
both schedulers on the same independent-task graphs and confirms identical
orders before timing. Across 11 runs, median planner time was:

| Independent tasks | Heap | Sorted-list reference | Reference / heap |
| ---: | ---: | ---: | ---: |
| 100 | 422.20 µs | 500.30 µs | 1.18× |
| 500 | 1,599.30 µs | 3,502.80 µs | 2.19× |
| 1,500 | 4,752.10 µs | 22,316.50 µs | 4.70× |

These figures compare the current implementation with the immediately prior
queue strategy on one local machine; they are not a comparison with another
planner or a runtime-level latency result. The raw run is
`reports/scaling_profile.json`.

## Regression coverage

Twenty-three standard-library `unittest` cases cover stable ordering for reordered
inputs, duplicate and unknown IDs, mixed goals, cycles, completion criteria,
attempt bounds, repeat-state detection, public task plans, and invalid-plan
repair, runtime callback success/failure/recovery, and JSON plan round-trips and
validation for goal requests, plans and verifier messages, state-aware runtime
loop detection, and the end-to-end JSON service facade.
Command:

```powershell
python -m unittest discover -s tests -v
python evaluations/run_public_cases.py
python evaluations/profile_scaling.py
```

## Limits on conclusions

- These are three manually translated instances from one public domain, not a
  full PDDL benchmark run.
- The local action simulator covers only the four Blocks-STRIPS operators used
  by these cases.
- The latency values are single-machine microbenchmarks with no prior baseline;
  they do not establish a performance improvement.
- No project runtime or verifier implementation was present for end-to-end
  integration or profiling.
- The injected missing-edge case is one observed failure mode; more evaluation
  is needed before calling it a high-frequency failure.
