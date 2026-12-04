"""Anti-corruption mapper: the person's answer as the client sends it (`UserAnswer`) → a domain answer.

Button ids are the wire contract of the versions card: `view.py` writes them with the helpers below, this module reads
them. An id outside the contract is a client bug: ContractError (fail-closed). A typed answer to the card arrives named
by the interpreter (`VersionsTyped`) and is never free text: a yes, a "choose for me" or a no."""

from __future__ import annotations

from automind.core.board import UserAnswer
from automind.core.domain.case import ConfirmAll, FreeText, PickVariant, RemoveCar, Skip, VersionsAnswer
from automind.core.features.version_confirmation.dto import VersionsTyped
from automind.core.kernel import CarKey, ContractError, VariantId


class Button:
    CONFIRM = "confirm"
    CHOOSE = "choose"
    SKIP = "skip"
    OPTION = "option"
    REMOVE = "remove"


def option_id(car: str, variant: str) -> str:
    return f"{Button.OPTION}:{car}:{variant}"


def remove_id(car: str) -> str:
    return f"{Button.REMOVE}:{car}"


def versions_answer(answer: UserAnswer) -> VersionsAnswer:
    """The domain answer of `answer`. Raises ContractError for a button the versions card never offers."""
    if answer.button is None:
        return FreeText(text=answer.text or "")
    match answer.button.split(":"):
        case [Button.CONFIRM]:
            return ConfirmAll()
        case [Button.CHOOSE]:
            return ConfirmAll(chosen_for_me=True)
        case [Button.SKIP]:
            return Skip()
        case [Button.OPTION, car, variant]:
            return PickVariant(car=CarKey(car), variant=VariantId(variant))
        case [Button.REMOVE, car]:
            return RemoveCar(car=CarKey(car))
        case _:
            raise ContractError("apply_variants", f"unknown button {answer.button!r} on the versions card")


def typed_answer(typed: VersionsTyped) -> VersionsAnswer:
    """The domain answer of a typed yes, "choose for me" or no."""
    match typed.answer:
        case "yes":
            return ConfirmAll()
        case "choose_for_me":
            return ConfirmAll(chosen_for_me=True)
        case "no":
            return Skip()
