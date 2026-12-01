"""The Case aggregate (spec G1-G8). The only public surface of the dialog's domain: import from here, never from the
modules inside (checked by import-linter, contract `case-is-one-aggregate`)."""

from automind.core.domain.case.answers import ConfirmAll, FreeText, PickVariant, RemoveCar, Skip, VersionsAnswer
from automind.core.domain.case.car import Car, Condition
from automind.core.domain.case.case import MAX_CARS, Case
from automind.core.domain.case.decisions import VersionDecision, VersionFacts, VersionVerdict
from automind.core.domain.case.events import DomainEvent
from automind.core.domain.case.outcomes import (
    AnswerIgnored,
    AnswerOutcome,
    CarDropped,
    NeedsReading,
    NothingToPropose,
    ProposeOutcome,
    VersionsConfirmed,
    VersionsProposed,
    VersionsSkipped,
)
from automind.core.domain.case.question import OpenQuestion, VersionChoice, VersionsQuestion
from automind.core.domain.case.variant import Found, Lookup, NotFound, Source, VariantRef, WrongGeneration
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
    "AnswerIgnored",
    "AnswerOutcome",
    "AutoMatched",
    "Basis",
    "Car",
    "CarDropped",
    "Case",
    "Condition",
    "ConfirmAll",
    "Confirmed",
    "DomainEvent",
    "Found",
    "FreeText",
    "Lookup",
    "NeedsReading",
    "NotFound",
    "NothingToPropose",
    "OpenQuestion",
    "PickVariant",
    "ProposeOutcome",
    "Proposed",
    "RemoveCar",
    "Skip",
    "Source",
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
