"""`VersionCatalogue` over the legacy catalogue (spec 018 T402): the curated catalogue (`vehicle_variants`, through
the legacy assessment), then the resolver (`Source.RESOLVER`: always confirmed by the person).

Who a car is stays legacy's until S3 (spec 018 §G5): the year, the generation hint, the market and the request text
the lookup needs are read from the legacy car of the same key; the rejections are the core car's (`Car.rejected`)
and are applied on every aspect. When every version is rejected the lookup is `AllRejected`, and the resolver is not
asked (it would name a rejected version again).

The legacy ranking decides whether one row clearly wins (`Assessment.state.ambiguous`): every kept candidate is
handed over with `Lead.CLEAR` when the first clearly wins, `Lead.NARROW` otherwise (spec 019 §3.5; the margin moves
to `config/versions.yaml` in T403c). `siblings` are not filled yet (T403c)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from automind.chat.application.ports import Ports
from automind.chat.application.services.identification import assessment, catalogue, resolver
from automind.chat.application.services.identification.contracts import (
    Assessment,
    GenerationMismatch,
    UnknownModel,
    VariantRow,
)
from automind.chat.domain.case import CaseCar, CaseFile
from automind.core.adapters.legacy.rejections import without_rejected
from automind.core.domain.case import (
    AllRejected,
    Car,
    Found,
    Lead,
    Lookup,
    NotFound,
    Rejected,
    Source,
    VariantRef,
    WrongGeneration,
)
from automind.core.kernel import VariantId

Assess = Callable[[CaseCar], Awaitable[Assessment]]
Resolve = Callable[[CaseCar], Awaitable[VariantRow]]


class LegacyCatalogue:
    """One turn's catalogue: `case` is the legacy case file of the chat, `assess` the catalogue lookup of a legacy
    car, `resolve` the resolver (raises `UnknownModel` or `GenerationMismatch`)."""

    def __init__(self, case: CaseFile, assess: Assess, resolve: Resolve) -> None:
        self._case, self._assess, self._resolve = case, assess, resolve

    async def lookup(self, car: Car) -> Lookup:
        legacy = self._case.car(car.key)
        assessment = await self._assess(legacy)
        if assessment.candidates:
            return _from_catalogue(assessment, car.rejected)
        try:
            row = await self._resolve(legacy)
        except UnknownModel as e:
            return NotFound(closest=tuple(e.closest))
        except GenerationMismatch as e:
            return WrongGeneration(detail=str(e))
        return _found(without_rejected([row], car.rejected), Source.RESOLVER)


def legacy_catalogue(ports: Ports, case: CaseFile, current_year: int) -> LegacyCatalogue:
    """The turn's catalogue over the live legacy services, at the case's comparison level (as `prepare_variants`)."""

    async def assess(car: CaseCar) -> Assessment:
        return await assessment.assess_car(car, ports.ref, current_year, case.compare_level)

    async def resolve(car: CaseCar) -> VariantRow:
        variant, _ = await resolver.resolve_with_llm(ports, car, current_year, case.compare_level)
        return catalogue.variant_dict(variant)

    return LegacyCatalogue(case, assess, resolve)


def _from_catalogue(a: Assessment, rejected: tuple[Rejected, ...]) -> Lookup:
    kept = without_rejected(a.candidates, rejected)
    winner = not a.state.ambiguous and bool(kept) and kept[0] is a.candidates[0]
    return _found(kept, Source.CATALOGUE, Lead.CLEAR if winner else Lead.NARROW)


def _found(rows: list[VariantRow], source: Source, several: Lead = Lead.NARROW) -> Lookup:
    if not rows:
        return AllRejected()
    lead = Lead.SINGLE if len(rows) == 1 else several
    return Found(variants=tuple(_ref(r) for r in rows), source=source, lead=lead)


def _ref(row: VariantRow) -> VariantRef:
    return VariantRef(
        id=VariantId(row["id"]),
        label=row["label"],
        years_from=row["generation_years_from"],
        years_to=row["generation_years_to"],
    )
