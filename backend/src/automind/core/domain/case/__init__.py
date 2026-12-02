"""The Case aggregate (spec G1-G8). The only public surface of the dialog's domain: import from here, never from the
modules inside (checked by import-linter, contract `case-is-one-aggregate`)."""

from automind.core.domain.case.answers import ConfirmAll, FreeText, PickVariant, RemoveCar, Skip, VersionsAnswer
from automind.core.domain.case.car import Aspect, Car, CarIdentity, Condition, NamedVersion, Rejected
from automind.core.domain.case.case import MAX_CARS, Case
from automind.core.domain.case.decisions import VersionDecision, VersionFacts, VersionVerdict
from automind.core.domain.case.events import DomainEvent
from automind.core.domain.case.outcomes import (
    AnswerIgnored,
    AnswerOutcome,
    CarDropped,
    CarsSynced,
    NeedsReading,
    NothingToPropose,
    ProposeOutcome,
    SyncOutcome,
    TooManyCars,
    VersionsConfirmed,
    VersionsProposed,
    VersionsSkipped,
)
from automind.core.domain.case.question import OpenQuestion, VersionChoice, VersionsQuestion
from automind.core.domain.case.variant import AllRejected, Found, Lookup, NotFound, Source, VariantRef, WrongGeneration
from automind.core.domain.case.version import (
    AutoMatched,
    Basis,
    Confirmed,
    Proposed,
    UnknownModel,
    Unresolved,
    VersionState,
)

__all__ = [
    "MAX_CARS",
    "AllRejected",
    "AnswerIgnored",
    "AnswerOutcome",
    "Aspect",
    "AutoMatched",
    "Basis",
    "Car",
    "CarDropped",
    "CarIdentity",
    "CarsSynced",
    "Case",
    "Condition",
    "ConfirmAll",
    "Confirmed",
    "DomainEvent",
    "Found",
    "FreeText",
    "Lookup",
    "NamedVersion",
    "NeedsReading",
    "NotFound",
    "NothingToPropose",
    "OpenQuestion",
    "PickVariant",
    "ProposeOutcome",
    "Proposed",
    "Rejected",
    "RemoveCar",
    "Skip",
    "Source",
    "SyncOutcome",
    "TooManyCars",
    "UnknownModel",
    "Unresolved",
    "VariantRef",
    "VersionChoice",
    "VersionDecision",
    "VersionFacts",
    "VersionState",
    "VersionVerdict",
    "VersionsAnswer",
    "VersionsConfirmed",
    "VersionsProposed",
    "VersionsQuestion",
    "VersionsSkipped",
    "WrongGeneration",
]
