"""The versions card: a `Proposal` as the client renders it. Pure; texts are phrase keys, the client translates."""

from __future__ import annotations

from collections.abc import Mapping

from automind.core.board import Card, CardLine, CardOption, NoCard
from automind.core.domain.case import NothingToPropose, VariantRef, VersionChoice, VersionsProposed
from automind.core.features.version_confirmation.answers import Button, option_id, remove_id
from automind.core.features.version_confirmation.dto import Proposal
from automind.core.kernel import CarKey

FEATURE = "version_confirmation"


def card_of(p: Proposal) -> Card | NoCard:
    match p.outcome:
        case VersionsProposed() as proposed:
            return _card(proposed, p.car_names)
        case NothingToPropose() as nothing:
            return _no_card(nothing)


def _card(p: VersionsProposed, names: Mapping[CarKey, str]) -> Card:
    lines = tuple(CardLine(ref=c.car, title=names[c.car], detail=_label(c.proposed)) for c in p.choices)
    per_car = tuple(o for c in p.choices for o in _car_options(c, names[c.car]))
    common = (
        CardOption(id=Button.CONFIRM, label="versions.confirm"),
        CardOption(id=Button.CHOOSE, label="versions.choose_for_me"),
        CardOption(id=Button.SKIP, label="versions.skip"),
    )
    return Card(
        question=p.question, feature=FEATURE, message="versions.confirm_lead", lines=lines, options=per_car + common
    )


def _car_options(c: VersionChoice, name: str) -> tuple[CardOption, ...]:
    picks = tuple(
        CardOption(id=option_id(c.car, v.id), label="versions.pick", params={"car": name, "version": _label(v)})
        for v in (c.proposed, *c.alternatives)
    )
    return (*picks, CardOption(id=remove_id(c.car), label="versions.remove", params={"car": name}))


def _no_card(n: NothingToPropose) -> NoCard:
    if n.unknown:
        return NoCard(feature=FEATURE, reason="versions.unknown_model", refs=n.unknown)
    if n.generation_unclear:
        return NoCard(feature=FEATURE, reason="versions.generation_unclear", refs=n.generation_unclear)
    return NoCard(feature=FEATURE, reason="versions.settled", refs=n.accepted)


def _label(v: VariantRef) -> str:
    if v.years_from is None:
        return v.label
    return f"{v.label} ({v.years_from}–{v.years_to or '…'})"
