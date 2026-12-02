"""`VersionCatalogue` from a fixed table: (make, model) → lookup. Unknown cars are `NotFound`. Its versions carry only
an id and a label, so it matches rejections of aspect VERSION only (the port's minimum); every other aspect is kept.
When every version is rejected: `AllRejected`."""

from __future__ import annotations

from collections.abc import Mapping

from automind.core.domain.case import AllRejected, Aspect, Car, Found, Lookup, NotFound, VariantRef


class StaticCatalogue:
    def __init__(self, table: Mapping[tuple[str, str], Lookup]) -> None:
        self._table = {(make.lower(), model.lower()): lookup for (make, model), lookup in table.items()}

    async def lookup(self, car: Car) -> Lookup:
        found = self._table.get((car.make.lower(), car.model.lower()), NotFound())
        if not isinstance(found, Found):
            return found
        kept = tuple(v for v in found.variants if not _rejected(car, v))
        return Found(variants=kept, source=found.source) if kept else AllRejected()


def _rejected(car: Car, v: VariantRef) -> bool:
    names = {v.id.casefold(), v.label.casefold()}
    return any(r.aspect is Aspect.VERSION and r.value.casefold() in names for r in car.rejected)
