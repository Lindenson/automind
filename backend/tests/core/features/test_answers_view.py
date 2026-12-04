"""The card and the mapper of answers are one wire contract: every button the card shows maps back to an answer; a
typed answer to the card maps to a yes, a "choose for me" or a skip, never to free text."""

from __future__ import annotations

import pytest

from automind.core.board import Card, NoCard, UserAnswer
from automind.core.domain.case import ConfirmAll, NothingToPropose, PickVariant, RemoveCar, Skip, VersionVerdict
from automind.core.features.version_confirmation.answers import typed_answer, versions_answer
from automind.core.features.version_confirmation.dto import Proposal, VersionsTyped
from automind.core.features.version_confirmation.view import card_of
from automind.core.kernel import ContractError, QuestionId
from tests.core.conftest import SPORTAGE, TUCSON, found, propose, two_cars


def proposal() -> Proposal:
    case, outcome = propose(
        two_cars(),
        {TUCSON: found("t1", "t2"), SPORTAGE: found("s1")},
        {TUCSON: VersionVerdict.PROPOSE, SPORTAGE: VersionVerdict.PROPOSE},
    )
    return Proposal(outcome=outcome, car_names={c.key: c.name for c in case.cars}, decided_by=())


def test_card_lines_and_buttons() -> None:
    card = card_of(proposal())
    assert isinstance(card, Card)
    assert [line.title for line in card.lines] == ["Hyundai Tucson", "Kia Sportage"]
    assert [o.id for o in card.options] == [
        "option:car1:t1",
        "option:car1:t2",
        "remove:car1",
        "option:car2:s1",
        "remove:car2",
        "confirm",
        "choose",
        "skip",
    ]


def test_every_button_on_the_card_maps_to_an_answer() -> None:
    card = card_of(proposal())
    assert isinstance(card, Card)
    kinds = {o.id: type(versions_answer(UserAnswer(question=card.question, button=o.id))) for o in card.options}
    assert kinds["confirm"] is ConfirmAll and kinds["skip"] is Skip
    assert kinds["option:car1:t2"] is PickVariant and kinds["remove:car2"] is RemoveCar


def test_an_unknown_button_is_a_contract_error() -> None:
    with pytest.raises(ContractError):
        versions_answer(UserAnswer(question=QuestionId("q"), button="maybe:later"))


def test_no_card_names_the_reason() -> None:
    p = Proposal(outcome=NothingToPropose(unknown=(TUCSON,)), car_names={}, decided_by=())
    assert card_of(p) == NoCard(feature="version_confirmation", reason="versions.unknown_model", refs=(TUCSON,))


@pytest.mark.parametrize(
    ("typed", "answer"),
    [("yes", ConfirmAll()), ("choose_for_me", ConfirmAll(chosen_for_me=True)), ("no", Skip())],
)
def test_a_typed_answer_is_a_yes_a_choice_for_me_or_a_skip(typed: str, answer: object) -> None:
    assert typed_answer(VersionsTyped.model_validate({"question": "q", "answer": typed})) == answer
