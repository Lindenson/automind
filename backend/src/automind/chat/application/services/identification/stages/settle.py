"""Stage settle: the outcome is recorded on the car with the key of the facts it was identified from, so the same
facts are not identified again (spec 005 R1)."""

from __future__ import annotations

import hashlib

from automind.chat.domain import intake
from automind.chat.domain.case import CaseCar, IdentifyOutcome, LadderFound, LadderMemo

SETTLED = ("CONFIRMED", "AUTO_OK", "PROPOSED")  # a version is set: the person confirms or changes it


def key_of(car: CaseCar) -> str:
    """The key of the facts a car is identified from (same facts, same key)."""
    return hashlib.sha1(repr(intake.identity_key(car)).encode()).hexdigest()[:12]


def needs_identify(car: CaseCar) -> bool:
    """Run the identify step for this car? Not for a car whose version the person named or picked exactly, a car
    identified with the same facts, nor a car confirmed before spec 005 (no outcome recorded)."""
    if car.said_version is not None:
        return False  # the person said exactly which version: nothing to look for (the core takes it, 3b)
    o = car.identify
    if o is None:
        return not (car.variant_id and car.resolution in ("CONFIRMED", "AUTO_OK"))
    return o.outcome != "IDENTIFIED" or o.key != key_of(car)


def has_version(car: CaseCar) -> bool:
    """A version is set (found earlier, confirmed or proposed): nothing to ask about the identity."""
    return bool(car.variant_id) and car.resolution in SETTLED


def found_now(car: CaseCar) -> str | None:
    """The version the ladder found for the car's current facts (its memo still holds), else None."""
    found = car.ladder.found if car.ladder else None
    return found.variant_id if found is not None and found.key == key_of(car) else None


def forget(car: CaseCar) -> None:
    """The ladder's find is not the car's version after all (it contradicts what the person said)."""
    if car.ladder is not None:
        car.ladder.found = None


def remember(car: CaseCar, variant_id: str, *, sure: bool) -> None:
    """The ladder found `variant_id` for the car's current facts (`sure`: the only fitting version of a new car): kept
    with their key, for the core's catalogue to hand over while the key holds (spec 019 plan-1b 3g). The only writer
    of `LadderMemo.found`."""
    memo = car.ladder or LadderMemo()
    memo.found = LadderFound(key=key_of(car), variant_id=variant_id, sure=sure)
    car.ladder = memo


def settle(car: CaseCar, o: IdentifyOutcome) -> IdentifyOutcome:
    """Record the outcome on the car with the key of its facts; returns the outcome."""
    o.key = key_of(car)
    car.identify = o
    return o
