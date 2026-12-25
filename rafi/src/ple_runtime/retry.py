"""Bounded exponential backoff. Retry only transient errors, and only on operations
that are safe to repeat (idempotent) or whose earlier outcome is known."""

from __future__ import annotations

import time
from collections.abc import Callable


class TransientError(Exception):
    """A failure that may succeed if tried again (network blip, 429, 503)."""


def retry[T](
    fn: Callable[[], T],
    *,
    attempts: int = 3,
    base_delay_s: float = 0.5,
    max_delay_s: float = 5.0,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except TransientError:
            if attempt == attempts:
                raise
            sleep(min(max_delay_s, base_delay_s * 2 ** (attempt - 1)))
    raise AssertionError("unreachable")  # pragma: no cover
