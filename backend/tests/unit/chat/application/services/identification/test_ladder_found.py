"""What the identification ladder found is remembered with the key of the facts it was found for (spec 019 plan-1b
3g): `sure` when it is the only fitting version of a new car (legacy takes it, AUTO_OK), else the person confirms it."""

from __future__ import annotations

from types import SimpleNamespace
from typing import cast

import pytest

from automind.chat.application.services.identification.contracts import VariantRow
from automind.chat.application.services.identification.stages.settle import key_of, remember
from automind.chat.application.services.identification.strategies.catalogue_rows import _take
from automind.chat.domain.case import CaseCar, LadderMemo
from automind.chat.domain.identification import ladder


def car(**kw: object) -> CaseCar:
    return CaseCar.model_validate({"key": "car1", "request_text": "Kia Ceed", "make": "Kia", "model": "Ceed", **kw})


def row(vid: str) -> VariantRow:
    return cast(VariantRow, {"id": vid, "label": f"Kia Ceed {vid}", "make": "Kia", "model": "Ceed"})


def test_the_find_is_kept_with_the_key_of_the_facts_it_was_found_for() -> None:
    c = car(year=2021)
    remember(c, "v1", sure=False)
    assert c.ladder is not None and c.ladder.found is not None
    assert (c.ladder.found.variant_id, c.ladder.found.key, c.ladder.found.sure) == ("v1", key_of(c), False)
    c.year = 2019
    assert c.ladder.found.key != key_of(c)  # other facts: the find no longer holds


@pytest.mark.parametrize(
    ("condition", "versions", "old", "sure"),
    [("NEW", 1, False, True), ("USED", 1, False, False), ("NEW", 2, False, False), ("NEW", 1, True, False)],
)
def test_catalogue_rows_remember_if_it_was_taken(condition: str, versions: int, old: bool, sure: bool) -> None:
    c = car(condition=condition)
    memo = c.ladder = LadderMemo()
    decision = cast(ladder.Decision, SimpleNamespace(missing=[]))
    _take(c, memo, row("v1"), [row("v1"), row("v2")], versions, decision, [], old)
    assert c.ladder.found is not None and (c.ladder.found.variant_id, c.ladder.found.sure) == ("v1", sure)
    assert c.resolution == "UNRESOLVED"  # the core takes or proposes it (spec 019 3g)
