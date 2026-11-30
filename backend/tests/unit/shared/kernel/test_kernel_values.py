"""Spec 018 T312: the kernel value objects keep their invariants for any input (property tests)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from automind.shared.kernel.citation import EvidenceCitation, InvalidCitation
from automind.shared.kernel.ids import CarKey, ChatId, FactId, InvalidId, MessageId
from automind.shared.kernel.interval import Interval, InvalidInterval
from automind.shared.kernel.known import Known, Unknown, UnknownReason, known_or
from automind.shared.kernel.lang import Lang
from automind.shared.kernel.money import InvalidAmount, Money
from automind.shared.kernel.uncertainty import (
    DecisionUncertainty,
    EvidenceQuality,
    ExtractionConfidence,
    InvalidUncertainty,
    Robustness,
    evidence_quality,
)

decimals = st.decimals(min_value=-(10**9), max_value=10**9, allow_nan=False, allow_infinity=False, places=4)
ids = st.text(
    st.characters(max_codepoint=0x2FFF, exclude_categories=("Z", "C"), exclude_characters=":"), min_size=1, max_size=20
)


# --- ids ---------------------------------------------------------------------------------------------------------
@given(ids)
def test_an_id_keeps_its_text_and_never_equals_another_kind(text: str) -> None:
    assert str(CarKey(text)) == text
    assert CarKey(text) == CarKey(text)
    assert CarKey(text) != ChatId(text)  # type: ignore[comparison-overlap]


@pytest.mark.parametrize("bad", ["", " car#1", "car#1\n", "a\tb"])
def test_an_id_refuses_empty_padded_or_control_text(bad: str) -> None:
    with pytest.raises(InvalidId):
        ChatId(bad)


def test_a_car_key_has_no_colon_because_it_is_a_chip_id_segment() -> None:
    with pytest.raises(InvalidId):
        CarKey("car:1")
    assert str(ChatId("a:b")) == "a:b"


# --- money -------------------------------------------------------------------------------------------------------
@given(decimals, decimals, decimals)
def test_money_adds_exactly_and_associatively(a: Decimal, b: Decimal, c: Decimal) -> None:
    x, y, z = Money.eur(a), Money.eur(b), Money.eur(c)
    assert (x + y) + z == x + (y + z)
    assert (x + y) - y == x
    assert x + Money.zero() == x


@given(decimals, decimals)
def test_money_order_agrees_with_its_amounts(a: Decimal, b: Decimal) -> None:
    assert (Money.eur(a) <= Money.eur(b)) == (a <= b)
    assert (Money.eur(a) > Money.eur(b)) == (a > b)


@given(decimals)
def test_cents_round_half_up_and_stay_within_half_a_cent(a: Decimal) -> None:
    rounded = Money.eur(a).cents().amount
    assert abs(rounded - a) <= Decimal("0.005")
    assert rounded == rounded.quantize(Decimal("0.01"))


def test_money_refuses_floats_and_non_finite_amounts() -> None:
    for bad in (0.1, True, "NaN", "Infinity", "abc"):
        with pytest.raises(InvalidAmount):
            Money.eur(bad)  # type: ignore[arg-type]
    assert Money.eur("0.30") + Money.eur("0.20") == Money.eur("0.50")
    assert str(Money.eur("0.125")) == "0.13 EUR"


# --- lang --------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("code", "lang"),
    [
        ("ru", Lang.RU),
        ("EN", Lang.EN),
        ("es-ES", Lang.ES),
        ("es_419", Lang.ES),
        (" en-GB ", Lang.EN),
        ("de", None),
        ("", None),
        (None, None),
    ],  # fmt: skip
)
def test_lang_from_code(code: str | None, lang: Lang | None) -> None:
    assert Lang.from_code(code) is lang


# --- interval ----------------------------------------------------------------------------------------------------
@given(st.lists(decimals, min_size=3, max_size=3))
def test_an_interval_of_any_three_sorted_values_contains_its_mid(values: list[Decimal]) -> None:
    low, mid, high = sorted(values)
    i = Interval(low, mid, high)
    assert i.contains(mid) and i.width >= 0 and i.within(i)
    assert Interval.point(mid).within(i)


@given(decimals, decimals)
def test_unordered_bounds_are_refused(a: Decimal, b: Decimal) -> None:
    if a == b:
        return
    with pytest.raises(InvalidInterval):
        Interval(max(a, b), min(a, b), max(a, b))


# --- known -------------------------------------------------------------------------------------------------------
@given(st.one_of(st.none(), st.integers()), st.sampled_from(UnknownReason))
def test_known_or_is_known_exactly_when_there_is_a_value(value: int | None, reason: UnknownReason) -> None:
    result = known_or(value, reason)
    assert result == (Unknown(reason) if value is None else Known(value))


# --- uncertainty -------------------------------------------------------------------------------------------------
@given(st.sampled_from(EvidenceQuality), st.sampled_from(ExtractionConfidence))
def test_extraction_never_raises_evidence_quality_and_interpreted_caps_at_c(
    source: EvidenceQuality, extraction: ExtractionConfidence
) -> None:
    q = evidence_quality(source, extraction)
    assert q.rank >= source.rank
    if extraction is ExtractionConfidence.INTERPRETED:
        assert not q.at_least(EvidenceQuality.B)
    else:
        assert q is source


def test_scales_rank_by_declared_order_not_by_text() -> None:
    assert [q.rank for q in EvidenceQuality] == [0, 1, 2, 3]
    assert Robustness.ROBUST.rank < Robustness.SENSITIVE.rank < Robustness.UNDECIDED.rank
    assert ExtractionConfidence.EXACT.rank < ExtractionConfidence.PARSED.rank < ExtractionConfidence.INTERPRETED.rank


def test_a_robust_verdict_names_no_flip_and_a_sensitive_one_names_one() -> None:
    DecisionUncertainty(Robustness.ROBUST)
    DecisionUncertainty(Robustness.SENSITIVE, (FactId("price-x5"),))
    DecisionUncertainty(Robustness.UNDECIDED)
    with pytest.raises(InvalidUncertainty):
        DecisionUncertainty(Robustness.ROBUST, (FactId("price-x5"),))
    with pytest.raises(InvalidUncertainty):
        DecisionUncertainty(Robustness.SENSITIVE)


# --- citation ----------------------------------------------------------------------------------------------------
@given(st.text(min_size=1, max_size=200), st.data())
def test_a_citation_of_any_span_holds_in_its_message(message: str, data: st.DataObject) -> None:
    start = data.draw(st.integers(0, len(message) - 1))
    end = data.draw(st.integers(start + 1, len(message)))
    c = EvidenceCitation.of(MessageId("m1"), message, start, end)
    assert c.holds_in(message)
    found = EvidenceCitation.find(MessageId("m1"), message, c.text)
    assert found is not None and found.holds_in(message) and found.start <= start


def test_a_citation_fails_on_another_text_and_refuses_bad_spans() -> None:
    c = EvidenceCitation.find(MessageId("m1"), "бюджет 25 тыс евро", "25 тыс")
    assert c is not None and (c.start, c.end) == (7, 13)
    assert not c.holds_in("бюджет 30 тыс евро")
    assert EvidenceCitation.find(MessageId("m1"), "abc", "x") is None
    for start, end, text in ((3, 3, ""), (-1, 1, "ab"), (0, 2, "a")):
        with pytest.raises(InvalidCitation):
            EvidenceCitation(MessageId("m1"), start, end, text)
    with pytest.raises(InvalidCitation):
        EvidenceCitation.of(MessageId("m1"), "abc", 1, 9)
