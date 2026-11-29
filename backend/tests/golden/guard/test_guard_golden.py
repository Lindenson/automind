"""Golden cases of today's narration guard (spec 018 T301, ADR-044 §4). The guard is deleted at F4b; until then
these pin its behaviour and, as strict xfails, the defects B3, B4, B16, B17 (B3 and B4 are fixed in F0, T304)."""

from __future__ import annotations

from pathlib import Path

import pytest

from automind.chat.application.services.report.contracts import CheckInput
from automind.chat.dialog import guard
from tests.golden.cases import Adapter, Case, params


def _dropped(c: Case) -> object:
    return guard.check_numbers(c["text"], {float(a) for a in c["allowed"]})[1]


def _saving(c: Case) -> object:
    check = CheckInput(
        has_data=frozenset(), ties=frozenset(), tie=False, car_names=tuple(c["names"]), costlier=tuple(c["costlier"])
    )
    return guard.saving_for_costlier(c["sentence"], check)


ADAPTERS: dict[str, Adapter] = {
    "sentences": lambda c: guard.sentences(c["text"]),
    "check_numbers": _dropped,
    "numbers_in": lambda c: sorted(guard.numbers_in(c["facts"])),
    "aliases": lambda c: guard._aliases(c["name"]),
    "subject": lambda c: guard._subject(c["sentence"], tuple(c["names"])),
    "saving_for_costlier": _saving,
}


@pytest.mark.parametrize(("adapter", "case"), params(Path(__file__).parent, ADAPTERS))
def test_guard(adapter: Adapter, case: Case) -> None:
    assert adapter(case) == case["expect"], case
