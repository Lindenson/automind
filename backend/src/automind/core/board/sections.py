"""Sections every feature may use: the turn's input, the card a question shows, the person's answer. A feature adds
its own sections (its action, its outcome; declared in its `dto.py`) and the composition root places them on the
board (`automind.core.app.board`)."""

from __future__ import annotations

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from automind.core.kernel import CaseId, QuestionId

FROZEN = ConfigDict(frozen=True, extra="forbid")


class TurnInput(BaseModel):
    """Written by the runner before the graph runs; read by every node that needs the case or the language."""

    model_config = FROZEN

    chat_id: str
    turn_id: str
    case_id: CaseId
    language: str = Field(pattern=r"^[a-z]{2}$")


class CardLine(BaseModel):
    model_config = FROZEN
    ref: str
    title: str
    detail: str = ""


class CardOption(BaseModel):
    """A button: `id` is what comes back when it is pressed; `label` is a phrase key, `params` fill it."""

    model_config = FROZEN
    id: str
    label: str
    params: dict[str, str] = Field(default_factory=dict)


class Card(BaseModel):
    """What a question shows: a phrase key for the lead, one line per item, the buttons. The client renders it."""

    model_config = FROZEN
    kind: Literal["card"] = "card"
    question: QuestionId
    feature: str
    message: str
    lines: tuple[CardLine, ...] = Field(min_length=1)
    options: tuple[CardOption, ...] = Field(min_length=1)


class NoCard(BaseModel):
    """Nothing to ask; `reason` is a phrase key the next step may show."""

    model_config = FROZEN
    kind: Literal["no_card"] = "no_card"
    feature: str
    reason: str
    refs: tuple[str, ...] = ()


class UserAnswer(BaseModel):
    """The person's answer to the open card: a pressed button or typed words, exactly one of them."""

    model_config = FROZEN

    question: QuestionId
    button: str | None = None
    text: str | None = None

    @model_validator(mode="after")
    def _one_of(self) -> Self:
        if (self.button is None) == (self.text is None or not self.text.strip()):
            raise ValueError("an answer is a button or typed words, exactly one")
        return self
