"""The contract of the feature's use cases (commands and results) and the outcome sections it puts on the board."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from automind.core.domain.case import AnswerOutcome, ProposeOutcome, VersionsAnswer
from automind.core.kernel import CarKey, CaseId, QuestionId
from automind.core.ports import RuleTrace

FROZEN = ConfigDict(frozen=True, extra="forbid")


class ConfirmVersions(BaseModel):
    """Board section `action`, written by the policy: the person confirms the versions of these cars."""

    model_config = FROZEN
    kind: Literal["confirm_versions"] = "confirm_versions"
    cars: tuple[CarKey, ...] = Field(min_length=1)


class ProposeVersionsCmd(BaseModel):
    model_config = FROZEN
    case: CaseId
    cars: tuple[CarKey, ...] = Field(min_length=1)


class Proposal(BaseModel):
    """What proposing came to, the car names the card shows, and the rule that decided each car (for the trace)."""

    model_config = FROZEN
    outcome: ProposeOutcome = Field(discriminator="kind")
    car_names: dict[CarKey, str]
    decided_by: tuple[RuleTrace, ...]


class AnswerVersionsCmd(BaseModel):
    model_config = FROZEN
    case: CaseId
    question: QuestionId
    answer: VersionsAnswer = Field(discriminator="kind")


class VersionsAnswered(BaseModel):
    """Board section `versions_answered`: what the person's answer came to."""

    model_config = FROZEN
    outcome: AnswerOutcome = Field(discriminator="kind")
