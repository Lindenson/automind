"""How the case takes its cars from the reading and the intake card's yes: the per-car steps of `Case.sync_cars` and
`Case.confirm_cars`. Internal to the aggregate (imported by `case.py` only, never from outside the package)."""

from __future__ import annotations

from automind.core.domain.case.car import Car, CarIdentity
from automind.core.domain.case.events import CarAdded, CarReidentified, CarRemoved, DomainEvent, VersionAccepted
from automind.core.domain.case.outcomes import CarsSynced
from automind.core.domain.case.version import AutoMatched, Confirmed, Proposed, confirm, reidentify
from automind.core.kernel import CarKey

Keys = frozenset[CarKey]


def synced(
    cars: tuple[Car, ...], identities: tuple[CarIdentity, ...], agrees: Keys
) -> tuple[tuple[Car, ...], CarsSynced]:
    """The cars after taking `identities`, in their order: a new key joins unresolved, a key no longer there leaves,
    a car `reidentified` is found again, other changes follow without a reset. And what changed (no question yet)."""
    old = {c.key: c for c in cars}
    kept = {i.key for i in identities}
    again = {i.key for i in identities if i.key in old and reidentified(old[i.key], i, agrees)}
    return tuple(synced_car(old.get(i.key), i, i.key in again) for i in identities), CarsSynced(
        added=tuple(i.key for i in identities if i.key not in old),
        removed=tuple(k for k in old if k not in kept),
        reidentified=tuple(i.key for i in identities if i.key in again),
    )


def reidentified(car: Car, i: CarIdentity, agrees: Keys) -> bool:
    """Is `car`'s version found again? When `i` is another car (`resets`), or renames it (`renames`) and the car has
    no version the catalogue found to fit the new words (`agrees`; an unresolved or declined car is looked up anew)."""
    holds = isinstance(car.version, Proposed | AutoMatched | Confirmed) and car.key in agrees
    return i.resets(car) or (i.renames(car) and not holds)


def synced_car(car: Car | None, i: CarIdentity, again: bool) -> Car:
    """`car` as the reading has it now (a new unresolved car for None); its version reset when `again`."""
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
    version = reidentify(car.version) if again else car.version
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
