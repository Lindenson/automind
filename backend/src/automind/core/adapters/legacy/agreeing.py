"""Which renamed cars keep their version (spec 019 plan-1b 3f): what the person named about a car's version changed
(generation, engine, gearbox, drive, year), and the version the case holds for it (proposed, taken or confirmed) is
checked against the new words by the legacy catalogue (`fitting.fits`). The cars it fits are what `Case.sync_cars`
takes as `agrees`; every other renamed car is found again. A change of the trim or of the version named is never
judged here (the catalogue has nothing to check it with): such a car is always found again."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from automind.chat.application.services.identification.contracts import VariantRow
from automind.chat.domain.case import CaseFile
from automind.core.adapters.legacy.fitting import fits
from automind.core.domain.case import AutoMatched, Car, CarIdentity, Case, Confirmed, NamedVersion, Proposed
from automind.core.kernel import CarKey

VariantById = Callable[[str], Awaitable[VariantRow | None]]


class Agreeing:
    """The judgement over the catalogue: `variant_by_id` reads a catalogue row (None when it is gone)."""

    def __init__(self, variant_by_id: VariantById) -> None:
        self._variant_by_id = variant_by_id

    async def __call__(self, file: CaseFile, case: Case, found: tuple[CarIdentity, ...]) -> frozenset[CarKey]:
        """The cars of `found` that only renamed their version and whose held version fits the file's car."""
        cars = {c.key: c for c in case.cars}
        out = set()
        for i in found:
            car = cars.get(i.key)
            if car is not None and judged(i, car) and await self._fits(file, car):
                out.add(i.key)
        return frozenset(out)

    async def _fits(self, file: CaseFile, car: Car) -> bool:
        if not isinstance(car.version, Proposed | AutoMatched | Confirmed):
            return False
        row = await self._variant_by_id(car.version.variant.id)
        return row is not None and fits(row, file.car(car.key))


def judged(i: CarIdentity, car: Car) -> bool:
    """`i` renames `car` (and nothing more) in what the catalogue can check: neither the trim nor the version."""
    return not i.resets(car) and i.renames(car) and _unchecked(i.named) == _unchecked(car.named)


def _unchecked(named: NamedVersion) -> tuple[str, str]:
    return (named.trim or "").casefold(), (named.version or "").casefold()
