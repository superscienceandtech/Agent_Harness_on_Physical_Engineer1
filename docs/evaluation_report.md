# Planner evaluation report

## Scope and method

The planner was evaluated on five Blocks-World problems from the IPC 2000
`blocks-strips-typed` collection. The repository provides the IPC instances,
and its domain description defines `pick-up`, `put-down`, `stack`, and `unstack`
preconditions and effects. The evaluation translates each problem into explicit
action subtasks and prerequisite edges; it does not parse PDDL or claim to solve
the whole IPC benchmark suite.

For each case, the generated plan is applied to a local simulator of those four
operators. A case passes only when all actions are applicable and the goal
relations hold at the end. Planner latency is the median of 50 calls to
`build_plan` on the same task graph, measured with `perf_counter_ns`; it
excludes action simulation, verifier time, and runtime/tool overhead. The
plan is also rebuilt for 20 rotations of its task input; reproducibility passes
when every generated task order matches the initial plan.
For an independent plan-quality baseline, a breadth-first search explores the
same four action operators and returns a shortest plan for each small instance.
The search records canonical `on`, `on-table`, `clear`, and `holding` state.

## Results

| Case | Planner steps | BFS shortest steps | Extra steps | Actions applicable | Goal reached | Order reproducible (20 input rotations) | Median planner latency |
| --- | ---: | ---: | --- | --- | --- | --- | ---: |
| IPC 2000 Blocks instance 1 | 6 | 6 | 0 | Yes | Yes | Yes | 26.10 µs |
| IPC 2000 Blocks instance 3 | 6 | 6 | 0 | Yes | Yes | Yes | 20.20 µs |
| IPC 2000 Blocks instance 2 | 10 | 10 | 0 | Yes | Yes | Yes | 28.75 µs |
| IPC 2000 Blocks instance 4 | 12 | 12 | 0 | Yes | Yes | Yes | 33.80 µs |
| IPC 2000 Blocks instance 5 | 10 | 10 | 0 | Yes | Yes | Yes | 37.80 µs |

The BFS comparison exposed two avoidable actions in each earlier hand-authored
sequence for instances 2–5: a block was put down and later picked up before it
could be stacked onto its target. Those steps were removed. The final task plans
match the BFS shortest action count on all five cases; this result is limited to
these small manually decomposed Blocks problems.

An intentionally corrupted instance omitted the `pick-up B` prerequisite from
`stack B on A`. The planner produced the graph-consistent but semantically
invalid order, and the action simulator rejected it because the stack
precondition was false. Adding the missing edge and replanning through
`BoundedReplanner` fixed the order and reached the goal. The same state
fingerprint was rejected on a second replan request, and a third attempt at the
same task was rejected at the configured two-attempt limit. This demonstrates
that dependency-graph validation cannot infer domain-specific preconditions by
itself; a domain verifier is needed. These guard results cover this injected
fault only and do not establish real-world fault frequency.

## Additional domain: IPC 1998 Logistics

To check a second domain, two manually translated instances from the IPC 1998
Logistics STRIPS collection were evaluated against the six public operators:
load/unload truck, load/unload airplane, drive truck, and fly airplane. All 13
and 25 planned actions passed the local precondition/effect simulator, and all
three package goals in each instance were reached. Each task order stayed
identical across 20 input rotations. No shortest-plan baseline was measured for
Logistics, so these are valid plans, not claims of optimality.

| Case | Steps | Actions applicable | Goal reached | Order reproducible (20 input rotations) | Median planner latency |
| --- | ---: | --- | --- | --- | ---: |
| IPC 1998 Logistics instance 1 | 13 | Yes | Yes | Yes | 39.60 µs |
| IPC 1998 Logistics instance 2 | 25 | Yes | Yes | Yes | 66.50 µs |

A fault-injection check attempted to drive `truck1` from `city1-1` to
`city2-1` while declaring the drive to be within `city1`. The simulator rejected
the action because the destination is in a different city; a valid drive from
`city1-1` to `city1-2` was accepted. This checks one local operator guard and
does not replace the project's missing runtime/verifier integration.

Machine-readable outputs are in `reports/public_task_evaluation.json` and
`reports/logistics_public_evaluation.json`.

## Scheduler scaling comparison

The previous sorted-list ready queue (`pop(0)` plus a full re-sort after each
step) was replaced with a min-heap keyed by task ID. A comparison harness runs
both schedulers on the same independent, chain, and three-layer DAGs. It
confirms identical task orders, warms each scheduler three times, alternates
measurement order, and records 15 measurements per scheduler and case. The
table shows medians and the reference/heap ratio from the latest local run:

| DAG shape | Tasks | Heap median | Heap p25–p75 | Reference median | Reference / heap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Independent | 100 | 251.10 µs | 249.40–265.00 µs | 309.70 µs | 1.23× |
| Independent | 500 | 1,386.60 µs | 1,276.90–1,769.60 µs | 3,017.60 µs | 2.18× |
| Independent | 1,500 | 4,613.40 µs | 4,167.50–5,119.30 µs | 20,375.30 µs | 4.42× |
| Chain | 100 | 265.90 µs | 260.50–284.00 µs | 273.90 µs | 1.03× |
| Chain | 500 | 1,301.10 µs | 1,298.50–1,339.30 µs | 1,301.50 µs | 1.00× |
| Chain | 1,500 | 4,055.00 µs | 4,028.40–4,330.90 µs | 4,338.80 µs | 1.07× |
| Three-layer | 100 | 281.40 µs | 274.20–311.10 µs | 308.10 µs | 1.08× |
| Three-layer | 500 | 1,373.60 µs | 1,368.10–1,376.90 µs | 2,214.70 µs | 1.61× |
| Three-layer | 1,500 | 4,211.50 µs | 4,199.50–4,250.50 µs | 12,805.80 µs | 3.04× |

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

- These are five manually translated instances from one public domain, not a
  full PDDL benchmark run.
- The local action simulator covers only the four Blocks-STRIPS operators used
  by these cases.
- BFS independently searches the state space but uses the same local action
  transition code; it is not a separate PDDL parser or implementation.
- The sorted-list comparison is a local reference baseline, not a recorded
  pre-change production measurement or an independent planner comparison.
- Latency values are single-machine microbenchmarks and do not establish
  end-to-end performance improvement.
- No project runtime or verifier implementation was present for end-to-end
  integration or profiling.
- The injected missing-edge case is one observed failure mode; more evaluation
  is needed before calling it a high-frequency failure.

## Subsequent local component evidence

The earlier planner-only measurements above remain historical. A separate
local runtime/candidate-verifier workflow now covers the five Blocks and two
Logistics cases. `reports/component_profile.json` records step counts and
median/p95 wall time over 20 runs per case after three warmups. These timings
include local setup, checking, simulation and verification. They do not measure
a deployed host. See `docs/rini_final_handover.md` for reproduction commands.
