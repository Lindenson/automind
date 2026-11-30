"""Spec 018 T313: number tokens with locale separators and digit boundaries; whole-word patterns (patterns.py)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from automind.shared.extract.numbers import NumberToken, UnreadableNumber, number_tokens, numbers_in
from automind.shared.extract.patterns import spans_of, whole_words


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # thousands groups, any of the three languages' separators
        ("€ 25.000,50", [("25.000,50", "25000.50")]),
        ("бюджет 25.000", [("25.000", "25000")]),
        ("budget 25,000", [("25,000", "25000")]),
        ("1.500.000 руб", [("1.500.000", "1500000")]),
        ("1,500,000", [("1,500,000", "1500000")]),
        ("1,500.50 usd", [("1,500.50", "1500.50")]),
        ("25 000 €", [("25 000", "25000")]),
        ("25 000 000", [("25 000 000", "25000000")]),
        ("25 000,50", [("25 000,50", "25000.50")]),
        ("100 000 км", [("100 000", "100000")]),
        # decimals
        ("1,5 млн", [("1,5", "1.5")]),
        ("расход 6,5 л", [("6,5", "6.5")]),
        ("12.75", [("12.75", "12.75")]),
        ("2.0d", [("2.0", "2.0")]),
        ("0.500", [("0.500", "0.500")]),
        ("1234.567", [("1234.567", "1234.567")]),
        ("0,5", [("0,5", "0.5")]),
        # plain integers and boundaries
        ("Golf 7 2015", [("7", "7"), ("2015", "2015")]),
        ("в 2015 100 000 км", [("2015", "2015"), ("100 000", "100000")]),
        ("25-30 тыс", [("25", "25"), ("30", "30")]),
        ("25k", [("25", "25")]),
        ("1120km", [("1120", "1120")]),
        ("220d", [("220", "220")]),
        ("стоит 25.000.", [("25.000", "25000")]),
        ("до 5, а потом 7", [("5", "5"), ("7", "7")]),
        ("007", [("007", "7")]),
        # glued to a letter on the left: a model name, no number
        ("X5", []),
        ("A4 и i3", []),
        ("Golf7", []),
        ("", []),
        ("без цифр", []),
    ],
)
def test_numbers_are_read_with_their_text(text: str, expected: list[tuple[str, str]]) -> None:
    tokens = numbers_in(text)
    assert [(t.text, t.value) for t in tokens] == [(raw, Decimal(v)) for raw, v in expected]
    shifted = numbers_in("цена: " + text)
    assert [(t.start - 6, t.end - 6) for t in shifted] == [(t.start, t.end) for t in tokens]
    for t in shifted:
        assert ("цена: " + text)[t.start : t.end] == t.text


@pytest.mark.parametrize(
    ("text", "grouped", "alt"),
    [
        ("25.000", True, "25.000"),
        ("1,500", True, "1.500"),
        ("1.500.000", True, None),
        ("25.000,50", True, None),
        ("25 000", True, None),
        ("25 000,50", True, None),
        ("1,5", False, None),
        ("1234.567", False, None),
        ("0.500", False, None),
        ("2015", False, None),
    ],
)
def test_a_single_three_digit_group_keeps_its_decimal_reading(text: str, grouped: bool, alt: str | None) -> None:
    (token,) = numbers_in(text)
    assert token.grouped is grouped
    assert token.alt_decimal == (Decimal(alt) if alt else None)


@pytest.mark.parametrize("text", ["31.12.2026", "1.2.3", "99.99.99", "1.50.000", "1.500,000.5", "12.500.00", "1,2.3"])
def test_a_run_that_is_no_number_is_unreadable_not_guessed(text: str) -> None:
    (token,) = number_tokens(text)
    assert token == UnreadableNumber(0, len(text), text)
    assert numbers_in(text) == ()


def test_unreadable_runs_keep_their_place_among_numbers() -> None:
    tokens = number_tokens("версия 1.2.3 стоит 25.000")
    assert [type(t) for t in tokens] == [UnreadableNumber, NumberToken]
    assert [t.text for t in tokens] == ["1.2.3", "25.000"]


@given(st.integers(min_value=0, max_value=10**12))
def test_any_integer_reads_back_in_every_grouping(n: int) -> None:
    plain = str(n)
    assert numbers_in(plain)[0].value == n
    for sep in (".", ",", " "):
        grouped = f"{n:,}".replace(",", sep)
        assert numbers_in(f"цена {grouped} €")[0].value == n


@given(st.integers(min_value=0, max_value=10**6), st.integers(min_value=0, max_value=99))
def test_any_amount_with_cents_reads_back_in_ru_and_en_formats(units: int, cents: int) -> None:
    expected = Decimal(f"{units}.{cents:02d}")
    ru = f"{units:,}".replace(",", ".") + f",{cents:02d}"
    en = f"{units:,}" + f".{cents:02d}"
    assert numbers_in(ru)[0].value == expected
    assert numbers_in(en)[0].value == expected


@given(st.text(max_size=200))
def test_tokens_are_ordered_disjoint_and_anchored_for_any_text(text: str) -> None:
    tokens = number_tokens(text)
    for i, t in enumerate(tokens):
        assert text[t.start : t.end] == t.text
        assert t.text[0].isdigit() and t.text[-1].isdigit()
        assert t.start == 0 or not text[t.start - 1].isalnum()
        if i:
            assert tokens[i - 1].end <= t.start


def test_whole_words_finds_phrases_only_as_whole_words_longest_first() -> None:
    pattern = whole_words(("не", "не нужен", "без"))
    text = "дизель не  нужен, нет без него, небо"
    assert [text[s:e] for s, e in spans_of(pattern, text)] == ["не  нужен", "без"]


def test_whole_words_escapes_phrases_and_refuses_empty_ones() -> None:
    assert [m.group() for m in whole_words(("a.b",)).finditer("a.b axb")] == ["a.b"]
    with pytest.raises(ValueError):
        whole_words(())
    with pytest.raises(ValueError):
        whole_words(("ok", " "))
