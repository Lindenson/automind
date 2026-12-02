"""Domain events: facts about what changed, recorded by the case and published by the repository on save."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from automind.core.domain.case.version import Basis
from automind.core.kernel import CarKey, QuestionId, VariantId

FROZEN = ConfigDict(frozen=True, extra="forbid")


class VersionProposed(BaseModel):
    model_config = FROZEN
    kind: Literal["version_proposed"] = "version_proposed"
    car: CarKey
    variant: VariantId


class VersionAccepted(BaseModel):
    """Taken without asking (AutoMatched) or confirmed by the person (Confirmed)."""

    model_config = FROZEN
    kind: Literal["version_accepted"] = "version_accepted"
    car: CarKey
    variant: VariantId
    confirmed: bool
    basis: Basis | None = None


class VersionDropped(BaseModel):
    model_config = FROZEN
    kind: Literal["version_dropped"] = "version_dropped"
    car: CarKey


class ModelUnknown(BaseModel):
    model_config = FROZEN
    kind: Literal["model_unknown"] = "model_unknown"
    car: CarKey


class CarAdded(BaseModel):
    """The reading named a new car: it joins the case unresolved."""

    model_config = FROZEN
    kind: Literal["car_added"] = "car_added"
    car: CarKey


class CarReidentified(BaseModel):
    """The car's make, model or condition changed: its version was reset."""

    model_config = FROZEN
    kind: Literal["car_reidentified"] = "car_reidentified"
    car: CarKey


class CarRemoved(BaseModel):
    model_config = FROZEN
    kind: Literal["car_removed"] = "car_removed"
    car: CarKey


class QuestionOpened(BaseModel):
    model_config = FROZEN
    kind: Literal["question_opened"] = "question_opened"
    question: QuestionId


class QuestionClosed(BaseModel):
    model_config = FROZEN
    kind: Literal["question_closed"] = "question_closed"
    question: QuestionId


DomainEvent = (
    VersionProposed
    | VersionAccepted
    | VersionDropped
    | ModelUnknown
    | CarAdded
    | CarReidentified
    | CarRemoved
    | QuestionOpened
    | QuestionClosed
)
