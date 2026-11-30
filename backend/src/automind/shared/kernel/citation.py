"""A verbatim quote from a message (spec 018 T312): the proof a model's reading rests on the person's words.

Replaces `evidence: str` and the `*_from_words` checks: a citation holds only when the message has exactly that text
at exactly that place (`holds_in`).
"""

from __future__ import annotations

from dataclasses import dataclass

from automind.shared.kernel.ids import MessageId


class InvalidCitation(ValueError):
    """The span is empty, negative, or its text does not have its length."""


@dataclass(frozen=True, slots=True)
class EvidenceCitation:
    """message[start:end] == text."""

    message_id: MessageId
    start: int
    end: int
    text: str

    def __post_init__(self) -> None:
        if not 0 <= self.start < self.end or len(self.text) != self.end - self.start:
            raise InvalidCitation(f"[{self.start}:{self.end}] {self.text!r}")

    @classmethod
    def of(cls, message_id: MessageId, message: str, start: int, end: int) -> EvidenceCitation:
        """The quote of message[start:end]."""
        if end > len(message):
            raise InvalidCitation(f"[{start}:{end}] past the end ({len(message)})")
        return cls(message_id, start, end, message[start:end])

    @classmethod
    def find(cls, message_id: MessageId, message: str, quote: str) -> EvidenceCitation | None:
        """The first place `quote` stands in the message, or None when the message does not contain it."""
        start = message.find(quote) if quote else -1
        return None if start < 0 else cls(message_id, start, start + len(quote), quote)

    def holds_in(self, message: str) -> bool:
        """The message has this text at this place."""
        return message[self.start : self.end] == self.text
