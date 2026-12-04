"""How the case settles car versions: the per-car steps of `Case.propose_versions` and `Case.answer_versions`.
Internal to the aggregate (imported by `case.py` only, never from outside the package)."""

from __future__ import annotations

from collections.abc import Mapping

from automind.core.domain.case.answers import PickVariant
from automind.core.domain.case.car import Car, Condition, Said
from automind.core.domain.case.decisions import (
    AlternativesByCar,
    AlternativesDecision,
    Circle,
    Pool,
    StatedFact,
    Verdicts,
    VersionFacts,
    VersionVerdict,
)
from automind.core.domain.case.events import DomainEvent, ModelUnknown, VersionAccepted, VersionProposed
from automind.core.domain.case.outcomes import NothingToPropose
from automind.core.domain.case.question import VersionChoice, VersionsQuestion
from automind.core.domain.case.variant import Found, Lookup, NotFound, Source, VariantRef
from automind.core.domain.case.version import (
    Basis,
    Proposed,
    UnknownModel,
    VersionState,
    accept,
    auto_match,
    mark_unknown,
    propose,
    reopen,
)
from automind.core.kernel import CarKey, InvariantViolated


class Sorted:
    """Where each car went while proposing (a local accumulator, never leaves this module)."""

    def __init__(self) -> None:
        self.choices: list[VersionChoice] = []
        self.accepted: list[CarKey] = []
        self.unknown: list[CarKey] = []
        self.generation_unclear: list[CarKey] = []

    def nothing(self) -> NothingToPropose:
        return NothingToPropose(
            accepted=tuple(self.accepted),
            unknown=tuple(self.unknown),
            generation_unclear=tuple(self.generation_unclear),
        )


def same_cars(lookups: Mapping[CarKey, Lookup], verdicts: Verdicts, alternatives: AlternativesByCar) -> None:
    """Raises InvariantViolated unless the lookups and both tables' decisions are about the same cars."""
    if not lookups.keys() == verdicts.keys() == alternatives.keys():
        raise InvariantViolated(
            f"verdicts for {sorted(verdicts)}, alternatives for {sorted(alternatives)}, lookups for {sorted(lookups)}"
        )


def apply_verdict(
    car: Car, lookup: Lookup, verdict: VersionVerdict, alternatives: AlternativesDecision, out: Sorted
) -> tuple[Car, list[DomainEvent]]:
    """One car after its verdicts (the version table's, and the alternatives table's when it is proposed), and the
    events of the change."""
    match verdict:
        case VersionVerdict.KEEP:
            return car, []
        case VersionVerdict.ASK_GENERATION:
            out.generation_unclear.append(car.key)
            return car, []
        case VersionVerdict.ASK_MODEL:
            closest = lookup.closest if isinstance(lookup, NotFound) else ()
            out.unknown.append(car.key)
            return car.model_copy(update={"version": mark_unknown(car.version, closest)}), [ModelUnknown(car=car.key)]
        case VersionVerdict.AUTO_ACCEPT:
            best = require_found(lookup, verdict).best
            out.accepted.append(car.key)
            event = VersionAccepted(car=car.key, variant=best.id, confirmed=False)
            return car.model_copy(update={"version": auto_match(looked_up_again(car.version), best)}), [event]
        case VersionVerdict.CONFIRM:
            best = require_found(lookup, verdict).best
            if car.stated.said not in (Said.PICKED, Said.DELEGATED):
                raise InvariantViolated(f"{car.key}: confirmed by a table, but the person picked nothing")
            basis = Basis.ASSUMED if car.stated.said is Said.DELEGATED else Basis.STATED
            new = accept(looked_up_again(car.version), best, basis)
            out.accepted.append(car.key)
            event = VersionAccepted(car=car.key, variant=best.id, confirmed=True, basis=basis)
            return car.model_copy(update={"version": new}), [event]
        case VersionVerdict.PROPOSE:
            return propose_car(car, lookup, alternatives, out)


def looked_up_again(state: VersionState) -> VersionState:
    """An unknown model the catalogue now knows is looked up afresh (row `unknown-now-found`, and any verdict that
    proposes or takes a version of it)."""
    return reopen(state) if isinstance(state, UnknownModel) else state


def propose_car(car: Car, lookup: Lookup, decided: AlternativesDecision, out: Sorted) -> tuple[Car, list[DomainEvent]]:
    variants = keep_current_first(car, lookup.variants if isinstance(lookup, Found) else ())
    if not variants:
        raise InvariantViolated(f"{car.key}: nothing to propose (no version found, none proposed before)")
    basis = Basis.STATED if car.stated_version else Basis.LOOKED_UP
    others = alternatives_of(variants[0], lookup, decided)
    state = propose(looked_up_again(car.version), variants[0], others, basis)
    out.choices.append(VersionChoice(car=car.key, proposed=state.variant, alternatives=state.alternatives))
    return car.model_copy(update={"version": state}), [VersionProposed(car=car.key, variant=state.variant.id)]


def alternatives_of(proposed: VariantRef, lookup: Lookup, decided: AlternativesDecision) -> tuple[VariantRef, ...]:
    """At most `decided.alternatives` versions of the same model, not the proposal, from the decided pool, inside the
    decided circle, best first. Fewer when the pool holds fewer: the table's number is a ceiling (spec 019 C2)."""
    if not isinstance(lookup, Found) or decided.pool is Pool.NONE:
        return ()
    pool = lookup.variants if decided.pool is Pool.CANDIDATES else lookup.siblings
    seen = {proposed.id}
    picked: list[VariantRef] = []
    for v in pool:
        if v.id not in seen and in_circle(v, proposed, decided.circle):
            seen.add(v.id)
            picked.append(v)
    return tuple(picked[: decided.alternatives])


def in_circle(v: VariantRef, proposed: VariantRef, circle: Circle) -> bool:
    """SAME_GENERATION: the years of the proposed version's generation; the proposal fixes the generation, the domain
    never needs the car's year."""
    if circle is Circle.SAME_GENERATION:
        return (v.years_from, v.years_to) == (proposed.years_from, proposed.years_to)
    return circle is Circle.SAME_MODEL


def keep_current_first(car: Car, variants: tuple[VariantRef, ...]) -> tuple[VariantRef, ...]:
    """Asked again: the version proposed before stays the proposal, even if the new lookup missed it."""
    current = car.version.variant if isinstance(car.version, Proposed) else None
    if current is None:
        return variants
    return (current, *(v for v in variants if v.id != current.id))


def require_found(lookup: Lookup, verdict: VersionVerdict) -> Found:
    if not isinstance(lookup, Found):
        raise InvariantViolated(f"verdict {verdict} needs found versions, the lookup was {lookup.kind}")
    return lookup


def facts(car: Car, lookup: Lookup) -> VersionFacts:
    found = lookup if isinstance(lookup, Found) else None
    return VersionFacts(
        car=car.key,
        state=car.version.kind,
        lookup=lookup.kind,
        candidates=len(found.variants) if found else 0,
        lead=found.lead.value if found else "none",
        used=car.condition is Condition.USED,
        in_catalog=found is not None and found.source is Source.CATALOGUE,
        stated=stated(car, found),
    )


def stated(car: Car, found: Found | None) -> StatedFact:
    """The fact `stated`: what the person said exactly, when the lookup found it — the one version named (VERSION,
    PICKED), or any found version (DELEGATED); `none` otherwise (the named version is gone: an ordinary lookup)."""
    said = car.stated.said
    if found is None or said is Said.NOTHING:
        return "none"
    if said is Said.DELEGATED:
        return "delegated"
    named = len(found.variants) == 1 and found.variants[0].id == car.stated.variant
    return ("version" if said is Said.VERSION else "picked") if named else "none"


def offered(q: VersionsQuestion, answer: PickVariant) -> bool:
    choice = next((c for c in q.choices if c.car == answer.car), None)
    return choice is not None and any(v.id == answer.variant for v in (choice.proposed, *choice.alternatives))


def variant_of(choice: VersionChoice, answer: PickVariant) -> VariantRef:
    return next(v for v in (choice.proposed, *choice.alternatives) if v.id == answer.variant)
