"""Central finite-number and numerical-tolerance helpers."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import math
from numbers import Real


MAX_DECIMAL_PLACES = 9
CP_SAT_INT_MAX = (1 << 63) - 1
MAX_SAFE_FLOAT_INTEGER = 1 << 53
HIGHS_MIN_FEASIBILITY_TOLERANCE = 1e-10
HIGHS_MAX_FEASIBILITY_TOLERANCE = 1e-1


def finite_number(value: object, field_name: str) -> int | float:
    """Return an exactly preserved integer or finite float."""
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be numeric")
    if isinstance(value, int):
        if abs(value) > MAX_SAFE_FLOAT_INTEGER:
            raise ValueError(
                f"{field_name} integer exceeds safely representable float precision"
            )
        return value
    if not isinstance(value, Real):
        raise ValueError(f"{field_name} must be numeric")
    converted = float(value)
    if not math.isfinite(converted):
        raise ValueError(f"{field_name} must be finite")
    return converted


def positive_timeout(value: object) -> float:
    """Validate and return a positive finite solver timeout."""
    timeout = finite_number(value, "Timeout")
    if timeout <= 0:
        raise ValueError("Timeout must be positive")
    return timeout


def validate_highs_feasibility_tolerance(value: object) -> float:
    """Validate a HiGHS feasibility tolerance for SciPy 1.16.1."""
    tolerance = float(finite_number(value, "Solver feasibility tolerance"))
    if tolerance < HIGHS_MIN_FEASIBILITY_TOLERANCE:
        raise ValueError(
            "Solver feasibility tolerance must be at least "
            f"{HIGHS_MIN_FEASIBILITY_TOLERANCE:g}"
        )
    if tolerance > HIGHS_MAX_FEASIBILITY_TOLERANCE:
        raise ValueError(
            "Solver feasibility tolerance must be at most "
            f"{HIGHS_MAX_FEASIBILITY_TOLERANCE:g}"
        )
    return tolerance


def scale_aware_tolerance(
    tolerance: float,
    *values: object,
) -> float:
    """
    Return a relative tolerance for objective consistency checks.

    This helper is not used for independent constraint acceptance: a constraint
    residual remains bounded by the configured independent absolute tolerance.
    """
    scale = 1.0
    for value in values:
        if isinstance(value, bool) or not isinstance(value, Real):
            continue
        magnitude = abs(float(value))
        if math.isfinite(magnitude):
            scale = max(scale, magnitude)
    return tolerance * scale


def decimal_places_and_scaled_ints(
    values: list[object],
    field_name: str,
) -> tuple[list[int], int]:
    """
    Convert finite decimal values to exact integers using one common scale.

    Values may contain at most 9 fractional decimal places. The 10^n scale
    preserves decimal text exactly for input values represented by Python
    floats. Values with finer precision are rejected instead of rounded.
    """
    decimals: list[Decimal] = []
    for value in values:
        numeric = finite_number(value, field_name)
        try:
            decimal = Decimal(str(numeric)).normalize()
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"{field_name} must be a valid decimal number") from exc
        decimals.append(decimal)

    decimal_places = max(
        (max(0, -decimal.as_tuple().exponent) for decimal in decimals),
        default=0,
    )
    if decimal_places > MAX_DECIMAL_PLACES:
        raise ValueError(
            f"{field_name} has unsupported precision: "
            f"more than {MAX_DECIMAL_PLACES} decimal places"
        )

    scale = 10**decimal_places
    integers: list[int] = []
    for decimal in decimals:
        converted = decimal * scale
        if converted != converted.to_integral_value():
            raise ValueError(
                f"{field_name} cannot be represented exactly with scale 1e-{decimal_places}"
            )
        integer = int(converted)
        if abs(integer) > CP_SAT_INT_MAX:
            raise ValueError(f"{field_name} is too large for CP-SAT integer domains")
        integers.append(integer)
    return integers, scale
