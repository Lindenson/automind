"""A car looked up in the catalogue for the policy (FR-006..FR-008, FR-024; R6): by canonical make and model, the
generation named and the years its condition implies; the fitting versions ranked, whether one clearly wins, and
whether the chosen version's data is fresh and of one gearbox."""

from __future__ import annotations

from automind.acquisition import api as acquisition
from automind.chat.application.services.identification.catalogue import (
    find_variants,
    get_variant,
    known_models,
    stale_areas,
    variant_dict,
)
from automind.chat.application.services.identification.contracts import Assessment, VariantRow
from automind.chat.domain.case import CaseCar
from automind.chat.domain.decision import CarState
from automind.chat.domain.identification.variant_match import (
    bought_now,
    fits_case,
    known_generations,
    model_line,
    rank,
)
from automind.shared.contracts.config import Reference
from automind.shared.vehicle import identity


async def assess_car(car: CaseCar, ref: Reference, current_year: int, level: str | None = None) -> Assessment:
    """The car looked up in the catalogue: the rows that fit it (best first, at most eight, at the comparison's
    `level`), whether the words leave them ambiguous, its plausible generations and whether its data is fresh."""
    if not (car.make and car.model):
        return Assessment(state=CarState(identity_known=False))
    make, model = await _model_of(car.make, car.model, ref)
    gen_hint = identity.normalize_generation(make, model, car.constraints.generation_hint, ref.aliases)
    catalog = await find_variants(make, model)
    gens = known_generations(ref, make, model, catalog)
    plausible = identity.plausible_generations(gens, condition=car.condition, year=car.year, current_year=current_year)
    if car.year is not None and bought_now(car, current_year):
        plausible = [g for g, _, hi in gens if g in plausible and (hi is None or hi >= current_year)] or plausible
    if gen_hint:
        plausible = [g for g in plausible if g.lower() == gen_hint.lower()] or [gen_hint]
    fitting = [v for v in catalog if fits_case(v, car, gen_hint, current_year, ref, level)]
    ranked, ambiguous = rank(car, fitting, ref.versions.lead.clear_margin, level)
    fresh = bool(car.variant_id) and not await stale_areas(car.variant_id or "")
    mixed = bool(car.variant_id) and await gearbox_mixed(car.variant_id or "")
    return Assessment(
        state=CarState(
            identity_known=True,
            in_catalog=bool(ranked),
            ambiguous=ambiguous,
            plausible_generations=len(plausible),
            data_fresh=fresh,
            gearbox_mixed=mixed,
        ),
        candidates=[variant_dict(v) for v in ranked[:8]],
        generations=plausible,
    )


async def model_versions(car: CaseCar, ref: Reference, level: str | None = None) -> list[VariantRow]:
    """Every catalogued version of the car's model, of any generation, best first by the person's words: the
    siblings a single proposal offers as alternatives (spec 019 §3.5; the domain keeps the proposal's generation)."""
    if not (car.make and car.model):
        return []
    make, model = await _model_of(car.make, car.model, ref)
    ranked, _ = rank(car, await find_variants(make, model), ref.versions.lead.clear_margin, level)
    return [variant_dict(v) for v in ranked]


async def gearbox_mixed(variant_id: str) -> bool:
    """Accepted values of several gearboxes for one variant without a known gearbox (the CX-5 had manual and
    automatic): the user is asked which one (spec 004 FR-028)."""
    v = await get_variant(variant_id)
    if v is None or v.transmission:
        return False
    return await acquisition.gearbox_families_mixed(variant_id)


async def _model_of(make: str, model: str, ref: Reference) -> tuple[str, str]:
    """The make and the model line as the catalogue names them ("golf gti" → "Volkswagen", "Golf")."""
    make, model = identity.normalize_make_model(make, model, ref.aliases)
    line, _trim = model_line(model, await known_models(make, ref))
    return make, line
