"""Spec 018 T313: a span keeps its offsets honest; the extractor contract checker finds what breaks it."""

from __future__ import annotations

from typing import ClassVar

import pytest

from automind.shared.extract.extractor import Extractor, contract_problems
from automind.shared.extract.numbers import numbers_in
from automind.shared.extract.span import InvalidSpan, Span, span_of
from automind.shared.kernel.lang import Lang
from automind.shared.kernel.uncertainty import ExtractionConfidence

EXACT = ExtractionConfidence.EXACT
PARSED = ExtractionConfidence.PARSED


def test_span_of_takes_its_text_from_the_source() -> None:
    span = span_of("бюджет 25 тыс", 7, 13, 25000, PARSED, negated=True)
    assert span == Span(25000, 7, 13, "25 тыс", PARSED, True)
    assert span.is_in("бюджет 25 тыс")
    assert not span.is_in("бюджет 30 тыс")
    assert not Span(1, 0, 1, "1", EXACT).negated
    assert not span_of("abc", 0, 1, "a", EXACT).negated


@pytest.mark.parametrize(
    ("start", "end", "text", "extraction", "message"),
    [
        (-1, 1, "ab", EXACT, "offsets -1..1 are not a non-empty range"),
        (2, 2, "", EXACT, "offsets 2..2 are not a non-empty range"),
        (3, 2, "x", EXACT, "offsets 3..2 are not a non-empty range"),
        (1, 3, "abc", EXACT, "text 'abc' is not 2 characters long"),
        (0, 1, "a", ExtractionConfidence.INTERPRETED, "an extractor reads verbatim: INTERPRETED is not an extraction"),
    ],
)
def test_a_span_breaking_the_contract_is_refused(
    start: int, end: int, text: str, extraction: ExtractionConfidence, message: str
) -> None:
    with pytest.raises(InvalidSpan) as refused:
        Span(0, start, end, text, extraction)
    assert str(refused.value) == message


def test_span_of_refuses_an_end_past_the_text() -> None:
    with pytest.raises(InvalidSpan, match=r"^end 4 is past the text \(3 characters\)$"):
        span_of("abc", 1, 4, 0, EXACT)
    assert span_of("abc", 1, 3, 0, EXACT).text == "bc"


class _Numbers:
    """A toy extractor over `numbers_in`, to show the protocol is satisfiable."""

    name: ClassVar[str] = "numbers"
    version: ClassVar[int] = 1

    def extract(self, text: str, lang: Lang) -> tuple[Span[int], ...]:
        return tuple(span_of(text, t.start, t.end, int(t.value), EXACT) for t in numbers_in(text))


def test_an_extractor_satisfies_the_protocol_and_the_contract() -> None:
    extractor: Extractor[int] = _Numbers()
    text = "Golf 7 2015, 100 000 км"
    spans = extractor.extract(text, Lang.RU)
    assert [s.value for s in spans] == [7, 2015, 100000]
    assert contract_problems(text, spans) == []


def test_contract_problems_names_a_foreign_span_and_an_overlap() -> None:
    text = "abcdef"
    spans = [Span(0, 0, 3, "abc", EXACT), Span(0, 2, 4, "cd", EXACT), Span(0, 4, 6, "xx", EXACT)]
    problems = contract_problems(text, spans)
    assert len(problems) == 2
    assert "span 1 at 2 overlaps" in problems[0]
    assert "span 2 'xx' is not the text at 4..6" in problems[1]
    assert contract_problems(text, [Span(0, 3, 6, "def", EXACT), Span(0, 0, 3, "abc", EXACT)]) == [
        "span 1 at 0 overlaps or precedes span 0 ending at 6"
    ]
