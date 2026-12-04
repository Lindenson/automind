"""How the case takes its cars from the reading and the intake card's yes: the per-car steps of `Case.sync_cars` and
`Case.confirm_cars`. Internal to the aggregate (imported by `case.py` only, never from outside the package)."""

from __future__ import annotations

from automind.core.domain.case.car import Car, CarIdentity
from automind.core.domain.case.events import CarAdded, CarReidentified, CarRemoved, DomainEvent, VersionAccepted
from automind.core.domain.case.outcomes import CarsSynced
from automind.core.domain.case.version import AutoMatched, Confirmed, Proposed, confirm, reidentify


def synced(cars: tuple[Car, ...], identities: tuple[CarIdentity, ...]) -> tuple[tuple[Car, ...], CarsSynced]:
    """The cars after taking `identities`, in their order: a new key joins unresolved, a key no longer there leaves,
    a car that `resets` is reidentified, other changes follow without a reset. And what changed (no question yet)."""
    old = {c.key: c for c in cars}
    kept = {i.key for i in identities}
    return tuple(synced_car(old.get(i.key), i) for i in identities), CarsSynced(
        added=tuple(i.key for i in identities if i.key not in old),
        removed=tuple(k for k in old if k not in kept),
        reidentified=tuple(i.key for i in identities if i.key in old and i.resets(old[i.key])),
    )


def synced_car(car: Car | None, i: CarIdentity) -> Car:
    """`car` as the reading has it now (a new unresolved car for None); its version reset when `i.resets(car)`."""
    facts = {
        "make": i.make,
        "model": i.model,
        "condition": i.condition,
        "named": i.named,
        "rejected": i.rejected,
        "stated": i.stated,
    }
    if car is None:
        return Car(
            key=i.key,
            make=i.make,
            model=i.model,
            condition=i.condition,
            named=i.named,
            rejected=i.rejected,
            stated=i.stated,
        )
    version = reidentify(car.version) if i.resets(car) else car.version
    return car.model_copy(update={**facts, "version": version})


def sync_events(change: CarsSynced) -> list[DomainEvent]:
    """The events of a sync: cars added, reidentified, removed (the question's closing is the case's)."""
    events: list[DomainEvent] = [CarAdded(car=k) for k in change.added]
    events += [CarReidentified(car=k) for k in change.reidentified]
    return events + [CarRemoved(car=k) for k in change.removed]


def confirmable(car: Car) -> bool:
    """Proposed or taken without asking: what the intake card's yes confirms (never an unresolved car)."""
    return isinstance(car.version, Proposed | AutoMatched)


def confirmed_car(car: Car) -> tuple[Car, VersionAccepted]:
    """`car` with its version confirmed (basis kept), and the event."""
    new = confirm(car.version)
    return car.model_copy(update={"version": new}), accepted(car, new)


def accepted(car: Car, new: Confirmed) -> VersionAccepted:
    """The person confirmed `new` for `car`."""
    return VersionAccepted(car=car.key, variant=new.variant.id, confirmed=True, basis=new.basis)
