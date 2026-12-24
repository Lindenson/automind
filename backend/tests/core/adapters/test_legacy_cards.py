"""The versions card for today's client (spec 019 plan-1b §4): a core `Card` → the legacy `confirm_request` payload,
texts from the locales; the client's reply → the card's `UserAnswer`; the turn's ports outside a run fail closed."""

from __future__ import annotations

from typing import cast

import pytest

from automind.core.adapters.legacy.cards import confirm_request, is_card
from automind.core.adapters.legacy.turn import TurnCases, TurnCatalogue, answer_of
from automind.core.board import Card, CardLine, CardOption, UserAnswer
from automind.core.domain.case import Car
from automind.core.features.version_confirmation.answers import Button, option_id, remove_id
from automind.core.features.version_confirmation.view import FEATURE
from automind.core.kernel import CarKey, CaseId, ContractError, QuestionId

Q = QuestionId("chat-1/r0/versions/0")
CAR = CarKey("car#1")

CARD = Card(
    question=Q,
    feature=FEATURE,
    message="versions.confirm_lead",
    lines=(CardLine(ref=CAR, title="Kia Ceed", detail="1.5 T-GDi (2018–…)"),),
    options=(
        CardOption(id=option_id(CAR, "v1"), label="versions.pick", params={"car": "Kia Ceed", "version": "1.5 T-GDi"}),
        CardOption(id=remove_id(CAR), label="versions.remove", params={"car": "Kia Ceed"}),
        CardOption(id=Button.CONFIRM, label="versions.confirm"),
        CardOption(id=Button.CHOOSE, label="versions.choose_for_me"),
        CardOption(id=Button.SKIP, label="versions.skip"),
    ),
)


def test_a_card_is_the_variants_confirmation_the_client_knows() -> None:
    got = confirm_request(CARD.model_dump(mode="json"), "ru")
    assert got == {
        "kind": "variants",
        "action": "CONFIRM_VARIANTS",
        "request_id": Q,
        "text": "Прежде чем искать данные, подтвердите точные модификации:\n- **Kia Ceed**: 1.5 T-GDi (2018–…)",
        "options": [
            {"id": "option:car#1:v1", "label": "1.5 T-GDi", "detail": None, "car": CAR},
            {"id": "remove:car#1", "label": "Убрать Kia Ceed", "detail": None, "car": CAR},
            {"id": "choose", "label": "Выбери сам", "detail": None, "car": None},
        ],
    }


def test_the_buttons_the_client_draws_itself_are_left_out() -> None:
    options = cast(list[dict[str, object]], confirm_request(CARD.model_dump(mode="json"), "en")["options"])
    ids = {o["id"] for o in options}
    assert Button.CONFIRM not in ids and Button.SKIP not in ids


def test_a_card_of_a_feature_the_client_has_no_kind_for_fails_closed() -> None:
    other = {**CARD.model_dump(mode="json"), "feature": "elsewhere"}
    with pytest.raises(ContractError):
        confirm_request(other, "en")


def test_only_a_core_card_is_a_card() -> None:
    assert is_card(CARD.model_dump(mode="json"))
    assert not is_card({"kind": "variants", "text": "legacy"})
    assert not is_card("text")


@pytest.mark.parametrize(
    ("resumed", "answer"),
    [
        ({"choice": "confirm"}, UserAnswer(question=Q, button=Button.CONFIRM)),
        ({"choice": "text", "text": "diesel"}, UserAnswer(question=Q, text="diesel")),
        ("the diesel one", UserAnswer(question=Q, text="the diesel one")),
        (
            {"choice": "edit_field", "car_key": CAR, "field": "engine", "value": "diesel"},
            UserAnswer(question=Q, text="diesel"),
        ),
    ],
    ids=["button", "words", "bare words", "chip edit"],
)
def test_the_reply_is_the_cards_answer(resumed: object, answer: UserAnswer) -> None:
    assert answer_of(resumed, CARD) == answer


async def test_the_turns_ports_outside_a_run_fail_closed() -> None:
    with pytest.raises(ContractError):
        await TurnCases().load(CaseId("chat-1"))
    with pytest.raises(ContractError):
        await TurnCatalogue().lookup(cast(Car, None))
