"""The reply mapper (spec 018 T402): today's resume payload → the core's `UserAnswer`; a chip edit leaves the card;
an unknown id is read as words, never as a button."""

from __future__ import annotations

import pytest

from automind.core.adapters.legacy import LeaveCard, reply
from automind.core.board import UserAnswer
from automind.core.domain.case import ConfirmAll, FreeText, PickVariant, RemoveCar, Skip, VersionsAnswer
from automind.core.features.version_confirmation.answers import versions_answer
from automind.core.kernel import CarKey, ContractError, QuestionId, VariantId

Q = QuestionId("chat-1/r0/versions/0")
CAR = CarKey("car#1")

# the payload's button id → the domain answer the card's own mapper makes of the core's answer
BUTTONS: list[tuple[str, VersionsAnswer]] = [
    ("confirm", ConfirmAll()),
    ("yes", ConfirmAll()),
    ("run", ConfirmAll()),
    ("continue", ConfirmAll()),
    ("choose", ConfirmAll(chosen_for_me=True)),
    ("skip", Skip()),
    ("option:car#1:v12", PickVariant(car=CAR, variant=VariantId("v12"))),
    ("remove:car#1", RemoveCar(car=CAR)),
]


@pytest.mark.parametrize(("choice", "answer"), BUTTONS, ids=[c for c, _ in BUTTONS])
def test_a_button_of_the_card_is_its_answer(choice: str, answer: VersionsAnswer) -> None:
    got = reply({"choice": choice, "text": None, "request_id": "r"}, Q)
    assert isinstance(got, UserAnswer) and got.question == Q
    assert versions_answer(got) == answer


@pytest.mark.parametrize(
    "payload",
    [
        {"choice": None, "text": "diesel"},
        {"choice": "text", "text": "diesel"},
        {"choice": "edit", "text": "diesel"},
        {"text": "diesel"},
    ],
)
def test_typed_words_are_words(payload: dict[str, object]) -> None:
    assert reply(payload, Q) == UserAnswer(question=Q, text="diesel")


@pytest.mark.parametrize("choice", ["stop", "option:car#1", "option:car#1:", "remove:", "remove:car#1:v1", "maybe"])
def test_an_unknown_id_is_read_as_words(choice: str) -> None:
    got = reply({"choice": choice}, Q)
    assert got == UserAnswer(question=Q, text=choice)
    assert versions_answer(got) == FreeText(text=choice)


def test_an_unknown_id_with_typed_words_is_the_words() -> None:
    assert reply({"choice": "maybe", "text": "the diesel one"}, Q) == UserAnswer(question=Q, text="the diesel one")


def test_a_chip_edit_leaves_the_card() -> None:
    payload = {"choice": "edit_field", "car_key": "car#1", "field": "engine", "value": "2.0 TDI", "request_id": "r"}
    assert reply(payload, Q) == LeaveCard(car="car#1", field="engine", value="2.0 TDI")


@pytest.mark.parametrize("payload", [{}, {"choice": "", "text": "  "}, {"choice": "text"}])
def test_a_reply_with_nothing_is_a_contract_error(payload: dict[str, object]) -> None:
    with pytest.raises(ContractError):
        reply(payload, Q)
