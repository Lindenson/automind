"""`VersionCatalogue` from a fixed table: (make, model) → lookup. Unknown cars are `NotFound`."""

from __future__ import annotations

from collections.abc import Mapping

from automind.core.domain.case import Car, Lookup, NotFound


class StaticCatalogue:
    def __init__(self, table: Mapping[tuple[str, str], Lookup]) -> None:
        self._table = {(make.lower(), model.lower()): lookup for (make, model), lookup in table.items()}

    async def lookup(self, car: Car) -> Lookup:
        return self._table.get((car.make.lower(), car.model.lower()), NotFound())
