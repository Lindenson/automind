"""What every feature's use cases share."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from automind.core.ports import VersionConflict

ATTEMPTS = 2  # the first run, and one more from a fresh load when the case moved on meanwhile


async def retry_on_conflict[T](once: Callable[[], Awaitable[T]]) -> T:
    """`once()`, run again from scratch when the save hit a VersionConflict; a second conflict propagates."""
    for attempt in range(ATTEMPTS):
        try:
            return await once()
        except VersionConflict:
            if attempt == ATTEMPTS - 1:
                raise
    raise AssertionError("unreachable")
