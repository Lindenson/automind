"""Where versions come from (the curated catalogue, then a resolver behind the same port)."""

from __future__ import annotations

from typing import Protocol

from automind.core.domain.case import Car, Lookup


class VersionCatalogue(Protocol):
    async def lookup(self, car: Car) -> Lookup:
        """The versions that fit `car`, best first; or why there are none. Never raises for "not found".
        Leaves out every version that matches one of `car.rejected` (the person said "not this") on the aspects the
        adapter can match; VERSION (the version's id or label) always. Nothing left: `AllRejected`."""
        ...
