"""What the person can answer to the versions question, as domain values. The wire format of buttons is mapped to
these by the feature (`features/version_confirmation/answers.py`), never read by the case."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from automind.core.kernel import CarKey, VariantId

FROZEN = ConfigDict(frozen=True, extra="forbid")


class ConfirmAll(BaseModel):
    """Yes to every proposed version; `chosen_for_me`: "choose for me" (the basis becomes ASSUMED)."""

    model_config = FROZEN
    kind: Literal["confirm_all"] = "confirm_all"
    chosen_for_me: bool = False


class PickVariant(BaseModel):
    """This version for this car (one of the offered ones), and yes to the rest."""

    model_config = FROZEN
    kind: Literal["pick"] = "pick"
    car: CarKey
    variant: VariantId


class RemoveCar(BaseModel):
    model_config = FROZEN
    kind: Literal["remove"] = "remove"
    car: CarKey


class Skip(BaseModel):
    """Not now: the proposals are dropped, the cars stay unresolved."""

    model_config = FROZEN
    kind: Literal["skip"] = "skip"


class FreeText(BaseModel):
    """Typed words: the case does not read them, the question stays open for the reading of the words."""

    model_config = FROZEN
    kind: Literal["text"] = "text"
    text: str = Field(min_length=1)


VersionsAnswer = ConfirmAll | PickVariant | RemoveCar | Skip | FreeText
