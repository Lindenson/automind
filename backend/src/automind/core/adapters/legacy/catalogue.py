"""`VersionCatalogue` over the legacy catalogue (spec 018 T402): what the identification ladder found for the car's
current facts, else the curated catalogue (`vehicle_variants`, through the legacy assessment), else the resolver
(`Source.RESOLVER`: always confirmed by the person).

The version the person named or picked exactly (`CaseCar.said_version`, plan-1b 3b) comes first, as the one version
(so the table sees `stated`). Then the ladder's find (spec 019 plan-1b 3g), kept on the legacy car with the key of the
facts it was found for (`LadderMemo.found`); it is handed over only while the car's facts keep that key, as the one
version: `Source.CATALOGUE`
when it was the only fitting version of a new car (taken without asking, as legacy's AUTO_OK), else `Source.RESOLVER`
(the ladder's pick, which the person confirms, as legacy's PROPOSED). The ladder has already checked it against the
person's words (`verify_proposal`), so only the rejections apply to it.

Who a car is stays legacy's until S3 (spec 018 §G5): the year, the generation hint, the market and the request text
the lookup needs are read from the legacy car of the same key; the rejections are the core car's (`Car.rejected`)
and are applied on every aspect; a row that contradicts what the person said is left out the same way (3h,
`fitting`). When every version is left out the lookup is `AllRejected`, and the resolver is not asked (it would name
a rejected version again).

The legacy ranking decides whether one row clearly wins (`Assessment.state.ambiguous`, by the margin in
`config/versions.yaml`): every kept candidate is handed over with `Lead.CLEAR` when the first clearly wins,
`Lead.NARROW` otherwise (spec 019 §3.5). One version handed over (`Lead.SINGLE`: the resolver's, the ladder's, the
one named, the only fitting row) comes with its `siblings`: the model's other catalogued versions, best first, with
the same rejections and contradictions left out; the domain keeps those of the proposal's generation. Every lookup
is logged with the hash of `config/versions.yaml` (C5)."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from automind.chat.application.ports import Ports
from automind.chat.application.services.identification import assessment, catalogue, resolver
from automind.chat.application.services.identification.contracts import (
    Assessment,
    GenerationMismatch,
    UnknownModel,
    VariantRow,
)
from automind.chat.application.services.identification.stages.settle import key_of
from automind.chat.domain.case import CaseCar, CaseFile
from automind.core.adapters.legacy.fitting import fitting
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
VariantById = Callable[[str], Awaitable[VariantRow | None]]
ModelVersions = Callable[[CaseCar], Awaitable[list[VariantRow]]]

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class LegacyServices:
    """The legacy services a lookup uses: `assess` the catalogue lookup of a legacy car, `resolve` the resolver
    (raises `UnknownModel` or `GenerationMismatch`), `variant_by_id` a catalogue row by id (None when it is gone),
    `model_versions` every catalogued version of the car's model, best first."""

    assess: Assess
    resolve: Resolve
    variant_by_id: VariantById
    model_versions: ModelVersions


class LegacyCatalogue:
    """One turn's catalogue: `case` is the legacy case file of the chat, `legacy` the services it looks up with,
    `params` the hash of `config/versions.yaml` for the log."""

    def __init__(self, case: CaseFile, legacy: LegacyServices, params: str) -> None:
        self._case, self._legacy, self._params = case, legacy, params

    async def lookup(self, car: Car) -> Lookup:
        legacy = self._case.car(car.key)
        lookup = await self._with_siblings(legacy, car.rejected, await self._find(legacy, car.rejected))
        lead, siblings = _counts(lookup)
        line = "core.catalogue car=%s lookup=%s lead=%s siblings=%s versions_yaml=%s"
        log.info(line, car.key, lookup.kind, lead, siblings, self._params)
        return lookup

    async def _find(self, legacy: CaseCar, rejected: tuple[Rejected, ...]) -> Lookup:
        """The said version, else the ladder's find, else the catalogue's rows, else the resolver's version."""
        said = await self._said(legacy, rejected)
        if said is not None:
            return said
        ladders = await self._ladders(legacy, rejected)
        if ladders is not None:
            return ladders
        assessment = await self._legacy.assess(legacy)
        if assessment.candidates:
            return _from_catalogue(assessment, fitting(assessment.candidates, legacy, rejected))
        try:
            row = await self._legacy.resolve(legacy)
        except UnknownModel as e:
            return NotFound(closest=tuple(e.closest))
        except GenerationMismatch as e:
            return WrongGeneration(detail=str(e))
        return _found(fitting([row], legacy, rejected), Source.RESOLVER)

    async def _with_siblings(self, legacy: CaseCar, rejected: tuple[Rejected, ...], lookup: Lookup) -> Lookup:
        """One version found comes with the model's other versions, neither rejected nor contradicting the person's
        words (the pool of its alternatives); several versions are their own pool."""
        if not isinstance(lookup, Found) or lookup.lead is not Lead.SINGLE:
            return lookup
        rows = fitting(await self._legacy.model_versions(legacy), legacy, rejected)
        siblings = tuple(_ref(r) for r in rows if r["id"] != lookup.best.id)
        return Found(variants=lookup.variants, source=lookup.source, lead=lookup.lead, siblings=siblings)

    async def _said(self, legacy: CaseCar, rejected: tuple[Rejected, ...]) -> Lookup | None:
        """The version the person named or picked exactly (plan-1b 3b), the one version, unless it is gone or rejected
        since; None: look it up."""
        if legacy.said_version is None:
            return None
        row = await self._legacy.variant_by_id(legacy.said_version.variant_id)
        kept = without_rejected([row], rejected) if row is not None else []
        return _found(kept, Source.CATALOGUE) if kept else None

    async def _ladders(self, legacy: CaseCar, rejected: tuple[Rejected, ...]) -> Lookup | None:
        """The ladder's find for the car's current facts, unless it is gone or rejected since; None: look it up."""
        found = legacy.ladder.found if legacy.ladder else None
        if found is None or found.key != key_of(legacy):
            return None
        row = await self._legacy.variant_by_id(found.variant_id)
        kept = without_rejected([row], rejected) if row is not None else []
        return _found(kept, Source.CATALOGUE if found.sure else Source.RESOLVER) if kept else None


def legacy_catalogue(ports: Ports, case: CaseFile, current_year: int) -> LegacyCatalogue:
    """The turn's catalogue over the live legacy services, at the case's comparison level (as `prepare_variants`)."""

    async def assess(car: CaseCar) -> Assessment:
        return await assessment.assess_car(car, ports.ref, current_year, case.compare_level)

    async def resolve(car: CaseCar) -> VariantRow:
        variant, _ = await resolver.resolve_with_llm(ports, car, current_year, case.compare_level)
        return catalogue.variant_dict(variant)

    async def variant_by_id(variant_id: str) -> VariantRow | None:
        row = await catalogue.get_variant(variant_id)
        return catalogue.variant_dict(row) if row is not None else None

    async def model_versions(car: CaseCar) -> list[VariantRow]:
        return await assessment.model_versions(car, ports.ref, case.compare_level)

    return LegacyCatalogue(
        case, LegacyServices(assess, resolve, variant_by_id, model_versions), ports.ref.versions.digest
    )


def _from_catalogue(a: Assessment, kept: list[VariantRow]) -> Lookup:
    winner = not a.state.ambiguous and bool(kept) and kept[0] is a.candidates[0]
    return _found(kept, Source.CATALOGUE, Lead.CLEAR if winner else Lead.NARROW)


def _found(rows: list[VariantRow], source: Source, several: Lead = Lead.NARROW) -> Lookup:
    if not rows:
        return AllRejected()
    lead = Lead.SINGLE if len(rows) == 1 else several
    return Found(variants=tuple(_ref(r) for r in rows), source=source, lead=lead)


def _counts(lookup: Lookup) -> tuple[str, int]:
    """The lead and the number of siblings, for the log."""
    return (lookup.lead.value, len(lookup.siblings)) if isinstance(lookup, Found) else ("none", 0)


def _ref(row: VariantRow) -> VariantRef:
    return VariantRef(
        id=VariantId(row["id"]),
        label=row["label"],
        years_from=row["generation_years_from"],
        years_to=row["generation_years_to"],
    )
