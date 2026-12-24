"""A version set earlier checked again (spec 019 1b): legacy dropped a version that no longer fit; the core owns the
versions now and keeps them. What legacy would have dropped is counted, to see how often the accepted regressions
happen (plan-1b D23, 3e); a contradiction with what the person names is the core's (3f).

- `offsale` — a new car's version of a generation no longer sold new (D23, until S1);
- `other_level` — a new car's version found at another equipment level than the comparison's (3e, until S3).

`compare_level` is the comparison's equipment level."""

from __future__ import annotations

from prometheus_client import Counter

from automind.chat.application.services.identification.catalogue import get_variant
from automind.chat.domain.case import CaseCar
from automind.chat.domain.identification import identification
from automind.chat.domain.identification.variant_match import bought_now, fits_case
from automind.shared.contracts.config import Reference

OFFSALE_KEPT = Counter(
    "automind_core_offsale_kept_total",
    "Checks of a new car whose version is of a generation no longer sold new; the core keeps it (spec 019 D23)",
)
LEVEL_KEPT = Counter(
    "automind_core_level_kept_total",
    "Checks of a new car whose version is at another level than the comparison's; the core keeps it (plan-1b 3e)",
)


async def compare_level(cars: list[CaseCar]) -> tuple[identification.Level, identification.LevelSource]:
    """The equipment level of the comparison: the level of the first version the user named, else BASE."""
    named = []
    for c in cars:
        if c.constraints.trim_hint and c.variant_id:
            v = await get_variant(c.variant_id)
            named.append(v.trim_level if v is not None else None)
    return identification.level_for(named)


async def count_kept(car: CaseCar, ref: Reference, current_year: int, level: str) -> None:
    """Count the car when legacy would have dropped its version (`offsale`, else `other_level`)."""
    if await offsale(car, ref, current_year):
        OFFSALE_KEPT.inc()
    elif await other_level(car, level):
        LEVEL_KEPT.inc()


async def offsale(car: CaseCar, ref: Reference, current_year: int) -> bool:
    """A new car bought now whose version does not fit the generations sold new (or has no generation recorded)."""
    if not car.variant_id or car.condition == "USED" or (car.year is not None and not bought_now(car, current_year)):
        return False
    v = await get_variant(car.variant_id)
    return v is not None and not fits_case(v, car, None, current_year, ref)


async def other_level(car: CaseCar, level: str) -> bool:
    """A version proposed or taken (not named, not confirmed) of a new car at another level than the comparison's."""
    if not car.variant_id or car.constraints.trim_hint or car.resolution == "CONFIRMED" or car.condition == "USED":
        return False
    v = await get_variant(car.variant_id)
    return v is not None and bool(v.trim_level) and v.trim_level != level
