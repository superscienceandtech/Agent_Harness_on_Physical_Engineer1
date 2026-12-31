"""Google OR-Tools constraint-programming helpers."""

from __future__ import annotations

from time import perf_counter

from ortools.sat.python import cp_model

from .result import SolverResult, SolverStatus
from .solver import ortools_version
from .numeric import (
    CP_SAT_INT_MAX,
    decimal_places_and_scaled_ints,
    finite_number,
    positive_timeout,
    scale_aware_tolerance,
)


def _invalid_result(error: str, timeout_seconds: float | None = None) -> SolverResult:
    parameters = (
        {"max_time_in_seconds": timeout_seconds}
        if timeout_seconds is not None
        else {}
    )
    return SolverResult(
        status=SolverStatus.INVALID_INPUT,
        solver_name="OR-Tools CP-SAT",
        solver_version=ortools_version(),
        parameters=parameters,
        error=error,
    )


def _validated_timeout(timeout_seconds: object) -> float:
    return positive_timeout(timeout_seconds)


def _sum_fits(values: list[int], field_name: str) -> None:
    total = sum(abs(value) for value in values)
    if total > CP_SAT_INT_MAX:
        raise ValueError(f"{field_name} sum is too large for CP-SAT integer domains")


def _map_cp_status(
    status: int,
    solver: cp_model.CpSolver,
    timeout_seconds: float,
) -> SolverStatus:
    if status == cp_model.OPTIMAL:
        return SolverStatus.OPTIMAL
    if status == cp_model.FEASIBLE:
        return SolverStatus.FEASIBLE
    if status == cp_model.INFEASIBLE:
        return SolverStatus.INFEASIBLE
    if status == cp_model.MODEL_INVALID:
        return SolverStatus.INVALID_INPUT
    if status == cp_model.UNKNOWN:
        wall_time = solver.wall_time
        elapsed = wall_time() if callable(wall_time) else float(wall_time)
        if elapsed >= timeout_seconds * 0.95:
            return SolverStatus.TIMEOUT
        return SolverStatus.UNKNOWN
    return SolverStatus.UNKNOWN


def _solver_error_result(
    exc: Exception,
    timeout_seconds: float,
    started: float,
) -> SolverResult:
    return SolverResult(
        status=SolverStatus.ERROR,
        runtime_seconds=perf_counter() - started,
        solver_name="OR-Tools CP-SAT",
        solver_version=ortools_version(),
        parameters={"max_time_in_seconds": timeout_seconds},
        error=f"{type(exc).__name__}: {exc}",
    )


def solve_assignment(
    costs: list[list[float]],
    *,
    timeout_seconds: float = 30.0,
) -> SolverResult:
    """Assign each row to exactly one column at minimum cost.

    All costs must be finite, non-negative numbers. This helper intentionally
    remains separate from engineering formulas and is suitable for synthetic
    assignment, machine, and worker allocation examples.
    """
    try:
        timeout_seconds = _validated_timeout(timeout_seconds)
    except ValueError as exc:
        return _invalid_result(str(exc))
    if not isinstance(costs, list) or not costs or not isinstance(costs[0], list) or not costs[0]:
        return SolverResult(
            status=SolverStatus.INVALID_INPUT,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            error="Cost matrix must be non-empty",
        )
    if any(not isinstance(row, list) or len(row) != len(costs[0]) for row in costs):
        return SolverResult(
            status=SolverStatus.INVALID_INPUT,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            error="Cost matrix must be rectangular",
        )
    if len(costs) != len(costs[0]):
        return SolverResult(
            status=SolverStatus.INVALID_INPUT,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            error="Assignment requires a square cost matrix",
        )
    for row in costs:
        for cost in row:
            try:
                numeric_cost = finite_number(cost, "Assignment cost")
            except ValueError as exc:
                return _invalid_result(str(exc), timeout_seconds)
            if numeric_cost < 0:
                return _invalid_result("Costs must be non-negative", timeout_seconds)

    try:
        flat_costs = [cost for row in costs for cost in row]
        integer_flat, scale = decimal_places_and_scaled_ints(
            flat_costs,
            "Assignment cost",
        )
        integer_costs = [
            integer_flat[row * len(costs[0]): (row + 1) * len(costs[0])]
            for row in range(len(costs))
        ]
        selected_bound = len(costs) * max(
            (max(row) for row in integer_costs),
            default=0,
        )
        if selected_bound > CP_SAT_INT_MAX:
            raise ValueError(
                "Assignment objective is too large for CP-SAT integer domains"
            )
    except ValueError as exc:
        return _invalid_result(str(exc), timeout_seconds)
    model = cp_model.CpModel()
    assignments: dict[tuple[int, int], cp_model.IntVar] = {}
    for worker in range(len(costs)):
        for job in range(len(costs[0])):
            assignments[worker, job] = model.new_bool_var(f"x_{worker}_{job}")

    for worker in range(len(costs)):
        model.add(sum(assignments[worker, job] for job in range(len(costs[0]))) == 1)
    for job in range(len(costs[0])):
        model.add(sum(assignments[worker, job] for worker in range(len(costs))) == 1)

    model.minimize(
        sum(
            integer_costs[worker][job] * assignments[worker, job]
            for worker in range(len(costs))
            for job in range(len(costs[0]))
        )
    )

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = timeout_seconds
    started = perf_counter()
    try:
        status = solver.solve(model)
    except Exception as exc:
        return _solver_error_result(exc, timeout_seconds, started)
    runtime = perf_counter() - started
    parameters = {"max_time_in_seconds": timeout_seconds}
    result_status = _map_cp_status(status, solver, timeout_seconds)

    if result_status not in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE):
        return SolverResult(
            status=result_status,
            runtime_seconds=runtime,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            parameters=parameters,
            diagnostics={"cp_sat_status": solver.status_name(status)},
            error=(
                "CP-SAT reported MODEL_INVALID"
                if result_status == SolverStatus.INVALID_INPUT
                else None
            ),
        )

    variables: dict[str, float] = {}
    selected: list[tuple[int, int]] = []
    objective_scaled = 0
    for (worker, job), variable in assignments.items():
        value = float(solver.value(variable))
        variables[f"x_{worker}_{job}"] = value
        if value == 1.0:
            selected.append((worker, job))
            objective_scaled += integer_costs[worker][job]

    selected_rows = [sum(1 for worker, job in selected if worker == row) for row in range(len(costs))]
    selected_columns = [
        sum(1 for worker, job in selected if job == column)
        for column in range(len(costs[0]))
    ]
    if selected_rows != [1] * len(costs) or selected_columns != [1] * len(costs[0]):
        return SolverResult(
            status=SolverStatus.UNKNOWN,
            variables=variables,
            objective_value=objective_scaled / scale,
            runtime_seconds=runtime,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            parameters=parameters,
            error="Independent assignment constraint validation failed",
        )

    independently_recalculated = sum(
        float(costs[worker][job]) for worker, job in selected
    )
    scaled_objective = objective_scaled / scale
    if abs(independently_recalculated - scaled_objective) > scale_aware_tolerance(
        1e-9,
        independently_recalculated,
        scaled_objective,
    ):
        return SolverResult(
            status=SolverStatus.UNKNOWN,
            variables=variables,
            objective_value=objective_scaled / scale,
            runtime_seconds=runtime,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            parameters=parameters,
            error="Independent objective check failed",
        )

    return SolverResult(
        status=result_status,
        variables=variables,
        objective_value=independently_recalculated,
        runtime_seconds=runtime,
        solver_name="OR-Tools CP-SAT",
        solver_version=ortools_version(),
        parameters=parameters,
        diagnostics={"cp_sat_status": solver.status_name(status), "selected": selected},
        independent_validation={
            "valid": True,
            "objective_value": independently_recalculated,
        },
    )


def solve_resource_allocation(
    values: list[float],
    weights: list[float],
    capacity: float,
    *,
    timeout_seconds: float = 30.0,
) -> SolverResult:
    """Solve a 0/1 knapsack-style resource allocation problem."""
    try:
        timeout_seconds = _validated_timeout(timeout_seconds)
    except ValueError as exc:
        return _invalid_result(str(exc))
    if (
        not isinstance(values, list)
        or not isinstance(weights, list)
        or not values
        or len(values) != len(weights)
    ):
        return SolverResult(
            status=SolverStatus.INVALID_INPUT,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            error="Values and weights must be non-empty and have equal lengths",
        )
    try:
        numeric_capacity = finite_number(capacity, "Capacity")
    except ValueError as exc:
        return _invalid_result(str(exc), timeout_seconds)
    if numeric_capacity < 0:
        return _invalid_result("Capacity must be non-negative", timeout_seconds)

    for number, field_name in (
        *[(value, "Value") for value in values],
        *[(weight, "Weight") for weight in weights],
    ):
        try:
            numeric_number = finite_number(number, field_name)
        except ValueError as exc:
            return _invalid_result(str(exc), timeout_seconds)
        if numeric_number < 0:
            return _invalid_result(f"{field_name} must be non-negative", timeout_seconds)

    try:
        integer_values, _ = decimal_places_and_scaled_ints(
            values,
            "Resource value",
        )
        combined_weight_values = weights + [capacity]
        integer_weights_and_capacity, _ = decimal_places_and_scaled_ints(
            combined_weight_values,
            "Resource weight or capacity",
        )
        integer_weights = integer_weights_and_capacity[:-1]
        integer_capacity = integer_weights_and_capacity[-1]
        _sum_fits(integer_values, "Resource objective")
        _sum_fits(integer_weights, "Resource weight sum")
        if integer_capacity < 0:
            raise ValueError("Capacity must be non-negative")
    except ValueError as exc:
        return _invalid_result(str(exc), timeout_seconds)

    model = cp_model.CpModel()
    selected = [model.new_bool_var(f"item_{index}") for index in range(len(values))]
    model.add(
        sum(integer_weights[index] * selected[index] for index in range(len(values)))
        <= integer_capacity
    )
    model.maximize(
        sum(integer_values[index] * selected[index] for index in range(len(values)))
    )

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = timeout_seconds
    started = perf_counter()
    try:
        status = solver.solve(model)
    except Exception as exc:
        return _solver_error_result(exc, timeout_seconds, started)
    runtime = perf_counter() - started
    result_status = _map_cp_status(status, solver, timeout_seconds)

    if result_status not in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE):
        return SolverResult(
            status=result_status,
            runtime_seconds=runtime,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            parameters={"max_time_in_seconds": timeout_seconds},
            diagnostics={"cp_sat_status": solver.status_name(status)},
            error=(
                "CP-SAT reported MODEL_INVALID"
                if result_status == SolverStatus.INVALID_INPUT
                else None
            ),
        )

    variables = {
        f"item_{index}": float(solver.value(variable))
        for index, variable in enumerate(selected)
    }
    if any(value not in (0.0, 1.0) for value in variables.values()):
        return SolverResult(
            status=SolverStatus.UNKNOWN,
            variables=variables,
            runtime_seconds=runtime,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            parameters={"max_time_in_seconds": timeout_seconds},
            error="Independent binary variable validation failed",
        )
    used_weight = sum(
        float(weights[index]) * variables[f"item_{index}"]
        for index in range(len(weights))
    )
    objective_value = sum(
        float(values[index]) * variables[f"item_{index}"]
        for index in range(len(values))
    )
    if used_weight > float(capacity) + scale_aware_tolerance(
        1e-9,
        used_weight,
        capacity,
    ):
        return SolverResult(
            status=SolverStatus.UNKNOWN,
            variables=variables,
            objective_value=objective_value,
            runtime_seconds=runtime,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            error="Independent resource capacity validation failed",
        )
    return SolverResult(
        status=result_status,
        variables=variables,
        objective_value=objective_value,
        runtime_seconds=runtime,
        solver_name="OR-Tools CP-SAT",
        solver_version=ortools_version(),
        parameters={"max_time_in_seconds": timeout_seconds},
        diagnostics={"cp_sat_status": solver.status_name(status)},
        independent_validation={
            "valid": True,
            "used_weight": used_weight,
            "capacity": float(capacity),
            "objective_value": objective_value,
        },
    )


def solve_single_machine_schedule(
    durations: list[int],
    deadlines: list[int] | None = None,
    *,
    timeout_seconds: float = 30.0,
) -> SolverResult:
    """Schedule integer-length tasks on one machine, minimizing makespan."""
    try:
        timeout_seconds = _validated_timeout(timeout_seconds)
    except ValueError as exc:
        return _invalid_result(str(exc))
    if not isinstance(durations, list) or not durations:
        return SolverResult(
            status=SolverStatus.INVALID_INPUT,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            error="Duration list must be non-empty",
        )
    if any(not isinstance(value, int) or isinstance(value, bool) or value <= 0 for value in durations):
        return SolverResult(
            status=SolverStatus.INVALID_INPUT,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            error="Every duration must be a positive integer",
        )
    if any(value > CP_SAT_INT_MAX for value in durations):
        return _invalid_result(
            "Schedule duration is too large for CP-SAT integer domains",
            timeout_seconds,
        )
    if (
        deadlines is not None
        and (
            not isinstance(deadlines, list)
            or len(deadlines) != len(durations)
        )
    ):
        return SolverResult(
            status=SolverStatus.INVALID_INPUT,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            error="Deadline list must match duration list",
        )
    horizon = sum(durations)
    if horizon > CP_SAT_INT_MAX:
        return _invalid_result(
            "Schedule horizon is too large for CP-SAT integer domains",
            timeout_seconds,
        )
    model = cp_model.CpModel()
    starts = [model.new_int_var(0, horizon, f"start_{index}") for index in range(len(durations))]
    ends = [model.new_int_var(0, horizon, f"end_{index}") for index in range(len(durations))]
    intervals = [
        model.new_interval_var(
            starts[index],
            durations[index],
            ends[index],
            f"task_{index}",
        )
        for index in range(len(durations))
    ]
    model.add_no_overlap(intervals)
    if deadlines is not None:
        for index, deadline in enumerate(deadlines):
            if not isinstance(deadline, int) or isinstance(deadline, bool) or deadline < 0:
                return SolverResult(
                    status=SolverStatus.INVALID_INPUT,
                    solver_name="OR-Tools CP-SAT",
                    solver_version=ortools_version(),
                    error="Every deadline must be a non-negative integer",
                )
            if deadline > CP_SAT_INT_MAX:
                return _invalid_result(
                    "Schedule deadline is too large for CP-SAT integer domains",
                    timeout_seconds,
                )
            model.add(ends[index] <= deadline)

    makespan = model.new_int_var(0, horizon, "makespan")
    model.add_max_equality(makespan, ends)
    model.minimize(makespan)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = timeout_seconds
    started = perf_counter()
    try:
        status = solver.solve(model)
    except Exception as exc:
        return _solver_error_result(exc, timeout_seconds, started)
    runtime = perf_counter() - started
    result_status = _map_cp_status(status, solver, timeout_seconds)

    if result_status not in (SolverStatus.OPTIMAL, SolverStatus.FEASIBLE):
        return SolverResult(
            status=result_status,
            runtime_seconds=runtime,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            parameters={"max_time_in_seconds": timeout_seconds},
            diagnostics={"cp_sat_status": solver.status_name(status)},
            error=(
                "CP-SAT reported MODEL_INVALID"
                if result_status == SolverStatus.INVALID_INPUT
                else None
            ),
        )

    variables: dict[str, float] = {}
    selected_ends: list[int] = []
    for index in range(len(durations)):
        start_value = solver.value(starts[index])
        end_value = solver.value(ends[index])
        variables[f"start_{index}"] = float(start_value)
        variables[f"end_{index}"] = float(end_value)
        selected_ends.append(end_value)
        if end_value - start_value != durations[index]:
            return SolverResult(
                status=SolverStatus.UNKNOWN,
                variables=variables,
                solver_name="OR-Tools CP-SAT",
                solver_version=ortools_version(),
                error="Independent task duration validation failed",
            )
    if deadlines is not None and any(
        selected_ends[index] > deadlines[index] for index in range(len(durations))
    ):
        return SolverResult(
            status=SolverStatus.UNKNOWN,
            variables=variables,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools_version(),
            error="Independent deadline validation failed",
        )
    for first in range(len(durations)):
        first_start = int(variables[f"start_{first}"])
        first_end = int(variables[f"end_{first}"])
        for second in range(first + 1, len(durations)):
            second_start = int(variables[f"start_{second}"])
            second_end = int(variables[f"end_{second}"])
            if first_start < second_end and second_start < first_end:
                return SolverResult(
                    status=SolverStatus.UNKNOWN,
                    variables=variables,
                    solver_name="OR-Tools CP-SAT",
                    solver_version=ortools_version(),
                    error="Independent no-overlap validation failed",
                )

    objective_value = float(max(selected_ends))
    return SolverResult(
        status=result_status,
        variables=variables,
        objective_value=objective_value,
        runtime_seconds=runtime,
        solver_name="OR-Tools CP-SAT",
        solver_version=ortools_version(),
        parameters={"max_time_in_seconds": timeout_seconds},
        diagnostics={"cp_sat_status": solver.status_name(status)},
        independent_validation={
            "valid": True,
            "objective_value": objective_value,
        },
    )
