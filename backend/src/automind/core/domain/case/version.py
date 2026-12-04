"""How exactly a car's version is known: a state machine. Its states are types, its transitions are the functions
below, and nothing else in the code base builds or changes a version state (spec G3, checked by
tests/architecture/test_single_owner.py).

    Unresolved ──propose──► Proposed ──confirm──► Confirmed
        │                     │
        └──auto_match──► AutoMatched ──confirm──► Confirmed
    Proposed ──decline──► Declined   ("skip": none of these; the person will say which)
    Unresolved ──accept──► Confirmed   (the person picked it, or let us choose, outside a question)
    Unresolved / Proposed ──mark_unknown──► UnknownModel ──reopen──► Unresolved
    any state ──reidentify──► Unresolved   (the car itself changed: what the person said about it)

`reopen`: the unknown model is looked up again (the catalogue learned it). `reidentify`: the version belonged to a
car the person no longer means, so nothing of it is kept; it is also the only way out of Declined, so a skipped car
is not offered again until the person says something new about it.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict

from automind.core.domain.case.variant import VariantRef
from automind.core.kernel import InvalidTransition

FROZEN = ConfigDict(frozen=True, extra="forbid")


class Basis(StrEnum):
    """Why this version: the person's own words, our choice for them, or the catalogue's only fit."""

    STATED = "stated"
    ASSUMED = "assumed"
    LOOKED_UP = "looked_up"


class Unresolved(BaseModel):
    model_config = FROZEN
    kind: Literal["unresolved"] = "unresolved"


class Declined(BaseModel):
    """The person skipped the proposal ("none of these, I will say which"): nothing is offered until the car
    changes."""

    model_config = FROZEN
    kind: Literal["declined"] = "declined"


class Proposed(BaseModel):
    """A version we offer; only the person turns it into Confirmed."""

    model_config = FROZEN
    kind: Literal["proposed"] = "proposed"
    variant: VariantRef
    alternatives: tuple[VariantRef, ...] = ()
    basis: Basis


class AutoMatched(BaseModel):
    """The only fitting new car in the catalogue: taken without asking, still confirmable."""

    model_config = FROZEN
    kind: Literal["auto_matched"] = "auto_matched"
    variant: VariantRef


class Confirmed(BaseModel):
    model_config = FROZEN
    kind: Literal["confirmed"] = "confirmed"
    variant: VariantRef
    basis: Basis


class UnknownModel(BaseModel):
    model_config = FROZEN
    kind: Literal["unknown_model"] = "unknown_model"
    closest: tuple[str, ...] = ()


VersionState = Unresolved | Declined | Proposed | AutoMatched | Confirmed | UnknownModel


def propose(s: VersionState, variant: VariantRef, alternatives: tuple[VariantRef, ...], basis: Basis) -> Proposed:
    """Offer `variant`. Allowed from Unresolved, Proposed (offered again) and AutoMatched; never after a skip."""
    if isinstance(s, Confirmed | UnknownModel | Declined):
        raise InvalidTransition("version", s.kind, "proposed")
    return Proposed(variant=variant, alternatives=alternatives, basis=basis)


def auto_match(s: VersionState, variant: VariantRef) -> AutoMatched:
    """Take the only fitting version without asking. Allowed from Unresolved only."""
    if not isinstance(s, Unresolved):
        raise InvalidTransition("version", s.kind, "auto_matched")
    return AutoMatched(variant=variant)


def confirm(s: VersionState, *, chosen_for_me: bool = False) -> Confirmed:
    """The person's yes. Allowed from Proposed and AutoMatched only: an unproposed version is never confirmed."""
    match s:
        case Proposed(variant=v, basis=b):
            return Confirmed(variant=v, basis=Basis.ASSUMED if chosen_for_me else b)
        case AutoMatched(variant=v):
            return Confirmed(variant=v, basis=Basis.ASSUMED if chosen_for_me else Basis.LOOKED_UP)
        case _:
            raise InvalidTransition("version", s.kind, "confirmed")


def pick(s: VersionState, variant: VariantRef) -> Confirmed:
    """The person picked one of the offered versions. Allowed from Proposed, for the proposal or an alternative."""
    if not isinstance(s, Proposed) or variant not in (s.variant, *s.alternatives):
        raise InvalidTransition("version", s.kind, f"picked {variant.id}")
    return Confirmed(variant=variant, basis=Basis.STATED)


def accept(s: VersionState, variant: VariantRef, basis: Basis) -> Confirmed:
    """The version the person picked, or let us choose (`basis`: STATED or ASSUMED), outside a question. Allowed from
    Unresolved only (saying so changed the car, so it was identified again); never LOOKED_UP: what nobody asked
    about is not confirmed."""
    if not isinstance(s, Unresolved) or basis is Basis.LOOKED_UP:
        raise InvalidTransition("version", s.kind, f"accepted {variant.id} ({basis})")
    return Confirmed(variant=variant, basis=basis)


def decline(s: VersionState) -> Declined:
    """The person skipped the proposal. Allowed from Proposed only."""
    if not isinstance(s, Proposed):
        raise InvalidTransition("version", s.kind, "declined")
    return Declined()


def mark_unknown(s: VersionState, closest: tuple[str, ...]) -> UnknownModel:
    """No such model. Allowed from Unresolved and Proposed."""
    if not isinstance(s, Unresolved | Proposed):
        raise InvalidTransition("version", s.kind, "unknown_model")
    return UnknownModel(closest=closest)


def reopen(s: VersionState) -> Unresolved:
    """Look the unknown model up again (the catalogue may know it now). Allowed from UnknownModel only."""
    if not isinstance(s, UnknownModel):
        raise InvalidTransition("version", s.kind, "unresolved")
    return Unresolved()


def reidentify(s: VersionState) -> Unresolved:
    """The car changed (make, model or condition): its version is unknown again. Allowed from every state."""
    return Unresolved()
