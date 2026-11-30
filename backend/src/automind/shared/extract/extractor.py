"""The extractor contract (spec 018 T313, ADR-046): one known format read from a message, nothing decided.

An extractor:
- reads one format (amounts, distances, a yes/no …) and knows nothing about the case;
- takes the language as a required argument; its words come from `locales/<lang>.yaml` (`lexicon`);
- returns spans in text order, each `source[start:end]`, never overlapping one another;
- returns an empty tuple when it recognises nothing, never a guess;
- bumps `version` on every change of what it reads (the version goes into the Decision Trace).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, Protocol, TypeVar

from automind.shared.extract.span import Span
from automind.shared.kernel.lang import Lang

T_co = TypeVar("T_co", covariant=True)


class Extractor(Protocol[T_co]):
    """Reads one known format from a message."""

    name: ClassVar[str]
    version: ClassVar[int]

    def extract(self, text: str, lang: Lang) -> tuple[Span[T_co], ...]:
        """Every value of the format in `text`, in text order; empty when there is none."""
        ...


def contract_problems(source: str, spans: Sequence[Span[object]]) -> list[str]:
    """What breaks the extractor contract in `spans` read from `source` (empty: none). The golden and property tests
    of every extractor run this on its output."""
    problems: list[str] = []
    for i, span in enumerate(spans):
        if not span.is_in(source):
            problems.append(f"span {i} {span.text!r} is not the text at {span.start}..{span.end}")
        if i and span.start < spans[i - 1].end:
            problems.append(f"span {i} at {span.start} overlaps or precedes span {i - 1} ending at {spans[i - 1].end}")
    return problems
