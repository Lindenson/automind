"""Spec 018 T312: `OptionId` reads every chip id a client sends today and writes back what it reads."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from automind.chat.domain.intake.option_ids import OptionKind, option_id
from automind.chat.domain.understanding.open_question import YES_NO
from automind.shared.kernel.ids import CarKey
from automind.shared.kernel.option_id import (
    ChooseForMe,
    Condition,
    Gearbox,
    InvalidOption,
    No,
    OptionId,
    PickCondition,
    PickGearbox,
    PickVariant,
    RemoveCar,
    Yes,
    option_id_text,
    parse_option_id,
)

CAR = CarKey("car#1")

TODAY = [  # every id the old chat writes (option_ids.option_id, open_question.YES_NO)
    (option_id(OptionKind.CHOICE, "car#1", "ENGINE", 0), PickVariant(CAR, "ENGINE", 0)),
    (option_id(OptionKind.CHOICE, "car#2", "TRIM", 12), PickVariant(CarKey("car#2"), "TRIM", 12)),
    (option_id(OptionKind.GEARBOX, "car#1", "automatic"), PickGearbox(CAR, Gearbox.AUTOMATIC)),
    (option_id(OptionKind.GEARBOX, "car#1", "manual"), PickGearbox(CAR, Gearbox.MANUAL)),
    (option_id(OptionKind.CONDITION, "NEW"), PickCondition(Condition.NEW)),
    (option_id(OptionKind.CONDITION, "USED"), PickCondition(Condition.USED)),
    (option_id(OptionKind.REMOVE, "car#1"), RemoveCar(CAR)),
    (OptionKind.CHOOSE.value, ChooseForMe()),
    (option_id(OptionKind.YES, "car#1"), Yes(CAR)),
    (option_id(OptionKind.NO, "car#1"), No(CAR)),
    *[(yes, Yes()) for (yes, _), _ in YES_NO.values()],
    *[(no, No()) for _, (no, _) in YES_NO.values()],
]


@pytest.mark.parametrize(("text", "option"), TODAY, ids=[t for t, _ in TODAY])
def test_every_chip_id_of_today_is_read(text: str, option: OptionId) -> None:
    assert parse_option_id(text) == option


@pytest.mark.parametrize(
    "text",
    [
        "",
        "q",
        "q:car#1:ENGINE",
        "q:car#1:ENGINE:x",
        "q:car#1:ENGINE:-1",
        "q:car#1:ENGINE:١",
        "q::ENGINE:0",
        "gb:car#1:cvt",
        "gb:car#1",
        "condition:new",
        "remove:",
        "remove:car#1:x",
        "yes:",
        "choose:car#1",
        "maybe",
        "Отлично, давайте",
    ],  # fmt: skip
)
def test_text_that_names_no_option_is_none(text: str) -> None:
    assert parse_option_id(text) is None


_chars = st.characters(max_codepoint=0x2FFF, exclude_categories=("Z", "C"), exclude_characters=":")
segments = st.text(_chars, min_size=1, max_size=12)
cars = segments.map(CarKey)
options: st.SearchStrategy[OptionId] = st.one_of(
    st.builds(PickVariant, cars, segments, st.integers(0, 10_000)),
    st.builds(PickGearbox, cars, st.sampled_from(Gearbox)),
    st.builds(PickCondition, st.sampled_from(Condition)),
    st.builds(RemoveCar, cars),
    st.just(ChooseForMe()),
    st.builds(Yes, st.one_of(st.none(), cars)),
    st.builds(No, st.one_of(st.none(), cars)),
)


@given(options)
def test_an_option_written_as_a_chip_id_reads_back_the_same(option: OptionId) -> None:
    assert parse_option_id(option_id_text(option)) == option


@given(st.text(max_size=40))
def test_any_text_is_none_or_an_option_that_round_trips(text: str) -> None:
    option = parse_option_id(text)
    if option is not None:
        assert parse_option_id(option_id_text(option)) == option


def test_a_question_with_a_colon_or_a_negative_index_cannot_be_an_option() -> None:
    for question, index in (("EN:GINE", 0), ("", 0), ("ENGINE", -1)):
        with pytest.raises(InvalidOption):
            PickVariant(CAR, question, index)
