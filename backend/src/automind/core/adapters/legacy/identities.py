"""Who a car is, as the legacy reading has it (spec 018 §G5: legacy's until S3): a legacy car → the `CarIdentity`
that `Case.sync_cars` takes. A car without a make and a model is not identified yet and is left out."""

from __future__ import annotations

import hashlib

from automind.chat.domain.case import CaseCar, CaseFile
from automind.core.domain.case import Aspect, CarIdentity, Condition, NamedVersion, Rejected, Said, Stated
from automind.core.kernel import CarKey, VariantId


def identities(file: CaseFile) -> tuple[CarIdentity, ...]:
    """The identities of the file's cars that have a make and a model, in the file's order."""
    return tuple(identity(c) for c in file.cars if c.make and c.model)


def identity(car: CaseCar) -> CarIdentity:
    """One legacy car's identity: make, model, condition, what was named about the version (with
    the year it gave; an assumed year is not named), what was rejected, what was said exactly."""
    k = car.constraints
    named = NamedVersion(
        generation=k.generation_hint,
        engine=k.engine_hint.text() if k.engine_hint else None,
        trim=k.trim_hint,
        gearbox=k.gearbox_hint,
        drive=k.drive_hint,
        version=k.version_hint,
        year=None if car.year_assumed else car.year,
    )
    return CarIdentity(
        key=CarKey(car.key),
        make=car.make or "",
        model=car.model or "",
        condition=Condition(car.condition.lower()),
        named=named,
        rejected=tuple(Rejected(aspect=Aspect[r.level.name], value=r.value) for r in car.identity_rejected),
        stated=stated(car),
    )


def stated(car: CaseCar) -> Stated:
    """What the person said exactly about the version (plan-1b 3b): the version named or picked, else "choose for
    me", else nothing."""
    if car.said_version is not None:
        return Stated(said=Said(car.said_version.said), variant=VariantId(car.said_version.variant_id))
    return Stated(said=Said.DELEGATED) if car.chosen_for_me else Stated()


def identification_key(car: CaseCar) -> str:
    """The key a car's version is looked for under (spec 019 plan-1b 3d): the car, what the person said about it
    (`identity`, while it has a make and a model) and what the ladder found for it. It changes when the person adds
    or changes anything about the car, or when the ladder finds a version later in the same turn; the versions
    fragment runs once per key and turn (`TurnState.versions_done`)."""
    said = identity(car).model_dump_json() if car.make and car.model else ""
    found = car.ladder.found if car.ladder else None
    memo = f"{found.key}:{found.variant_id}" if found else ""
    return hashlib.sha1(f"{car.key}|{said}|{memo}".encode()).hexdigest()[:16]
