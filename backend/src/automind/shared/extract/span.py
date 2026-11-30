"""A value an extractor read, anchored to the characters it was read from (spec 018 T313, ADR-046)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

from automind.shared.kernel.uncertainty import ExtractionConfidence

T = TypeVar("T")
T_co = TypeVar("T_co", covariant=True)


class InvalidSpan(ValueError):
    """A span whose offsets, text or confidence break the contract."""


@dataclass(frozen=True)
class Span(Generic[T_co]):
    """`value` read from `text`, which is `source[start:end]` of the message.

    `extraction` is `EXACT` (a canonical format read as written) or `PARSED` (read after normalisation: locale
    decimals, "25 тыс", units); an extractor never interprets, so `INTERPRETED` is refused. `negated`: the span lies
    in a negation scope ("не б/у", "без 48V"); the extractor reports it, the reading rules decide.
    """

    value: T_co
    start: int
    end: int
    text: str
    extraction: ExtractionConfidence
    negated: bool = False

    def __post_init__(self) -> None:
        if self.start < 0 or self.end <= self.start:
            raise InvalidSpan(f"offsets {self.start}..{self.end} are not a non-empty range")
        if len(self.text) != self.end - self.start:
            raise InvalidSpan(f"text {self.text!r} is not {self.end - self.start} characters long")
        if self.extraction is ExtractionConfidence.INTERPRETED:
            raise InvalidSpan("an extractor reads verbatim: INTERPRETED is not an extraction")

    def is_in(self, source: str) -> bool:
        """True when `source` holds `text` at `start`."""
        return source[self.start : self.end] == self.text


def span_of(
    source: str, start: int, end: int, value: T, extraction: ExtractionConfidence, *, negated: bool = False
) -> Span[T]:
    """The span of `source[start:end]` (its text taken from the source, so it always matches)."""
    if end > len(source):
        raise InvalidSpan(f"end {end} is past the text ({len(source)} characters)")
    return Span(value, start, end, source[start:end], extraction, negated)
