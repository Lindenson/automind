"""Typed ids (spec 018 T312): one class per kind of id, so a car key is never passed where a chat id is expected.

An id wraps a non-empty string without surrounding whitespace or control characters; ids of different kinds never
compare equal even when their text does. A `CarKey` also has no ":" — it is a segment of a chip id (`option_id`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar


class InvalidId(ValueError):
    """The text cannot be an id of this kind."""


@dataclass(frozen=True, slots=True)
class Id:
    """The base of every id kind (use a kind, not this class)."""

    value: str
    forbidden: ClassVar[str] = ""

    def __post_init__(self) -> None:
        v = self.value
        if not v or v != v.strip() or any(ord(ch) < 32 or ch in self.forbidden for ch in v):
            raise InvalidId(f"{type(self).__name__}: {v!r}")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class CarKey(Id):
    """A car of a case (today `car#1`, `car#2`, …)."""

    forbidden: ClassVar[str] = ":"


@dataclass(frozen=True, slots=True)
class VariantId(Id):
    """A catalogue variant (make, model, generation, engine, gearbox)."""


@dataclass(frozen=True, slots=True)
class FactId(Id):
    """A fact of the evidence context."""


@dataclass(frozen=True, slots=True)
class ClaimId(Id):
    """A claim read from one observation."""


@dataclass(frozen=True, slots=True)
class SourceId(Id):
    """A source a claim was read from."""


@dataclass(frozen=True, slots=True)
class ChatId(Id):
    """A chat."""


@dataclass(frozen=True, slots=True)
class TurnId(Id):
    """A turn of a chat."""


@dataclass(frozen=True, slots=True)
class MessageId(Id):
    """A message of a chat (the anchor of an `EvidenceCitation`)."""


@dataclass(frozen=True, slots=True)
class DecisionId(Id):
    """A decision record of the Decision Trace."""
