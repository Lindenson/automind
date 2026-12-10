"""The question the case waits on. One at most; the case opens and closes it, nothing else does (spec G3)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from automind.core.domain.case.variant import VariantRef
from automind.core.domain.case.version import Proposed, VersionState
from automind.core.kernel import CarKey, InvariantViolated, QuestionId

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

    def check_offers(self, version_of: Callable[[CarKey], VersionState]) -> None:
        """Every car the question offers is proposed, the version it offers (`version_of`: the car's version)."""
        for choice in self.choices:
            state = version_of(choice.car)
            if not isinstance(state, Proposed) or state.variant != choice.proposed:
                raise InvariantViolated(f"question {self.id} offers {choice.car}, whose version is {state.kind}")


OpenQuestion = VersionsQuestion  # the other kinds (identity questions, cost, intake card) join as they migrate
