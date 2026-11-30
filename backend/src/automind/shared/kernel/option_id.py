"""What a tapped chip means (spec 018 T312): one typed `OptionId` instead of "q:car#1:ENGINE:0" split by hand.

Source §5 names `PickVariant`, `RemoveCar`, `ChooseForMe`, `Yes`, `No`; today's chips also pick a gearbox and new /
used, so `PickGearbox` and `PickCondition` complete the union. `parse_option_id` reads every id a client sends today
(`chat/domain/intake/option_ids.py`, `open_question.YES_NO`); `option_id_text` writes the canonical id back.

| Id today | OptionId |
|---|---|
| `q:<car>:<question>:<n>` | `PickVariant(car, question, n)` |
| `gb:<car>:<automatic|manual>` | `PickGearbox(car, gearbox)` |
| `condition:<NEW|USED>` | `PickCondition(condition)` |
| `remove:<car>` | `RemoveCar(car)` |
| `choose` | `ChooseForMe()` |
| `yes:<car>` / `no:<car>` | `Yes(car)` / `No(car)` |
| `yes`, `run`, `continue` / `no`, `stop`, `skip` (money and intake cards) | `Yes()` / `No()` |
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from automind.shared.kernel.ids import CarKey


class Gearbox(StrEnum):
    """A gearbox a chip can pick."""

    AUTOMATIC = "automatic"
    MANUAL = "manual"


class Condition(StrEnum):
    """New or used, for every car of the case."""

    NEW = "NEW"
    USED = "USED"


class InvalidOption(ValueError):
    """The option cannot be written as a chip id."""


@dataclass(frozen=True, slots=True)
class PickVariant:
    """The n-th offered option of the car's open question (engine, trim, fuel, …)."""

    car: CarKey
    question: str
    index: int

    def __post_init__(self) -> None:
        if not self.question or ":" in self.question or self.question != self.question.strip() or self.index < 0:
            raise InvalidOption(f"{self.question!r} #{self.index}")


@dataclass(frozen=True, slots=True)
class PickGearbox:
    """The car's gearbox."""

    car: CarKey
    gearbox: Gearbox


@dataclass(frozen=True, slots=True)
class PickCondition:
    """New or used for every car whose condition is open."""

    condition: Condition


@dataclass(frozen=True, slots=True)
class RemoveCar:
    """Drop the car from the comparison."""

    car: CarKey


@dataclass(frozen=True, slots=True)
class ChooseForMe:
    """Let the hub choose the open options."""


@dataclass(frozen=True, slots=True)
class Yes:
    """Agree: to the proposal about `car`, or to the card's question (cost, intake, limit) when `car` is None."""

    car: CarKey | None = None


@dataclass(frozen=True, slots=True)
class No:
    """Refuse: the proposal about `car`, or the card's question when `car` is None."""

    car: CarKey | None = None


type OptionId = PickVariant | PickGearbox | PickCondition | RemoveCar | ChooseForMe | Yes | No

_CARD_YES = frozenset({"yes", "run", "continue"})
_CARD_NO = frozenset({"no", "stop", "skip"})


def parse_option_id(text: str) -> OptionId | None:
    """The option a chip id names, or None when it names none (then the chip's words are read like typed ones)."""
    if text in _CARD_YES:
        return Yes()
    if text in _CARD_NO:
        return No()
    if text == "choose":
        return ChooseForMe()
    head, _, rest = text.partition(":")
    parts = rest.split(":")
    try:
        return _with_parts(head, parts)
    except ValueError:  # InvalidId, InvalidOption, an unknown gearbox or condition
        return None


def option_id_text(option: OptionId) -> str:
    """The chip id of an option (`parse_option_id` reads it back to the same option)."""
    match option:
        case PickVariant(car, question, index):
            return f"q:{car}:{question}:{index}"
        case PickGearbox(car, gearbox):
            return f"gb:{car}:{gearbox.value}"
        case PickCondition(condition):
            return f"condition:{condition.value}"
        case RemoveCar(car):
            return f"remove:{car}"
        case ChooseForMe():
            return "choose"
        case Yes(car):
            return "yes" if car is None else f"yes:{car}"
        case No(car):
            return "no" if car is None else f"no:{car}"


def _with_parts(head: str, parts: list[str]) -> OptionId | None:
    match head, parts:
        case "q", [car, question, n] if n.isdigit() and n.isascii():
            return PickVariant(CarKey(car), question, int(n))
        case "gb", [car, gearbox]:
            return PickGearbox(CarKey(car), Gearbox(gearbox))
        case "condition", [condition]:
            return PickCondition(Condition(condition))
        case "remove", [car]:
            return RemoveCar(CarKey(car))
        case "yes", [car]:
            return Yes(CarKey(car))
        case "no", [car]:
            return No(CarKey(car))
    return None
