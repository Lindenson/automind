"""Spec 013 T012: on the intake card only a button confirms; typed words — "нет", "нет, другую", "да, но дизель" — go
to the interpreter, and no car is confirmed by them. (The versions card is the core's: `versions_answer` reads typed
words as free text, spec 019.)"""

from __future__ import annotations

import pytest

from automind.chat.dialog.nodes import confirm
from automind.chat.domain.case import CaseFile, Pending
from automind.chat.domain.intake import CardChoice, card_answer

from .test_confirm_variants_cost import Store, _car, _case, _runtime

TYPED = ["нет", "нет, другую", "да, но дизель", "yes", "да"]


def _card_case() -> CaseFile:
    return CaseFile(cars=[_car(variant_id="v1", label="S9 Cx", resolution="PROPOSED")],
                    pending=Pending(kind="CONFIRM_INTAKE", items=[{"car": "car#1"}]))  # fmt: skip


@pytest.mark.parametrize("words", TYPED)
async def test_typed_words_on_the_card_are_read_never_confirm(words: str) -> None:
    store = Store()
    out = await confirm.apply_intake({"resume": {"choice": "", "text": words}}, _runtime(store, _card_case()))  # type: ignore[arg-type]
    assert (out["route"], out["user_text"]) == ("interpret", words)
    case = _case(store)
    assert case.car("car#1").resolution == "PROPOSED" and not case.intake.card_confirmed


async def test_the_yes_button_confirms_and_not_now_keeps_the_cars() -> None:
    """The versions are confirmed by the core (route `confirm`: the versions fragment's entry, spec 019 3c)."""
    store = Store()
    out = await confirm.apply_intake({"resume": {"choice": "yes"}, "language": "en"}, _runtime(store, _card_case()))  # type: ignore[arg-type]
    assert _case(store).approval is not None and out["route"] == "confirm"
    store = Store()
    out = await confirm.apply_intake({"resume": {"choice": "stop"}, "language": "en"}, _runtime(store, _card_case()))  # type: ignore[arg-type]
    assert _case(store).intake.card_confirmed
    assert _case(store).approval is None and out["route"] == "confirm"


@pytest.mark.parametrize(("resume", "kind"), [
    ({"choice": "yes"}, CardChoice.CONFIRM), ({"choice": "stop"}, CardChoice.STOP),
    ({"choice": "option:car#1:v2"}, CardChoice.OPTION), ({"choice": "remove:car#2"}, CardChoice.REMOVE),
    ({"choice": "", "text": "нет"}, CardChoice.TEXT), ({"choice": "nope"}, CardChoice.OTHER),
])  # fmt: skip
def test_card_answer_kinds(resume: dict[str, str], kind: CardChoice) -> None:
    assert card_answer(resume).kind is kind
