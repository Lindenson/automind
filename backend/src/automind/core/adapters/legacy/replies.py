"""The person's reply to the versions card as today's client sends it (the resume payload: `choice`, the pressed
button's id, and `text`, typed words; or a chip edit, `choice: "edit_field"`) → the core's `UserAnswer` (spec 018 T402).

    choice                              → UserAnswer.button / LeaveCard
    "confirm", "yes", "run", "continue"   "confirm"
    "choose"                              "choose"   (choose for me)
    "skip"                                "skip"
    "option:<car>:<version>"              the same id
    "remove:<car>"                        the same id
    "edit_field"                          LeaveCard  (a chip on the card: legacy applies it, the subgraph is left)
    none, "text", "edit"                  UserAnswer.text = the typed words
    any other id                          UserAnswer.text = the typed words, else the id itself (read as words)

Only a button the card offers confirms; an unknown id never reaches the card's mapper as a button (which would
refuse it), it is read as words, as legacy reads it."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from automind.core.board import UserAnswer
from automind.core.features.version_confirmation.answers import Button
from automind.core.kernel import ContractError, QuestionId

CONFIRM = frozenset({Button.CONFIRM, "yes", "run", "continue"})
PLAIN = {Button.CHOOSE: Button.CHOOSE, Button.SKIP: Button.SKIP}
WORDS = frozenset({"text", "edit"})
EDIT_FIELD = "edit_field"  # a chip edit on the card
WITH_ARGS = {Button.OPTION: 2, Button.REMOVE: 1}  # the id's parts after the head


@dataclass(frozen=True)
class LeaveCard:
    """A chip edit on the card (`edit_field`): not an answer to the versions question; the turn leaves the subgraph
    and legacy code applies the edit."""

    car: str
    field: str
    value: str


Reply = UserAnswer | LeaveCard


def reply(resume: Mapping[str, object], question: QuestionId) -> Reply:
    """The core's answer to `question` carried by `resume`. Raises ContractError when it carries nothing at all."""
    choice, text = _str(resume, "choice"), _str(resume, "text")
    if choice == EDIT_FIELD:
        return LeaveCard(car=_str(resume, "car_key"), field=_str(resume, "field"), value=_str(resume, "value"))
    button = _button(choice)
    if button is not None:
        return UserAnswer(question=question, button=button)
    words = text if text.strip() or choice in WORDS else choice
    if not words.strip():
        raise ContractError("versions_reply", f"a reply without a button or words: {dict(resume)!r}")
    return UserAnswer(question=question, text=words)


def _button(choice: str) -> str | None:
    if choice in CONFIRM:
        return Button.CONFIRM
    if choice in PLAIN:
        return PLAIN[choice]
    head, *args = choice.split(":")
    if WITH_ARGS.get(head) == len(args) and all(args):
        return choice
    return None


def _str(resume: Mapping[str, object], key: str) -> str:
    value = resume.get(key)
    return value if isinstance(value, str) else ""
