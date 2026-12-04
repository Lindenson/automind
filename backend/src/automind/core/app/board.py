"""The turn board: every section of a turn, and the process invariants that tie them together (spec B1, B4)."""

from __future__ import annotations

from typing import Self

from pydantic import model_validator

from automind.core.board import BoardBase, Card, NoCard, TurnInput, UserAnswer
from automind.core.features.version_confirmation.dto import (
    CarsConfirmed,
    ConfirmVersions,
    VersionsAnswered,
    VersionsTyped,
)

Action = ConfirmVersions  # every feature's action joins this union as the feature migrates: A | B | C


class TurnBoard(BoardBase):
    turn: TurnInput  # writer: the runner
    action: Action | None = None  # writer: policy
    versions_card: Card | NoCard | None = None  # writer: prepare_variants
    versions_reply: UserAnswer | None = None  # writer: wait_versions
    versions_answered: VersionsAnswered | None = None  # writer: apply_variants
    versions_typed: VersionsTyped | None = None  # writer: the legacy seam of a typed answer to the card
    typed_answered: VersionsAnswered | None = None  # writer: apply_typed
    cars_confirmed: CarsConfirmed | None = None  # writer: confirm_cars

    @model_validator(mode="after")
    def _reply_answers_the_open_card(self) -> Self:
        if self.versions_reply is None:
            return self
        card = self.versions_card
        if not isinstance(card, Card) or card.question != self.versions_reply.question:
            raise ValueError(f"versions_reply answers {self.versions_reply.question}, the open card is {card}")
        return self

    @model_validator(mode="after")
    def _answer_follows_a_reply(self) -> Self:
        if self.versions_answered is not None and self.versions_reply is None:
            raise ValueError("versions_answered without versions_reply")
        return self
