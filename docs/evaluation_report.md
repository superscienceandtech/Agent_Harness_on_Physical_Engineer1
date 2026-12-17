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
both schedulers on the same independent, chain, and three-layer DAGs. It
confirms identical task orders, warms each scheduler three times, alternates
measurement order, and records 15 measurements per scheduler and case. The
table shows medians and the reference/heap ratio from the latest local run:

| DAG shape | Tasks | Heap median | Heap p25–p75 | Reference median | Reference / heap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Independent | 100 | 255.20 µs | 250.90–289.50 µs | 307.70 µs | 1.21× |
| Independent | 500 | 1,283.70 µs | 1,272.90–1,296.60 µs | 2,922.80 µs | 2.28× |
| Independent | 1,500 | 4,247.40 µs | 3,978.10–4,477.50 µs | 19,380.40 µs | 4.56× |
| Chain | 100 | 258.90 µs | 258.10–259.20 µs | 259.50 µs | 1.00× |
| Chain | 500 | 1,304.20 µs | 1,301.30–1,310.00 µs | 1,310.50 µs | 1.00× |
| Chain | 1,500 | 4,026.80 µs | 3,995.00–4,037.30 µs | 4,317.80 µs | 1.07× |
| Three-layer | 100 | 267.60 µs | 266.60–268.20 µs | 290.20 µs | 1.08× |
| Three-layer | 500 | 1,378.60 µs | 1,366.30–1,394.90 µs | 2,214.00 µs | 1.61× |
| Three-layer | 1,500 | 6,443.70 µs | 5,260.30–7,809.70 µs | 15,728.40 µs | 2.44× |

This run used CPython 3.15.3 on 64-bit Windows 11. The reference recreates
the prior queue strategy; it is not a captured production binary or an
independent planner. These are planner-only measurements on one machine, not
end-to-end runtime latency. The raw report records environment, timestamp,
graph shape, repeat counts, medians, and percentile ranges in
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
- The sorted-list comparison is a local reference baseline, not a recorded
  pre-change production measurement or an independent planner comparison.
- Latency values are single-machine microbenchmarks and do not establish
  end-to-end performance improvement.
- No project runtime or verifier implementation was present for end-to-end
  integration or profiling.
- The injected missing-edge case is one observed failure mode; more evaluation
  is needed before calling it a high-frequency failure.
