"""Pausing the turn on an open card until the person answers: a port, so nodes do not depend on the graph runtime."""

from __future__ import annotations

from typing import Protocol

from automind.core.board.sections import Card, NoCard, UserAnswer
from automind.core.kernel import ContractError


class AnswerWait(Protocol):
    def ask(self, card: Card) -> UserAnswer:
        """Show `card` and pause; the person's answer to it when the turn resumes."""
        ...


def open_card(node: str, card: Card | NoCard) -> Card:
    """`card` when it is a card. Raises ContractError for NoCard: a route sent the turn to wait with nothing open."""
    if not isinstance(card, Card):
        raise ContractError(node, f"waits on {card.reason!r}: nothing to ask")
    return card
