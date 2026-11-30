"""A value that is known or explicitly unknown (spec 018 T312, ADR-033): `Known[T] | Unknown`, never `None`.

`Unknown` says why the value is missing, so a rule can tell "never researched" from "researched, sources disagree".
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class UnknownReason(StrEnum):
    """Why a value is unknown."""

    NOT_STATED = "not_stated"  # the person did not say it
    NOT_RESEARCHED = "not_researched"  # no research has looked for it
    NOT_FOUND = "not_found"  # research looked and found nothing
    CONFLICT = "conflict"  # sources disagree and the conflict is open
    BELOW_QUALITY = "below_quality"  # found, but the evidence is below the criterion's threshold
    NOT_APPLICABLE = "not_applicable"  # the attribute does not apply to this car (no battery range on a petrol car)


@dataclass(frozen=True, slots=True)
class Known[T]:
    """A value."""

    value: T


@dataclass(frozen=True, slots=True)
class Unknown:
    """No value, and why."""

    reason: UnknownReason
    detail: str = ""


type Knowable[T] = Known[T] | Unknown


def known_or[T](value: T | None, reason: UnknownReason) -> Knowable[T]:
    """Bridge from old optional code: `Known(value)`, or `Unknown(reason)` when the value is None."""
    return Unknown(reason) if value is None else Known(value)
