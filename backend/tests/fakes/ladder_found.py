"""What the identification ladder found for a car, as tests read it. Since spec 019 1b the ladder only remembers its
find (`car.ladder.found`); the core proposes or takes the version, so `car.label` stays empty after identify."""

from __future__ import annotations

from automind.chat.application.services.identification import catalogue
from automind.chat.application.services.identification.stages.settle import found_now
from automind.chat.domain.case import CaseCar


async def found_label(car: CaseCar) -> str:
    """The catalogue label of the version the ladder found for `car` and still holds; "" when none."""
    variant = found_now(car)
    row = await catalogue.get_variant(variant) if variant else None
    return row.label if row is not None else ""
