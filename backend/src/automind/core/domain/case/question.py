"""The question the case waits on. One at most; the case opens and closes it, nothing else does (spec G3)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from automind.core.domain.case.variant import VariantRef
from automind.core.kernel import CarKey, QuestionId

FROZEN = ConfigDict(frozen=True, extra="forbid")


class VersionChoice(BaseModel):
    """One car's line on the card: the proposed version and the alternatives the person may pick instead."""

    model_config = FROZEN

    car: CarKey
    proposed: VariantRef
    alternatives: tuple[VariantRef, ...] = ()


class VersionsQuestion(BaseModel):
    """ "Are these the versions?" for one or more cars."""

    model_config = FROZEN

    kind: Literal["versions"] = "versions"
    id: QuestionId
    choices: tuple[VersionChoice, ...] = Field(min_length=1)

    def cars(self) -> tuple[CarKey, ...]:
        return tuple(c.car for c in self.choices)


OpenQuestion = VersionsQuestion  # the other kinds (identity questions, cost, intake card) join as they migrate
