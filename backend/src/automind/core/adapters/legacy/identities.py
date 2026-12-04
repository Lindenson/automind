"""Who a car is, as the legacy reading has it (spec 018 §G5: legacy's until S3): a legacy car → the `CarIdentity`
that `Case.sync_cars` takes. A car without a make and a model is not identified yet and is left out."""

from __future__ import annotations

from automind.chat.domain.case import CaseCar, CaseFile
from automind.core.domain.case import Aspect, CarIdentity, Condition, NamedVersion, Rejected
from automind.core.kernel import CarKey


def identities(file: CaseFile) -> tuple[CarIdentity, ...]:
    """The identities of the file's cars that have a make and a model, in the file's order."""
    return tuple(identity(c) for c in file.cars if c.make and c.model)


def identity(car: CaseCar) -> CarIdentity:
    """One legacy car's identity: make, model, condition, what was named about the version (with
    the year it gave; an assumed year is not named), what was rejected."""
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
    )
