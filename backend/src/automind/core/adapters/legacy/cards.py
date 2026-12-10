"""A core `Card` as today's client renders a confirmation (spec 019 plan-1b §4, "card"): the `confirm_request`
payload of a legacy confirmation, texts from `locales/<lang>.yaml` by the card's phrase keys. The client does not
change: it draws the buttons of a kind it knows itself, so those are left out of the options.

    Card(feature=version_confirmation)  → {"kind": "variants", "action": "CONFIRM_VARIANTS", "request_id", "text",
                                           "options": [{"id", "label", "detail", "car"}]}

The lead and one line per car (`- **<title>**: <detail>`) make the text; each option's label is its phrase filled
with its params. Its answer comes back as the legacy reply (`replies.reply`)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from automind.core.board import Card, CardOption
from automind.core.features.version_confirmation.answers import Button
from automind.core.features.version_confirmation.view import FEATURE as VERSIONS
from automind.core.kernel import ContractError
from automind.shared.messages import say


@dataclass(frozen=True)
class Kind:
    """How the client knows a confirmation: its kind, its action and the buttons it draws itself."""

    kind: str
    action: str
    drawn: frozenset[str]


CARD = Card.model_fields["kind"].default  # the discriminator a dumped card carries

KINDS: Mapping[str, Kind] = {
    # the client draws "yes" (confirm) for variants and offers no skip button: "no" is typed (spec 019 3a)
    VERSIONS: Kind("variants", "CONFIRM_VARIANTS", frozenset({Button.CONFIRM, Button.SKIP})),
}


def is_card(value: object) -> bool:
    """Whether an interrupt's value is a core card (the legacy confirmations interrupt with their payload)."""
    return isinstance(value, Mapping) and value.get("kind") == CARD


def confirm_request(value: Mapping[str, object], language: str | None) -> dict[str, object]:
    """The client's payload of the card dumped in `value`, in `language`. Raises ContractError for a feature the
    client has no kind for."""
    card = Card.model_validate(value)
    kind = KINDS.get(card.feature)
    if kind is None:
        raise ContractError("confirm_request", f"no client kind for the cards of {card.feature!r}")
    lines = [f"- **{line.title}**: {line.detail}" if line.detail else f"- **{line.title}**" for line in card.lines]
    return {
        "kind": kind.kind,
        "action": kind.action,
        "request_id": str(card.question),
        "text": "\n".join([say(card.message, language), *lines]),
        "options": [_option(o, card, language) for o in card.options if o.id not in kind.drawn],
    }


def _option(o: CardOption, card: Card, language: str | None) -> dict[str, object]:
    car = o.id.split(":")[1] if ":" in o.id else None
    if car is not None and not any(line.ref == car for line in card.lines):
        car = None
    return {"id": o.id, "label": say(o.label, language, **o.params), "detail": None, "car": car}
