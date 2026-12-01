"""Where versions come from (the curated catalogue, then a resolver behind the same port)."""

from __future__ import annotations

from typing import Protocol

from automind.core.domain.case import Car, Lookup


class VersionCatalogue(Protocol):
    async def lookup(self, car: Car) -> Lookup:
        """The versions that fit `car`, best first; or why there are none. Never raises for "not found"."""
        ...
