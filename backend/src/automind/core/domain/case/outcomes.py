"""What a change of the case came to: the results of `Case` methods. Each method returns exactly one of its own."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from automind.core.domain.case.question import VersionChoice
from automind.core.kernel import CarKey, QuestionId

FROZEN = ConfigDict(frozen=True, extra="forbid")


# --- Case.propose_versions ---------------------------------------------------------------------------------------
class VersionsProposed(BaseModel):
    """A versions question is open: `choices` are on the card; `accepted` cars were taken without asking."""

    model_config = FROZEN
    kind: Literal["proposed"] = "proposed"
    question: QuestionId
    choices: tuple[VersionChoice, ...]
    accepted: tuple[CarKey, ...] = ()


class NothingToPropose(BaseModel):
    """No card: every car was settled, unknown, or its generation does not fit."""

    model_config = FROZEN
    kind: Literal["nothing"] = "nothing"
    accepted: tuple[CarKey, ...] = ()
    unknown: tuple[CarKey, ...] = ()
    generation_unclear: tuple[CarKey, ...] = ()


ProposeOutcome = VersionsProposed | NothingToPropose


# --- Case.answer_versions ----------------------------------------------------------------------------------------
class VersionsConfirmed(BaseModel):
    model_config = FROZEN
    kind: Literal["confirmed"] = "confirmed"
    cars: tuple[CarKey, ...]


class VersionsSkipped(BaseModel):
    model_config = FROZEN
    kind: Literal["skipped"] = "skipped"


class CarDropped(BaseModel):
    model_config = FROZEN
    kind: Literal["dropped"] = "dropped"
    car: CarKey


class NeedsReading(BaseModel):
    """Typed words: read them as a new message; the question stays open, so the reading knows what it answers."""

    model_config = FROZEN
    kind: Literal["needs_reading"] = "needs_reading"
    text: str
    question: QuestionId


class AnswerIgnored(BaseModel):
    """An answer to a question that is not open (a stale button): nothing changed."""

    model_config = FROZEN
    kind: Literal["ignored"] = "ignored"
    reason: str


AnswerOutcome = VersionsConfirmed | VersionsSkipped | CarDropped | NeedsReading | AnswerIgnored
